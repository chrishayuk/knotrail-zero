//! Diagnostic only. No exports to the competitive player.
use knotrail_zero::game::{State, C4};
use std::io::{self, BufRead};
mod miner;
fn board(s: &str) -> State {
    s.bytes()
        .fold(State::default(), |state, c| C4.play(&state, c - b'0'))
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    if args[1] == "mine" {
        let states: Vec<_> = io::stdin()
            .lock()
            .lines()
            .map(|line| board(&line.unwrap()))
            .collect();
        miner::mine(&states, args[2] == "shuffle");
    } else {
        panic!()
    }
}
