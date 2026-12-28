//! Five separate interventions. The only learning signal is root visits
//! from the historical games. No benchmark answer or match score is read.
use super::*;
use knotrail_zero::{
    game::State,
    knot::{hex, Evaluator},
    mind::Mind,
    policy::{cell_of, fits},
    rng::Rng,
    teach::{first, fit, Cfg, Lesson},
};
use std::path::Path;

pub(super) fn read(seed: u64, g: usize) -> [Vec<Lesson>; 2] {
    let mut out = [vec![], vec![]];
    for row in fs::read_to_string(format!("work/retention/{seed}/{g}.lessons"))
        .unwrap()
        .lines()
    {
        let mut w = row.split_whitespace();
        let k: usize = w.next().unwrap().parse().unwrap();
        let s = State {
            mine: w.next().unwrap().parse().unwrap(),
            theirs: w.next().unwrap().parse().unwrap(),
        };
        let share: Vec<f64> = w.map(|x| x.parse().unwrap()).collect();
        assert_eq!(share.len(), C4.moves(&s).n as usize);
        if share.len() > 1 {
            out[k].push(Lesson { s, share });
        }
    }
    out
}

fn sample(seed: u64, g: usize, held: usize, n: usize) -> Vec<Lesson> {
    let mut v: Vec<_> = (g - 3..g)
        .flat_map(|j| {
            std::mem::take(&mut read(seed, j)[held])
                .into_iter()
                .take(n / 3)
        })
        .collect();
    assert_eq!(v.len(), n);
    shuffle(&mut v, seed * 100 + g as u64);
    v
}
fn shuffle(xs: &mut [Lesson], seed: u64) {
    let mut r = Rng::new(seed);
    for i in (1..xs.len()).rev() {
        xs.swap(i, r.below(i + 1))
    }
}

fn evidence(p: &Policy, data: &[Lesson]) -> f64 {
    let a = direct(p);
    let mut r = Rng::new(0);
    data.iter()
        .map(|l| {
            let m = a.choose(&C4, &l.s, &mut r);
            let i = C4
                .moves(&l.s)
                .as_slice()
                .iter()
                .position(|&x| x == m)
                .unwrap();
            l.share[i]
        })
        .sum::<f64>()
        / data.len() as f64
}

struct Row {
    share: Vec<f64>,
    hits: Vec<u8>,
    scores: Vec<f64>,
}
impl Row {
    fn at(l: &Lesson, p: &Policy) -> Self {
        let mut hits = vec![0; p.terms.len()];
        let mut scores = Vec::new();
        for (j, &m) in C4.moves(&l.s).as_slice().iter().enumerate() {
            let (x, y) = cell_of(&C4, C4.landing(&l.s, m));
            let mut score = 0.;
            for (i, t) in p.terms.iter().enumerate() {
                if fits(&C4, &t.template, &l.s, x, y) {
                    hits[i] |= 1 << j;
                    score += t.weight;
                }
            }
            scores.push(score)
        }
        Self {
            share: l.share.clone(),
            hits,
            scores,
        }
    }
    fn adjust(&mut self, i: usize, d: f64) {
        for (j, x) in self.scores.iter_mut().enumerate() {
            if self.hits[i] & (1 << j) != 0 {
                *x += d
            }
        }
    }
    fn benefit(&self, i: usize, d: f64) -> f64 {
        let mut trial = [0.; 7];
        for (j, &x) in self.scores.iter().enumerate() {
            trial[j] = if self.hits[i] & (1 << j) != 0 {
                x + d
            } else {
                x
            }
        }
        self.share[first(&trial[..self.scores.len()])] - self.share[first(&self.scores)]
    }
}
fn delta(rows: &[Row], i: usize, d: f64) -> f64 {
    rows.iter().map(|r| r.benefit(i, d)).sum::<f64>() / rows.len() as f64
}

pub(crate) fn beneficial(old: &Policy, history: &[Lesson]) -> Vec<usize> {
    let rows: Vec<_> = history.iter().map(|l| Row::at(l, old)).collect();
    old.terms
        .iter()
        .enumerate()
        .filter_map(|(i, t)| (delta(&rows, i, -t.weight) < 0.).then_some(i))
        .collect()
}

// A one-term removal that lowers the historical teacher's support for
// the chosen move earns that term protection against the final weight update.
fn protect(old: &Policy, new: &Policy, history: &[Lesson]) -> (Policy, usize) {
    let mut p = new.clone();
    let good = beneficial(old, history);
    let n = good.len();
    for i in good {
        p.terms[i].weight = old.terms[i].weight;
    }
    (p, n)
}

