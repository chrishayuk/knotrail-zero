//! Post-freeze evidence sensitivity. Uses only the two self-play prefixes per pair.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    par,
    rng::Rng,
};
use std::{fmt::Write, fs};
const BUDGETS: [u32; 5] = [16, 64, 256, 1024, 4096];
fn main() {
    let teacher = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let v = teacher.model.compile(&C4);
    let p = teacher.policy.compile(&C4);
    let mut positions = vec![];
    for seed in 301001..=301003 {
        for row in fs::read_to_string(format!("results/structure/pairs-{seed}.txt"))
            .unwrap()
            .lines()
        {
            let f: Vec<_> = row.split_whitespace().collect();
            positions.extend([f[0].to_string(), f[3].to_string()]);
        }
    }
    assert_eq!(positions.len(), 618);
    for data in par::map(&positions, 6, |_, line| {
        let s = line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let mut data = line.to_string();
        for &c in C4.moves(&s).as_slice() {
            let next = C4.play(&s, c);
            let mut reply = Search::new(
                C4,
                next,
                Leaf::Ordered(&v, &p),
                Config::new(4096),
                Rng::new(0),
            );
            let mut spent = 0;
            for budget in BUDGETS {
                let z = C4.outcome(&next).unwrap_or_else(|| {
                    while spent < budget {
                        reply.simulate();
                        spent += 1;
                    }
                    reply.best().1
                });
                write!(data, " {:.7}", -z).unwrap();
            }
        }
        data
    }) {
        println!("{data}");
    }
}
