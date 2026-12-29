//! Independent forced-action investigations. Cache the union of trials used by
//! the offline experiments. Each schedule is charged only its allowed trials.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Noise, Search},
    mind::Mind,
    par,
    rng::Rng,
};
use std::{fmt::Write, fs};

fn main() {
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let teacher = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let v = teacher.model.compile(&C4);
    let p = teacher.policy.compile(&C4);
    let raw = if seed == 0 {
        fs::read_to_string("results/structure/paths.txt").unwrap()
    } else {
        fs::read_to_string(format!("work/zero-iii/path-{seed}.txt")).unwrap()
    };
    let cases: Vec<_> = raw
        .lines()
        .enumerate()
        .map(|(i, r)| {
            (
                i,
                r.split_whitespace()
                    .nth(if seed == 0 { 2 } else { 1 })
                    .unwrap(),
            )
        })
        .collect();
    for record in par::map(&cases, 6, |_, &(i, s)| {
        let state = s.bytes().fold(C4.start(), |a, c| C4.play(&a, c - b'0'));
        let mut record = s.to_string();
        for &a in C4.moves(&state).as_slice() {
            let next = C4.play(&state, a);
            if let Some(z) = C4.outcome(&next) {
                write!(record, " T{}", -z as i32).unwrap();
                continue;
            }
            for t in 0..8 {
                let mut cfg = Config::new(32);
                cfg.noise = Some(Noise {
                    share: 0.35,
                    alpha: 0.4,
                });
                // Suppress the policy prior in the challenge. Order opponent
                // responses using the consequences predicted after each one.
                let leaf = if t >= 6 {
                    Leaf::Lookahead(&v)
                } else {
                    Leaf::Ordered(&v, &p)
                };
                let mut search = Search::new(
                    C4,
                    next,
                    leaf,
                    cfg,
                    Rng::of(seed, i as u64, 8 * a as u64 + t),
                );
                search.run();
                let (reply, z) = search.best();
                let ended = C4.outcome(&C4.play(&next, reply));
                assert!((-1.0..=1.0).contains(&z));
                if let Some(value) = ended {
                    assert_eq!(z, -value);
                }
                write!(
                    record,
                    "{}{}{:05}",
                    if t == 0 { ' ' } else { ',' },
                    reply,
                    (-z * 10000.).round() as i32
                )
                .unwrap();
                if ended.is_some() {
                    record.push('!');
                }
            }
        }
        record
    }) {
        println!("{record}");
    }
}