// Walk each coordinate once. A reversion must improve earlier choices and
// preserve the current teacher's mean support. Recompute after every edit.
fn repair(
    old: &Policy,
    new: &Policy,
    history: &[Lesson],
    recent: &[Lesson],
) -> (Policy, Vec<usize>) {
    let mut p = new.clone();
    let mut a: Vec<_> = history.iter().map(|l| Row::at(l, new)).collect();
    let mut b: Vec<_> = recent.iter().map(|l| Row::at(l, new)).collect();
    let mut edits = vec![];
    for (i, t) in p.terms.iter_mut().enumerate() {
        let to = old.terms.get(i).map_or(0., |a| a.weight);
        let d = to - t.weight;
        if delta(&a, i, d) > 0. && delta(&b, i, d) >= 0. {
            for row in a.iter_mut().chain(&mut b) {
                row.adjust(i, d)
            }
            t.weight = to;
            edits.push(i);
        }
    }
    (p, edits)
}

struct Example {
    active: Vec<u8>,
    gain: f64,
}
/// Fit a regression tree on disagreements. Each split asks if a learned
/// spatial term fires at any legal move. Leaves choose the higher-support
/// expert. The tree can be run without scoring both policies.
fn tree(rows: &[&Example], depth: usize) -> String {
    let sum = rows.iter().map(|x| x.gain).sum::<f64>();
    let leaf = if sum > 0. { "early" } else { "late" };
    if depth == 0 || rows.len() < 128 {
        return leaf.into();
    }
    let mut best = (0., None);
    for i in 0..rows[0].active.len() {
        let (mut n, mut s) = (0, 0.);
        for x in rows {
            if x.active[i] != 0 {
                n += 1;
                s += x.gain
            }
        }
        if n < 64 || rows.len() - n < 64 {
            continue;
        }
        let gain = s * s / n as f64 + (sum - s).powi(2) / (rows.len() - n) as f64
            - sum * sum / rows.len() as f64;
        if gain > best.0 {
            best = (gain, Some(i))
        }
    }
    let Some(i) = best.1 else { return leaf.into() };
    let (a, b): (Vec<_>, Vec<_>) = rows.iter().copied().partition(|x| x.active[i] != 0);
    let yes = tree(&a, depth - 1);
    let no = tree(&b, depth - 1);
    if yes == no {
        return yes;
    }
    format!("{i} {yes} {no}")
}

fn route(old: &Policy, new: &Policy, train: &[Lesson]) -> String {
    let early = old.compile(&C4);
    let mut rows = vec![];
    for l in train {
        let r = Row::at(l, new);
        let scores: Vec<_> = C4
            .moves(&l.s)
            .as_slice()
            .iter()
            .map(|&m| early.raw(&l.s, C4.landing(&l.s, m)))
            .collect();
        let gain = l.share[first(&scores)] - l.share[first(&r.scores)];
        if gain != 0. {
            rows.push(Example {
                gain,
                active: r.hits,
            })
        }
    }
    tree(&rows.iter().collect::<Vec<_>>(), 4)
}

pub(super) fn routed(old: &Policy, new: &Policy, text: &str) -> Player {
    fn node(
        tokens: &mut std::str::SplitWhitespace<'_>,
        new: &Policy,
        a: &Player,
        b: &Player,
    ) -> Player {
        match tokens.next().unwrap() {
            "early" => a.clone(),
            "late" => b.clone(),
            index => {
                let mut t = new.terms[index.parse::<usize>().unwrap()].clone();
                t.weight = 1.;
                let test = Arc::new(Policy { terms: vec![t] }.compile(&C4));
                Player::Conditional {
                    test,
                    yes: Arc::new(node(tokens, new, a, b)),
                    no: Arc::new(node(tokens, new, a, b)),
                }
            }
        }
    }
    let mut tokens = text.split_whitespace();
    let p = node(&mut tokens, new, &direct(old), &direct(new));
    assert!(tokens.next().is_none());
    p
}

fn save(book: &mut Evaluator, seed: u64, name: &str, p: Policy, notes: &str, f: &mut impl Write) {
    let tip = book.tip;
    let mind = Mind {
        model: book.mind(tip).unwrap().model,
        policy: p,
    };
    let trial = book.trial_mind(&mind).unwrap();
    assert_eq!(book.tip, tip);
    assert_eq!(book.mind(trial).unwrap(), mind);
    fs::write(
        format!("{OUT}/models/{seed}-{name}.policy"),
        mind.policy.to_text(),
    )
    .unwrap();
    writeln!(
        f,
        "{seed} {name} {} {} {notes}",
        mind.policy.terms.len(),
        hex(&trial)
    )
    .unwrap();
}

