//! Force every legal move and ask Zero's own frozen Guided player to reply.
use knotrail_zero::{
    game::{State, C4},
    mcts::{Config, Leaf, Search},
    mind::Mind,
    par,
    rng::Rng,
};
use std::fmt::Write;
use std::fs;

fn consequence(s: State, c: u8, reply: impl FnOnce(State) -> f64) -> f64 {
    let next = C4.play(&s, c);
    -C4.outcome(&next).unwrap_or_else(|| reply(next))
}

fn main() {
    let teacher = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let v = teacher.model.compile(&C4);
    let p = teacher.policy.compile(&C4);
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let path = fs::read_to_string(format!("work/zero-iii/path-{seed}.txt")).unwrap();
    let lines: Vec<_> = path
        .lines()
        .map(|s| s.split_whitespace().nth(1).unwrap())
        .collect();
    for row in par::map(&lines, 6, |_, line| {
        let s = line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let mut row = line.to_string();
        for &c in C4.moves(&s).as_slice() {
            let q = consequence(s, c, |next| {
                let mut reply = Search::new(
                    C4,
                    next,
                    Leaf::Ordered(&v, &p),
                    Config::new(64),
                    Rng::new(0),
                );
                reply.run();
                reply.best().1
            });
            assert!((-1.0..=1.0).contains(&q));
            write!(row, " {q:.7}").unwrap();
        }
        row
    }) {
        println!("{row}");
    }
}

#[test]
fn values_from_actors_seat() {
    let s = b"010101"
        .iter()
        .fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
    assert_eq!(consequence(s, 0, |_| panic!()), 1.0);
    assert_eq!(consequence(s, 2, |_| 0.25), -0.25);
}
