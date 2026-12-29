//! A single Guided search with a per-call process CPU allowance. Reports actual simulations.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    rng::Rng,
};
use std::io::{self, BufRead};
fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut t) },
        0
    );
    1e6 * t.tv_sec as f64 + t.tv_nsec as f64 / 1e3
}
fn main() {
    let m = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = m.policy.compile(&C4);
    let v = m.model.compile(&C4);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (us, seq) = line.split_once(' ').unwrap();
        let budget = us.parse::<f64>().unwrap();
        let x = seq.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let start = cpu();
        let mut tree = Search::new(
            C4,
            x,
            Leaf::Ordered(&v, &p),
            Config::new(u32::MAX),
            Rng::new(0),
        );
        loop {
            tree.simulate();
            if cpu() - start >= budget {
                break;
            }
        }
        let a = tree.best().0;
        let count = tree.sims;
        drop(tree);
        println!("{a} {count} {}", cpu() - start);
    }
}
