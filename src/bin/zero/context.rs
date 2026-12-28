//! Thirty-generation histories. Change only the prior, with explicit controls
//! for a different value function and for the added capacity of a split.
use crate::args::{arg, load_mind};
use knotrail_zero::{
    arena::{play_match, Kind},
    cycle::lessons,
    game::{C4, EMPTY, MINE, OFF, THEIRS},
    mind::Mind,
    model::{Pred, Term},
    policy::{cell_of, fits, softmax, Policy},
    rng::Rng,
    selfplay::{self_play, Past, Play, Side},
    teach::{fit, fit_except, grow_fixed, judge, Cfg, Lesson},
};
use std::{
    fs,
    io::{BufWriter, Write},
};
const OUT: &str = "results/context";
const N: usize = 8192;
const EXTRA: usize = 24;
fn original(seed: u64, g: u32) -> Mind {
    load_mind(&format!("work/c4-long-{seed}/gen-{g}.model"))
}
fn path(seed: u64, name: &str) -> String {
    format!("{OUT}/models/{seed}-{name}.model")
}
fn data(seed: u64, g: u32, threads: usize) -> (Vec<Lesson>, Vec<Lesson>) {
    let m = original(seed, g);
    let model = m.model.compile(&C4);
    let policy = m.policy.compile(&C4);
    let side = Side {
        kind: Kind::Ordered,
        model: Some(&model),
        policy: Some(&policy),
    };
    let play = Play {
        games: 600,
        sims: 300,
        warm: 8,
        wander: 0.03,
        threads,
        prove: false,
        noise: None,
    };
    let s = self_play(
        &C4,
        side,
        Past::NONE,
        &[],
        &play,
        seed * 1000 + g as u64,
        g * 2000,
    );
    let mut audit =
        BufWriter::new(fs::File::create(format!("work/context/{seed}-{g}.roots")).unwrap());
    for item in &s {
        writeln!(audit, "{} {}", item.s.mine, item.s.theirs).unwrap();
    }
    (lessons(&C4, &s, false), lessons(&C4, &s, true))
}
fn shape(a: &Mind, b: &Mind, drift: f64, add: f64) -> Mind {
    assert!(a.policy.terms.len() <= b.policy.terms.len());
    let mut m = b.clone();
    for (i, t) in m.policy.terms.iter_mut().enumerate() {
        if let Some(x) = a.policy.terms.get(i) {
            assert_eq!((x.born, &x.template), (t.born, &t.template));
            t.weight = if drift == 1. {
                t.weight
            } else {
                (1. - drift) * x.weight + drift * t.weight
            }
        } else {
            t.weight *= add
        }
    }
    m
}
fn average(a: &Mind, b: &Mind) -> Mind {
    let mut m = shape(a, b, 0.5, 0.5);
    m.model.bias = (a.model.bias + b.model.bias) * 0.5;
    for t in &mut m.model.terms {
        t.weight *= 0.5
    }
    for t in &a.model.terms {
        if let Some(q) = m.model.terms.iter_mut().find(|q| q.template == t.template) {
            q.weight += 0.5 * t.weight;
        } else {
            let mut t = t.clone();
            t.weight *= 0.5;
            m.model.terms.push(t)
        }
    }
    m
}

