//! No access to examinations. Outcomes come from trying a first action
//! and committing to an unmodified policy on all remaining own turns.
use super::*;
use knotrail_zero::starts::{starts, Kind};
use std::collections::BTreeMap;
struct Target {
    choices: Vec<Choice>,
    good: u8,
    known: u8,
}
fn label(b: &Bank, s: State, calls: &mut usize, limit: usize) -> Option<Target> {
    let choices = b.choices(s);
    if choices.len() < 2 {
        return None;
    }
    let (mut good, mut known) = (0, 0);
    for c in &choices {
        let mut unknown = false;
        for j in 0..5 {
            let (z, n, _) = verify_with_limit(
                s,
                |_, x| {
                    if x == s {
                        c.m
                    } else {
                        b.dict.choose(&C4, &x, j)
                    }
                },
                512.min(limit - *calls),
            );
            *calls += n;
            if z == 'W' {
                good |= 1 << c.m;
                break;
            }
            unknown |= z == '?'
        }
        if !unknown || good & (1 << c.m) != 0 {
            known |= 1 << c.m
        }
    }
    (good != 0).then_some(Target {
        choices,
        good,
        known,
    })
}
struct Fit {
    w: Vec<f64>,
    sum: Vec<f64>,
}
impl Fit {
    fn new(n: usize) -> Self {
        Self {
            w: vec![0.; n],
            sum: vec![1.; n],
        }
    }
    fn update(&mut self, r: &Target, one: bool) {
        let good = if one {
            1u8 << r.good.trailing_zeros()
        } else {
            r.good
        };
        for a in &r.choices {
            if good & (1 << a.m) == 0 {
                continue;
            }
            for c in &r.choices {
                if r.known & (1 << c.m) == 0 || good & (1 << c.m) != 0 {
                    continue;
                }
                let delta = 1. / (1. + (a.score(&self.w) - c.score(&self.w)).exp());
                for (row, sign) in [(a, 1.), (c, -1.)] {
                    for &i in &row.features {
                        self.sum[i] += delta * delta;
                        self.w[i] += 0.08 * sign * delta / self.sum[i].sqrt();
                    }
                }
            }
        }
    }
    fn rule(&self) -> Rule {
        Rule {
            weights: self.w.clone(),
            margin: 0.,
            carry: 0.,
        }
    }
}
type Panel = Vec<(State, bool)>;
pub(super) fn panel(b: &Bank, s: u64) -> (Panel, HashSet<State>) {
    let mut seen = HashSet::new();
    let mut out = vec![];
    for line in fs::read_to_string(format!("work/specialise/teacher-{s}-500/boards"))
        .unwrap()
        .lines()
    {
        let (a, c) = line.split_once(' ').unwrap();
        let root = State {
            mine: a.parse().unwrap(),
            theirs: c.parse().unwrap(),
        };
        if !seen.insert(canonical(root)) {
            continue;
        }
        let (old, n, _) = verify_with_limit(root, |_, x| Rule::base().act(b, x, NONE).0, 512);
        if n == 1 && old == 'W' {
            continue;
        }
        let won = old == 'W';
        if won
            || (0..5).any(|j| {
                let (z, k, _) = verify_with_limit(root, |_, x| b.dict.choose(&C4, &x, j), 512);
                z == 'W' && k > 1
            })
        {
            out.push((root, won));
            if out.len() == 768 {
                break;
            }
        }
    }
    // Recheck exact old status before using any bounded result as protection.
    for (r, old) in &mut out {
        *old = prove(*r, NONE, &mut 5_000_000, &|x, j| Rule::base().act(b, x, j)).unwrap()
    }
    (out, seen)
}
struct Cache {
    states: RefCell<HashMap<State, (Vec<Choice>, usize)>>,
}
impl Cache {
    fn score(&self, b: &Bank, panel: &Panel, rule: &Rule) -> (usize, usize) {
        let mut kept = 0;
        let mut added = 0;
        for &(root, old) in panel {
            let result = prove(root, NONE, &mut 8192, &|x, j| {
                if rule.weights.is_empty() {
                    return rule.act(b, x, j);
                }
                let mut history = self.states.borrow_mut();
                let (options, preferred) = history
                    .entry(x)
                    .or_insert_with(|| (b.choices(x), b.old.select(&b.dict, &C4, &x)));
                rule.pick(options, *preferred, j)
            });
            if result == Some(true) {
                if old {
                    kept += 1
                } else {
                    added += 1
                }
            }
        }
        (kept, added)
    }
}
fn train(d: &Dirs, seed: u64, end: u32) {
    let b = bank(seed);
    let (panel, blocked) = panel(&b, seed);
    let protected = panel.iter().filter(|v| v.1).count();
    assert!(protected > 0);
    let mut report=log(d,&format!("study-{seed}"),"g positions disputes probes uniform directed after_agreement multiple calls panel protected kept acquired revision margin carry");
    let mut boards = BufWriter::new(fs::File::create(format!("{}/boards-{seed}", d.work)).unwrap());
    let mut evidence = log(
        d,
        &format!("evidence-{seed}"),
        "g uniform_cost active_cost uniform_contrasts active_contrasts after_same_side",
    );
    let mut active = Rule::base();
    let mut revision = 0;
    let mut score = (protected, protected);
    let mut uniform = Fit::new(b.width());
    let mut set = Fit::new(b.width());
    let mut one = Fit::new(b.width());
    let mut selected = log(d, &format!("gates-{seed}"), "g margin carry kept acquired");
    let mut priority = Fit::new(b.width());
    let mut budgets = (end > 500).then(|| {
        log(
            d,
            &format!("budget-{seed}"),
            "step calls random_contrasts priority_calls priority_contrasts priority_probes",
        )
    });
    for g in 1..=end {
        let mut rng = Rng::of(1600001, seed, g.into());
        let mut positions = vec![];
        let mut distinct = HashSet::new();
        for mut state in starts(&C4, Kind::Random, &[], 48, rng.draw()) {
            let mut history = [NONE; 2];
            let mut prior_agreement = false;
            let mut own_agreement = [false; 2];
            for turn in 0..16 {
                let prev = &mut history[turn % 2];
                let votes = b.dict.votes(&C4, &state);
                let disputed = !votes.contains(&31);
                let id = canonical(state);
                if distinct.insert(id) && !blocked.contains(&id) {
                    positions.push((state, disputed, prior_agreement, own_agreement[turn % 2]));
                }
                prior_agreement |= !disputed;
                own_agreement[turn % 2] |= !disputed;
                let (mut m, owner) = active.act(&b, state, *prev);
                *prev = owner;
                if rng.below(5) == 0 {
                    let legal = C4.moves(&state);
                    m = legal.m[rng.below(legal.n as usize)];
                    *prev = NONE;
                }
                state = C4.play(&state, m);
                if C4.outcome(&state).is_some() {
                    break;
                }
            }
        }
        for i in 0..positions.len() {
            let j = i + rng.below(positions.len() - i);
            positions.swap(i, j)
        }
        let disputes = positions.iter().filter(|x| x.1).count();
        let n = disputes.min(64);
        let mut calls = 0;
        let mut targets = BTreeMap::new();
        for &(x, _, _, _) in positions
            .iter()
            .take(n)
            .chain(positions.iter().filter(|x| x.1).take(n))
        {
            targets.entry(x).or_insert_with(|| {
                writeln!(boards, "{} {}", x.mine, x.theirs).unwrap();
                let before = calls;
                let target = label(&b, x, &mut calls, usize::MAX);
                (target, calls - before)
            });
        }
        let (mut u, mut a, mut later, mut multi) = (0, 0, 0, 0);
        let (mut cu, mut ca, mut contrast_u, mut contrast_a, mut later_same) = (0, 0, 0, 0, 0);
        for (s, _, _, _) in positions.iter().take(n) {
            cu += targets[s].1;
            if let Some(r) = &targets[s].0 {
                contrast_u += usize::from(r.known != r.good);
                uniform.update(r, false);
                u += 1;
            }
        }
        for (s, _, agree, same) in positions.iter().filter(|x| x.1).take(n) {
            ca += targets[s].1;
            if let Some(r) = &targets[s].0 {
                contrast_a += usize::from(r.known != r.good);
                later_same += usize::from(*same);
                one.update(r, true);
                set.update(r, false);
                a += 1;
                later += usize::from(*agree);
                multi += usize::from(r.good.count_ones() > 1);
            }
        }
        writeln!(
            evidence,
            "{g} {cu} {ca} {contrast_u} {contrast_a} {later_same}"
        )
        .unwrap();
        if let Some(out) = &mut budgets {
            // Uniform roots consume no verifier calls on consensus. With an
            // equal budget they reach exactly the first n disputes above.
            let mut ranked: Vec<_> = positions.iter().filter(|x| x.1).map(|x| x.0).collect();
            ranked.sort_by_cached_key(|x| {
                b.dict
                    .votes(&C4, x)
                    .iter()
                    .map(|mask| mask.count_ones())
                    .max()
                    .unwrap()
            });
            let (mut cost, mut useful, mut probes) = (0, 0, 0);
            for root in ranked {
                if cost == ca {
                    break;
                }
                writeln!(boards, "{} {}", root.mine, root.theirs).unwrap();
                probes += 1;
                if let Some(t) = label(&b, root, &mut cost, ca) {
                    useful += usize::from(t.good != t.known);
                    priority.update(&t, false);
                }
            }
            assert_eq!(cost, ca);
            writeln!(out, "{g} {ca} {contrast_a} {cost} {useful} {probes}").unwrap();
            if g % 250 == 0 {
                fs::write(file(d, seed, g, "priority"), priority.rule().text()).unwrap();
            }
        }
        if g % 25 == 0 {
            let cache = Cache {
                states: RefCell::new(HashMap::new()),
            };
            for margin in [0., 0.5, 1., 2., 4., 8.] {
                for carry in [0., 0.5, 1.5] {
                    let candidate = Rule {
                        margin,
                        carry,
                        ..set.rule()
                    };
                    let (kept, added) = cache.score(&b, &panel, &candidate);
                    writeln!(selected, "{g} {margin} {carry} {kept} {added}").unwrap();
                    if kept * 100 >= 95 * protected && (kept + added, kept) > score {
                        score = (kept + added, kept);
                        active = candidate;
                        revision = g;
                    }
                }
            }
            for (name, rule) in [
                ("guard", active.clone()),
                ("set", set.rule()),
                ("single", one.rule()),
                ("uniform", uniform.rule()),
            ] {
                let text = rule.text();
                assert_eq!(Rule::parse(&text, b.width()), Some(rule));
                fs::write(file(d, seed, g, name), text).unwrap()
            }
            report.flush().unwrap()
        }
        writeln!(report,"{g} {} {disputes} {n} {u} {a} {later} {multi} {calls} {} {protected} {} {} {revision} {} {}",positions.len(),panel.len(),score.1,score.0-score.1,active.margin,active.carry).unwrap();
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    fs::create_dir_all(format!("{}/rules", d.out)).unwrap();
    par::map(&ALL, threads, |_, &s| train(d, s, 500));
}

pub(super) fn extend(d: &Dirs, threads: usize) {
    assert_ne!(d.out, "results/select");
    fs::create_dir_all(format!("{}/rules", d.out)).unwrap();
    par::map(&ALL, threads, |_, &s| train(d, s, 1000));
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ties_and_unresolved_proposals_are_not_negatives() {
        let mut fit = Fit::new(3);
        let options = (0..3u8)
            .map(|m| Choice {
                m,
                supporters: 1usize << m,
                features: vec![m as usize],
            })
            .collect();
        let mut target = Target {
            choices: options,
            good: 3,
            known: 3,
        };
        fit.update(&target, false);
        assert_eq!(fit.w, vec![0.; 3]);
        target.known = 7;
        fit.update(&target, false);
        assert!(fit.w[0] > 0. && fit.w[1] > 0. && fit.w[2] < 0.);
    }
}
