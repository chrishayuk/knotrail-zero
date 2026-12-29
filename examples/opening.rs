//! Read legal, zero-based prefixes. Independent knobs leave search unchanged.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    model::Model,
    policy::Policy,
    rng::Rng,
};
use std::io::{self, BufRead};
fn main() {
    let m = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = m.policy.compile(&C4);
    let v = m.model.compile(&C4);
    let empty = Policy::default().compile(&C4);
    let flat = Model::default().compile(&C4);
    for line in io::stdin().lock().lines() {
        let s = line.unwrap();
        let x = s.bytes().fold(C4.start(), |x, c| C4.play(&x, c - b'0'));
        let mut out = String::new();
        for (policy, value, limits) in [
            (&p, &v, &[16, 100, 300, 1000][..]),
            (&empty, &v, &[100][..]),
            (&p, &flat, &[100][..]),
        ] {
            let mut t = Search::new(
                C4,
                x,
                Leaf::Ordered(value, policy),
                Config::new(1000),
                Rng::new(0),
            );
            let mut n = 0;
            for &limit in limits {
                while n < limit {
                    t.simulate();
                    n += 1;
                }
                out.push(char::from(b'0' + t.best().0));
            }
        }
        println!("{out}");
    }
}
