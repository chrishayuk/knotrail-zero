//! Independent terminal line checker. Each line contains a full path starting at move zero.
#![allow(dead_code)]
#[cfg(not(disc))]
#[path = "../../src/game.rs"]
mod rules;
#[cfg(disc)]
#[path = "../othello/game.rs"]
mod rules;
#[cfg(not(disc))]
use rules::C4 as ENV;
#[cfg(disc)]
use rules::ENV;
use std::io;
fn main() {
    for line in io::stdin().lines() {
        let line = line.unwrap();
        assert_eq!(line.len() % 2, 0);
        let mut s = ENV.start();
        for i in (0..line.len()).step_by(2) {
            let a = u8::from_str_radix(&line[i..i + 2], 16).unwrap();
            assert!(ENV.outcome(&s).is_none() && ENV.moves(&s).as_slice().contains(&a));
            s = ENV.play(&s, a);
        }
        println!("{}", ENV.outcome(&s).unwrap() as i8);
    }
}