pub fn fit_arms(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let root = arg(args, "root", String::from("work/experiments"));
    let mut f = log("arms", "seed arm terms private_trial details");
    let mut gate = log(
        "gate",
        "seed generation terms historical_support recent_support eligible selected_so_far",
    );
    fs::create_dir_all(format!("{OUT}/models")).unwrap();
    for seed in 1..=3 {
        let mut book = Evaluator::open(
            &Path::new(&root).join(format!("starts-{seed}-15-600/learning.knotrail")),
        )
        .unwrap();
        let anchor = (5..15)
            .find(|&g| !source(seed, g).terms.is_empty())
            .unwrap();
        let old = source(seed, anchor);
        let new = source(seed, 15);
        assert!(old.terms.len() <= new.terms.len());
        for (a, b) in old.terms.iter().zip(&new.terms) {
            assert_eq!((&a.template, a.born), (&b.template, b.born));
        }
        let sample = |g, k, n| sample(seed, g, k, n);
        let h = sample(anchor, 1, 2400);
        let r = sample(15, 1, 2400);
        let recent = sample(15, 0, 12000);
        let mut replay = sample(anchor, 0, 6000);
        replay.extend_from_slice(&recent[..6000]);
        shuffle(&mut replay, seed * 100 + 15);
        save(
            &mut book,
            seed,
            "early",
            old.clone(),
            &format!("generation={anchor}"),
            &mut f,
        );
        save(
            &mut book,
            seed,
            "late",
            new.clone(),
            "generation=15",
            &mut f,
        );
        for (name, data) in [("refit", &recent), ("001", &replay)] {
            let mut p = new.clone();
            for (i, t) in p.terms.iter_mut().enumerate() {
                t.weight = old.terms.get(i).map_or(0., |t| t.weight)
            }
            fit(&C4, &mut p, data, &Cfg::new(threads), seed * 1000);
            save(&mut book, seed, name, p, "examples=12000", &mut f);
        }
        let (p, n) = protect(&old, &new, &h);
        save(&mut book, seed, "002", p, &format!("protected={n}"), &mut f);
        let (p, edits) = repair(&old, &new, &h, &r);
        save(
            &mut book,
            seed,
            "003",
            p,
            &format!("reversed={edits:?}"),
            &mut f,
        );
        let tree = route(&old, &new, &replay);
        fs::write(format!("{OUT}/models/{seed}-004.tree"), &tree).unwrap();
        writeln!(
            f,
            "{seed} 004 {} - {tree}",
            old.terms.len() + new.terms.len()
        )
        .unwrap();
        // Independent qualification of the published checkpoints. Thresholds
        // are fixed before looking at benchmarks. Keep the highest recent score.
        let floor = evidence(&old, &h) - 0.01;
        let mut best = (f64::NEG_INFINITY, anchor);
        for g in anchor..=15 {
            let p = source(seed, g);
            let a = evidence(&p, &h);
            let b = evidence(&p, &r);
            let eligible = a >= floor && p.terms.len() <= new.terms.len();
            if eligible && b > best.0 {
                best = (b, g)
            }
            writeln!(
                gate,
                "{seed} {g} {} {a:.6} {b:.6} {eligible} {}",
                p.terms.len(),
                best.1
            )
            .unwrap();
        }
        save(
            &mut book,
            seed,
            "005",
            source(seed, best.1),
            &format!("generation={}", best.1),
            &mut f,
        );
    }
}

fn replay_inputs(seed: u64) -> (Policy, Vec<Lesson>) {
    let anchor = (5..15)
        .find(|&g| !source(seed, g).terms.is_empty())
        .unwrap();
    let old = source(seed, anchor);
    let mut base = source(seed, 15);
    for (i, t) in base.terms.iter_mut().enumerate() {
        t.weight = old.terms.get(i).map_or(0., |t| t.weight);
    }
    let mut history = sample(seed, anchor, 0, 6000);
    history.extend_from_slice(&sample(seed, 15, 0, 12000)[..6000]);
    shuffle(&mut history, seed * 100 + 15);
    (base, history)
}