// For each historical term, choose one generic observation which best
// separates errors *within* its active moves. A residual weight on the
// intersection implements a second coefficient, leaving other moves alone.
fn split(p: &mut Policy, old: usize, data: &[Lesson]) {
    let offsets: Vec<_> = (-3..=3)
        .flat_map(|dy| (-3..=3).map(move |dx| (dy, dx)))
        .filter(|&a| a != (0, 0))
        .collect();
    let masks = [EMPTY, MINE, THEIRS, OFF];
    let compiled = p.compile(&C4);
    let mut sums = vec![(0., 0.); old * offsets.len() * 4];
    let mut totals = vec![(0., 0.); old];
    for l in data {
        let mv = C4.moves(&l.s);
        let mut v: Vec<_> = mv
            .as_slice()
            .iter()
            .map(|&m| compiled.raw(&l.s, C4.landing(&l.s, m)))
            .collect();
        softmax(&mut v);
        for (j, &m) in mv.as_slice().iter().enumerate() {
            let (x, y) = cell_of(&C4, C4.landing(&l.s, m));
            let residual = l.share[j] - v[j];
            let features: Vec<_> = offsets
                .iter()
                .enumerate()
                .map(|(k, &(dy, dx))| {
                    let mask = C4.content(&l.s, x + dx, y + dy);
                    4 * k + mask.trailing_zeros() as usize
                })
                .collect();
            for (i, t) in p.terms[..old].iter().enumerate() {
                if !fits(&C4, &t.template, &l.s, x, y) {
                    continue;
                }
                totals[i].0 += residual;
                totals[i].1 += 1.;
                for &k in &features {
                    let (s, n) = &mut sums[4 * offsets.len() * i + k];
                    *s += residual;
                    *n += 1.;
                }
            }
        }
    }
    let mut best = vec![];
    for (i, &(total, count)) in totals.iter().enumerate() {
        let mut choice = (0., 0);
        for k in 0..4 * offsets.len() {
            let (sum, n) = sums[i * 4 * offsets.len() + k];
            if n < 64. || count - n < 64. {
                continue;
            }
            let gain = sum * sum / n + (total - sum).powi(2) / (count - n) - total * total / count;
            if gain > choice.0 {
                choice = (gain, k)
            }
        }
        if choice.0 > 0. {
            best.push((choice.0, i, choice.1))
        }
    }
    best.sort_by(|a, b| b.0.total_cmp(&a.0));
    let wanted = p.terms.len() + EXTRA;
    for (_, i, k) in best {
        let mut template = p.terms[i].template.clone();
        let (dy, dx) = offsets[k / 4];
        let pred = Pred {
            dy: dy as i8,
            dx: dx as i8,
            mask: masks[k % 4],
        };
        if let Some(c) = template
            .preds
            .iter_mut()
            .find(|x| x.dx == pred.dx && x.dy == pred.dy)
        {
            c.mask &= pred.mask;
        } else {
            template.preds.push(pred)
        }
        template.preds.sort();
        if p.terms.iter().any(|x| x.template == template) {
            continue;
        }
        p.terms.push(Term {
            template,
            born: 31,
            weight: 0.,
        });
        if p.terms.len() == wanted {
            break;
        }
    }
    assert_eq!(p.terms.len(), wanted);
}

fn save(seed: u64, name: &str, m: &Mind) {
    let text = m.to_text();
    assert_eq!(Mind::from_text(&text).as_ref(), Some(m));
    fs::write(path(seed, name), text).unwrap();
}
pub fn train(args: &[String]) {
    let threads = arg(args, "threads", 8);
    fs::create_dir_all(format!("{OUT}/models")).unwrap();
    fs::create_dir_all("work/context").unwrap();
    let cfg = Cfg {
        grow: EXTRA,
        ..Cfg::new(threads)
    };
    let mut f = BufWriter::new(fs::File::create(format!("{OUT}/fit.txt")).unwrap());
    writeln!(f, "# seed name terms early_kl recent_kl frozen").unwrap();
    for seed in 1..=3 {
        let g = if seed == 2 { 9 } else { 10 };
        let a = original(seed, g);
        let b = original(seed, 30);
        if seed == 2 {
            assert_eq!(a, original(seed, 10));
        }
        let mut swapped = b.clone();
        swapped.policy = a.policy.clone();
        for (name, m) in [
            ("early", a.clone()),
            ("late", b.clone()),
            ("swap", swapped),
            ("drift", shape(&a, &b, 1., 0.)),
            ("added", shape(&a, &b, 0., 1.)),
            ("mid", shape(&a, &b, 0.5, 0.5)),
            ("average", average(&a, &b)),
        ] {
            save(seed, name, &m);
        }
        let (older, hold_old) = data(seed, g - 1, threads);
        let (now, hold_now) = data(seed, 29, threads);
        println!(
            "{seed} {} old and {} recent lessons",
            older.len(),
            now.len()
        );
        let mut mixed = older[..N / 2].to_vec();
        mixed.extend_from_slice(&now[..N / 2]);
        let mut rng = Rng::new(seed * 41);
        for i in (1..N).rev() {
            mixed.swap(i, rng.below(i + 1))
        }
        for (name, ls) in [
            ("current", &now[..N]),
            ("context", &now[..N]),
            ("replay", &mixed[..]),
            ("combined", &mixed[..]),
            ("ordinary", &mixed[..]),
            ("protected", &mixed[..]),
        ] {
            let mut m = shape(&a, &b, 0.5, 0.5);
            let old = a.policy.terms.len();
            let mut frozen = vec![false; m.policy.terms.len()];
            if name == "protected" {
                let good = crate::retain::methods::beneficial(&a.policy, &hold_old);
                for i in good {
                    frozen[i] = true;
                    m.policy.terms[i].weight = a.policy.terms[i].weight;
                }
                fit_except(&C4, &mut m.policy, ls, &cfg, seed * 100, &frozen);
            } else if name == "ordinary" {
                grow_fixed(&C4, &mut m.policy, ls, &cfg, 31, seed * 100);
            } else {
                if name == "context" || name == "combined" {
                    split(&mut m.policy, old, ls);
                }
                fit(&C4, &mut m.policy, ls, &cfg, seed * 100);
            }
            let kl = |q| judge(&C4, &m.policy, q, threads).0;
            writeln!(
                f,
                "{seed} {name} {} {:.7} {:.7} {}",
                m.policy.terms.len(),
                kl(&hold_old),
                kl(&hold_now),
                frozen.iter().filter(|x| **x).count()
            )
            .unwrap();
            save(seed, name, &m);
        }
        f.flush().unwrap();
    }
}
pub fn matches(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let confirm = args.iter().any(|x| x == "--confirm");
    let pairs = arg(args, "match-pairs", if confirm { 500 } else { 150 });
    let file = if confirm { "repeat" } else { "matches" };
    let mut f = BufWriter::new(fs::File::create(format!("{OUT}/{file}.txt")).unwrap());
    writeln!(f, "# seed arm opponent points wins draws losses").unwrap();
    for seed in 1..=3 {
        for name in [
            "mid", "average", "combined", "replay", "ordinary", "context",
        ] {
            if confirm && !matches!(name, "average" | "combined") {
                continue;
            }
            let p = load_mind(&path(seed, name)).player(&C4, 300);
            for opponent in ["early", "late"] {
                let other = load_mind(&path(seed, opponent)).player(&C4, 300);
                let s = play_match(
                    &C4,
                    &p,
                    &other,
                    pairs,
                    4,
                    if confirm { 654_433 } else { 654_432 },
                    threads,
                );
                writeln!(
                    f,
                    "{seed} {name} {opponent} {:.6} {} {} {}",
                    s.points(),
                    s.wins,
                    s.draws,
                    s.losses
                )
                .unwrap();
                f.flush().unwrap();
            }
        }
    }
}

