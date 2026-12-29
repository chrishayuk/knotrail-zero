//! Matched processor-clock and fixed simulation controls.
use super::*;
use knotrail_zero::{mcts, rng::Rng};
#[allow(dead_code)]
mod study {
    include!(concat!(env!("OUT_DIR"), "/ablate.rs"));
}
pub(super) fn neutral() -> bool {
    matches!(MODE.get(), 8 | 9)
}
pub(super) fn uniform() -> bool {
    matches!(MODE.get(), 8 | 10)
}

fn ablated(
    s: State,
    actor: &mut Engine,
    leaf: study::Leaf,
    mut done: impl FnMut(u64) -> bool,
) -> (u8, u64) {
    let mut t = study::Search::new(C4, s, leaf, study::Config::new(u32::MAX), Rng::new(0));
    let mut scores = [0f32; 7];
    t.simulate();
    if !uniform() {
        scores = actor.scores(&s, true);
        let study::Leaf::Ordered(_, p) = leaf else {
            unreachable!()
        };
        let mut dump = t.dump();
        let e = &mut dump.nodes[0].edges;
        let mut legacy: Vec<_> = e.iter().map(|x| p.raw(&s, C4.landing(&s, x.mv))).collect();
        let mut direct: Vec<_> = e
            .iter()
            .map(|x| 4. * scores[x.mv as usize] as f64)
            .collect();
        policy::softmax(&mut legacy);
        policy::softmax(&mut direct);
        for ((x, a), b) in e.iter_mut().zip(legacy).zip(direct) {
            x.prior = ((a + b) * 0.5).max(f64::MIN_POSITIVE)
        }
        t = study::Search::restore(C4, leaf, study::Config::new(u32::MAX), &dump);
    }
    while !done(t.sims) {
        t.simulate()
    }
    let mut best = (C4.moves(&s).m[0], 0, f64::NEG_INFINITY);
    for &a in C4.moves(&s).as_slice() {
        if scores[a as usize] > scores[best.0 as usize] {
            best.0 = a
        }
    }
    for (a, n, q) in t.moves() {
        if scores[a as usize].is_finite() && n > 0 && (n > best.1 || n == best.1 && q > best.2) {
            best = (a, n, q)
        }
    }
    (best.0, t.sims)
}
pub(super) fn run(name: &str) {
    MODE.set(match name {
        "neutral" => 8,
        "policy" => 9,
        "evaluation" => 10,
        "uct" | "I" | "II" => 0,
        _ => panic!(),
    });
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let mut actor = Engine::new(Role::Guided);
    for row in io::stdin().lock().lines() {
        let row = row.unwrap();
        let mut tokens = row.split_whitespace();
        let fixed: u64 = tokens.next().unwrap().parse().unwrap();
        let us: f64 = tokens.next().unwrap().parse().unwrap();
        let seed: u64 = tokens.next().unwrap().parse().unwrap();
        let s = parse(tokens.next().unwrap()).unwrap();
        let start = cpu();
        let done = |n| {
            if fixed > 0 {
                n >= fixed
            } else {
                cpu() - start >= us
            }
        };
        let (a, n) = match name {
            "II" => {
                let d = actor.decide(s, if fixed > 0 { fixed as u32 } else { u32::MAX }, || {
                    fixed == 0 && cpu() - start >= us
                });
                (d.action, d.sims)
            }
            "I" | "uct" => {
                let leaf = if name == "I" {
                    mcts::Leaf::Ordered(&v, &p)
                } else {
                    mcts::Leaf::Rollout
                };
                let mut t =
                    mcts::Search::new(C4, s, leaf, mcts::Config::new(u32::MAX), Rng::new(seed));
                loop {
                    t.simulate();
                    if done(t.sims) {
                        break;
                    }
                }
                (t.best().0, t.sims)
            }
            _ => ablated(s, &mut actor, study::Leaf::Ordered(&v, &p), done),
        };
        println!("{a} {n} {}", cpu() - start);
    }
}

#[test]
fn intact_factorial_matches_championship() {
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let mut actor = Engine::new(Role::Guided);
    for x in [
        "103",
        "13402631126055463",
        "012300",
        "363340",
        "25443152201",
    ] {
        let s = parse(x).unwrap();
        MODE.set(0);
        for n in [16, 100, 1000] {
            let (a, _) = ablated(s, &mut actor, study::Leaf::Ordered(&v, &p), |k| k == n);
            assert_eq!(a, actor.decide(s, n as u32, || false).action);
        }
        MODE.set(8);
        let mut t = study::Search::new(
            C4,
            s,
            study::Leaf::Ordered(&v, &p),
            study::Config::new(2),
            Rng::new(0),
        );
        t.simulate();
        t.simulate();
        assert_eq!(t.evals, 0);
        let e = t.dump().nodes.remove(0).edges;
        assert!(e
            .iter()
            .all(|x| (x.prior - 1. / e.len() as f64).abs() < 1e-10));
    }
}
