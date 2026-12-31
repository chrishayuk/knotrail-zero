//! Verify policy action streams by independently enumerating all opponent
//! replies up to and including the first refutation, if one exists.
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
use std::io;

fn win(s: State, us: bool, answers: &mut impl Iterator<Item = u8>) -> bool {
    if let Some(z) = ENV.outcome(&s) {
        return if us { z > 0. } else { z < 0. };
    }
    let legal = ENV.moves(&s);
    if us {
        let a = answers.next().expect("missing action");
        assert!(legal.as_slice().contains(&a));
        return win(ENV.play(&s, a), false, answers);
    }
    legal
        .as_slice()
        .iter()
        .all(|&a| win(ENV.play(&s, a), true, answers))
}
fn parse(line: &str) -> impl Iterator<Item = u8> + '_ {
    assert_eq!(line.len() % 2, 0);
    (0..line.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&line[i..i + 2], 16).unwrap())
}
fn main() {
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let (root, stream) = line.split_once(' ').unwrap();
        let mut s = ENV.start();
        for a in parse(root) {
            assert!(ENV.outcome(&s).is_none() && ENV.moves(&s).as_slice().contains(&a));
            s = ENV.play(&s, a);
        }
        assert_eq!((s.mine | s.theirs).count_ones() + 6, (ENV.w * ENV.h) as u32);
        let mut actions = parse(stream);
        let result = win(s, true, &mut actions);
        assert!(actions.next().is_none());
        println!("{}", result as u8);
    }
}
