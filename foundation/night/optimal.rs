//! Assessment only. Enumerate every legal continuation, including forced passes.
#![allow(dead_code)]
#[cfg(not(disc))]
#[path = "../../src/game.rs"]
mod rules;
#[cfg(disc)]
#[path = "../othello/game.rs"]
mod rules;
use rules::State;
#[cfg(not(disc))]
use rules::C4 as ENV;
#[cfg(disc)]
use rules::ENV;

fn value(s: State) -> i8 {
    if let Some(v) = ENV.outcome(&s) {
        return (v > 0.) as i8 - (v < 0.) as i8;
    }
    ENV.moves(&s)
        .as_slice()
        .iter()
        .map(|&a| -value(ENV.play(&s, a)))
        .max()
        .unwrap()
}
fn main() {
    for line in std::io::stdin().lines() {
        let mut s = ENV.start();
        for m in line.unwrap().split_whitespace() {
            let a = m.parse().unwrap();
            assert!(ENV.outcome(&s).is_none() && ENV.moves(&s).as_slice().contains(&a));
            s = ENV.play(&s, a);
        }
        assert_eq!((s.mine | s.theirs).count_ones() + 6, (ENV.w * ENV.h) as u32);
        let mut row = Vec::new();
        for &a in ENV.moves(&s).as_slice() {
            row.push(format!("{}={}", a, -value(ENV.play(&s, a))));
        }
        println!("{}", row.join(" "));
    }
}
