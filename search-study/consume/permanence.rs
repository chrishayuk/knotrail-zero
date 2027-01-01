// Independent full tree check of the permanence target, including pass.
#![allow(dead_code)]
mod game;
use game::{State, ENV};
fn visit(s: State, seen: &mut u64, count: &mut u64) {
    *count += 1;
    if ENV.outcome(&s).is_some() {
        return;
    }
    for &m in ENV.moves(&s).as_slice() {
        let b = ENV.play(&s, m);
        *seen |= s.theirs & b.theirs;
        visit(b, seen, count);
    }
}
fn main() {
    for line in std::io::stdin().lines() {
        let p: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|t| t.parse().unwrap())
            .collect();
        assert!((p[0] | p[1]).count_ones() >= 58);
        let mut changed = 0;
        let mut n = 0;
        visit(
            State {
                mine: p[0],
                theirs: p[1],
            },
            &mut changed,
            &mut n,
        );
        println!("{} {n}", (p[0] | p[1]) & !changed);
    }
}