/// Separate assessment population for the 30-generation runs. Preserve
/// the original open tactical detector and also sample a second population.
pub fn evaluate(args: &[String]) {
    use crate::{direct::LIMIT, teachers::canonical};
    use knotrail_zero::{
        arena::Player,
        exam::{choices, questions_from, SOLVER_NODES},
        game::State,
        tactics::{masters, tasks, tasks_from, Answer, Level, Set},
    };
    use std::collections::HashSet;
    let threads = arg(args, "threads", 8);
    let mut seen = HashSet::new();
    for seed in 1..=3 {
        for g in [if seed == 2 { 8 } else { 9 }, 29] {
            for l in fs::read_to_string(format!("work/context/{seed}-{g}.roots"))
                .unwrap()
                .lines()
            {
                let (a, b) = l.split_once(' ').unwrap();
                seen.insert(canonical(State {
                    mine: a.parse().unwrap(),
                    theirs: b.parse().unwrap(),
                }));
            }
        }
    }
    let original: Vec<_> = tasks(&C4, Set::Open, 300, LIMIT, threads)
        .into_iter()
        .filter(|x| x.level == Level::Double)
        .collect();
    seen.extend(original.iter().map(|t| canonical(t.s)));
    let qs: Vec<_> = questions_from(&C4, 5500, SOLVER_NODES, threads, 641_007)
        .0
        .into_iter()
        .filter(|q| q.is_open() && seen.insert(canonical(q.s)))
        .take(1793)
        .collect();
    assert_eq!(qs.len(), 1793);
    let fresh: Vec<_> = tasks_from(&C4, 641_008, 400, LIMIT, threads)
        .into_iter()
        .filter(|x| x.level == Level::Double && seen.insert(canonical(x.s)))
        .take(300)
        .collect();
    assert_eq!((original.len(), fresh.len()), (300, 300));
    let mut ledger = BufWriter::new(fs::File::create(format!("{OUT}/questions.txt")).unwrap());
    writeln!(ledger, "# mine theirs value ply legal_moves correct_moves").unwrap();
    for q in &qs {
        writeln!(
            ledger,
            "{} {} {} {} {} {}",
            q.s.mine,
            q.s.theirs,
            q.value,
            C4.ply(&q.s),
            q.keeps.len(),
            q.keeps.iter().filter(|x| x.1).count()
        )
        .unwrap();
    }
    let mut log = BufWriter::new(fs::File::create(format!("{OUT}/assessment.txt")).unwrap());
    writeln!(log,"# seed arm terms kept earlier_lost_recovered later_gains_lost both_right_lost both_wrong_fixed open_double fresh_double slower wrong unknown direct_kept").unwrap();
    let mut details = BufWriter::new(fs::File::create(format!("{OUT}/answers.txt")).unwrap());
    writeln!(
        details,
        "# seed arm solved_correct chosen_moves open_correct fresh_correct"
    )
    .unwrap();
    for seed in 1..=3 {
        let mut old = vec![];
        let mut late = vec![];
        for name in [
            "early",
            "late",
            "swap",
            "drift",
            "added",
            "mid",
            "average",
            "current",
            "context",
            "replay",
            "combined",
            "ordinary",
            "protected",
        ] {
            let m = load_mind(&path(seed, name));
            let p = m.player(&C4, 300);
            let chosen = choices(&C4, &p, &qs, threads);
            let ok = knotrail_zero::exam::kept(&qs, &chosen);
            if name == "early" {
                old = ok.clone()
            }
            if name == "late" {
                late = ok.clone()
            }
            let mut deltas = [0; 4];
            for ((&a, &b), &c) in old.iter().zip(&late).zip(&ok) {
                for (i, v) in [a && !b && c, !a && b && !c, a && b && !c, !a && !b && c]
                    .into_iter()
                    .enumerate()
                {
                    deltas[i] += usize::from(v)
                }
            }
            let direct = Player::Direct(std::sync::Arc::new(m.policy.compile(&C4)));
            let no_search = knotrail_zero::exam::kept(&qs, &choices(&C4, &direct, &qs, threads));
            let open = masters(&C4, &p, &original, LIMIT, threads);
            let check = masters(&C4, &p, &fresh, LIMIT, threads);
            let number = |xs: &[Answer], k| xs.iter().filter(|&&x| x == k).count();
            let digits = |xs: &[bool]| {
                xs.iter()
                    .map(|&b| if b { '1' } else { '0' })
                    .collect::<String>()
            };
            let solved = |xs: &[bool]| xs.iter().filter(|&&x| x).count();
            let tactical =
                |xs: &[Answer]| digits(&xs.iter().map(|x| *x == Answer::Right).collect::<Vec<_>>());
            let moves: String = chosen.iter().map(|m| char::from(b'0' + m)).collect();
            writeln!(
                details,
                "{seed} {name} {} {moves} {} {}",
                digits(&ok),
                tactical(&open),
                tactical(&check)
            )
            .unwrap();
            let changes = if name == "early" {
                "- - - -".to_owned()
            } else {
                deltas.map(|x| x.to_string()).join(" ")
            };
            writeln!(
                log,
                "{seed} {name} {} {} {changes} {} {} {} {} {} {}",
                m.policy.terms.len(),
                solved(&ok),
                number(&open, Answer::Right),
                number(&check, Answer::Right),
                number(&check, Answer::Slower),
                number(&check, Answer::Wrong),
                number(&check, Answer::Unknown),
                solved(&no_search)
            )
            .unwrap();
            log.flush().unwrap();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn t(w: f64, dx: i8) -> Term {
        Term {
            weight: w,
            born: 1,
            template: knotrail_zero::model::Template {
                preds: vec![Pred {
                    dy: 0,
                    dx,
                    mask: OFF,
                }],
            },
        }
    }
    #[test]
    fn drift_and_new_terms_are_separable() {
        let mut a = Mind::default();
        a.policy.terms.push(t(1., -1));
        let mut b = Mind::default();
        b.policy.terms = vec![t(3., -1), t(4., 1)];
        assert_eq!(
            shape(&a, &b, 1., 0.).policy.terms,
            vec![t(3., -1), t(0., 1)]
        );
        assert_eq!(
            shape(&a, &b, 0., 1.).policy.terms,
            vec![t(1., -1), t(4., 1)]
        );
        assert_eq!(average(&a, &b).policy.terms, vec![t(2., -1), t(2., 1)]);
    }
    #[test]
    fn protected_terms_are_present_while_the_others_are_fit() {
        let mut p = Policy {
            terms: vec![t(1., -1), t(1., 1)],
        };
        let l = Lesson {
            s: C4.start(),
            share: vec![0., 0., 0., 0., 0., 0., 1.],
        };
        fit_except(&C4, &mut p, &[l], &Cfg::new(1), 99, &[true, false]);
        assert_eq!(p.terms[0].weight, 1.);
        assert!(p.terms[1].weight > 1.);
    }
}