pub(super) fn confirm_models(threads: usize) {
    let mut f = log("frozen", "seed arm terms private_trial order");
    for seed in 1..=3 {
        let (mut p, history) = replay_inputs(seed);
        fit(&C4, &mut p, &history, &Cfg::new(threads), seed * 1000 + 3);
        if seed == 3 {
            assert_eq!(
                p.to_text(),
                fs::read_to_string(format!("{OUT}/models/3-001-3.policy")).unwrap()
            );
        }
        let mut book = Evaluator::open(Path::new(&format!(
            "work/experiments/starts-{seed}-15-600/learning.knotrail"
        )))
        .unwrap();
        save(&mut book, seed, "confirmed", p, "3", &mut f);
    }
}

/// Same examples and vocabulary. The four new Adam orders and the mean
/// of all five weight vectors are fixed before any repeat is evaluated.
pub fn repeat(args: &[String]) {
    use super::population::measure;
    use knotrail_zero::arena::play_match;
    let threads = arg(args, "threads", 8);
    let mut out = log(
        "orders",
        "seed fit points100 games wins draws losses solved win block double prevent prepare force",
    );
    let mut frozen = vec![];
    for seed in [3, 1, 2] {
        let (base, history) = replay_inputs(seed);
        let mut mean = base.clone();
        for t in &mut mean.terms {
            t.weight = 0.;
        }
        for j in 0..5 {
            let mut p = base.clone();
            fit(&C4, &mut p, &history, &Cfg::new(threads), seed * 1000 + j);
            if j == 0 {
                assert_eq!(
                    p.to_text(),
                    fs::read_to_string(format!("{OUT}/models/{seed}-001.policy")).unwrap()
                )
            }
            for (t, a) in mean.terms.iter_mut().zip(&p.terms) {
                t.weight += a.weight / 5.;
            }
            frozen.push((seed, j.to_string(), p));
        }
        frozen.push((seed, "mean".into(), mean));
    }
    let tests = crate::direct::Tests::suite(args);
    for (seed, label, p) in frozen {
        let a = direct(&p);
        let (mut w, mut d, mut l) = (0, 0, 0);
        for key in 81001..=if seed == 3 { 81005 } else { 81001 } {
            let m = play_match(&C4, &a, &Player::rollout(100), 2401, 4, key, threads);
            w += m.wins;
            d += m.draws;
            l += m.losses;
        }
        let n = w + d + l;
        let points = (w as f64 + 0.5 * d as f64) / n as f64;
        let known = measure(&a, &tests.solved, &tests.open, threads);
        writeln!(out, "{seed} {label} {points:.7} {n} {w} {d} {l} {known}").unwrap();
        out.flush().unwrap();
        if label == "mean" || seed == 3 {
            fs::write(
                format!("{OUT}/models/{seed}-001-{label}.policy"),
                p.to_text(),
            )
            .unwrap();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::{
        game::{MINE, OFF},
        model::{Pred, Template, Term},
    };
    fn term(mask: u8, dx: i8, weight: f64) -> Term {
        Term {
            template: Template {
                preds: vec![Pred { dy: 0, dx, mask }],
            },
            weight,
            born: 1,
        }
    }
    #[test]
    fn selector_learns_an_activation_and_executes_just_that_branch() {
        let data: Vec<_> = (0..128)
            .map(|i| Example {
                active: vec![u8::from(i < 64), 1],
                gain: if i < 64 { 0.2 } else { -0.3 },
            })
            .collect();
        let tree = tree(&data.iter().collect::<Vec<_>>(), 4);
        assert_eq!(tree, "0 early late");
        let old = Policy {
            terms: vec![term(OFF, -1, 1.)],
        };
        let late = Policy {
            terms: vec![term(MINE, -1, 0.), term(OFF, 1, 1.)],
        };
        let a = routed(&old, &late, &tree);
        let mut rng = Rng::new(0);
        assert_eq!(a.choose(&C4, &C4.start(), &mut rng), 6);
        let s = C4.play(&C4.play(&C4.start(), 2), 4);
        assert_eq!(a.choose(&C4, &s, &mut rng), 0);
    }
    #[test]
    fn a_repair_must_preserve_recent_teacher_support() {
        let old = Policy {
            terms: vec![term(OFF, 1, 1.)],
        };
        let new = Policy {
            terms: vec![term(OFF, 1, -1.)],
        };
        let label = |i: usize| {
            let mut share = vec![0.; 7];
            share[i] = 1.;
            [Lesson {
                s: C4.start(),
                share,
            }]
        };
        let a = label(6);
        let b = label(0);
        assert_eq!(protect(&old, &new, &a), (old.clone(), 1));
        assert_eq!(repair(&old, &new, &a, &b).0, new);
        assert_eq!(repair(&old, &new, &a, &a).0, old);
    }
}
