//! Offline evidence from rules-only finite horizon games.
//! The deployed student never calls this example.
use knotrail_zero::game::{State, C4};
use std::io::{self, BufRead};

fn value(s: &State, remaining: usize, visits: &mut u64) -> i8 {
    *visits += 1;
    if let Some(z) = C4.outcome(s) {
        return z as i8;
    }
    if remaining == 0 {
        return 0;
    }
    C4.moves(s)
        .as_slice()
        .iter()
        .map(|&c| -value(&C4.play(s, c), remaining - 1, visits))
        .max()
        .unwrap()
}
fn label(s: &State, horizon: usize, visits: &mut u64) -> String {
    assert!(horizon > 0 && C4.outcome(s).is_none());
    let mut z = [-2; 7];
    for &v in C4.moves(s).as_slice() {
        z[v as usize] = -value(&C4.play(s, v), horizon - 1, visits);
    }
    let best = *z.iter().max().unwrap();
    z.into_iter()
        .map(|v| {
            if v == best {
                '1'
            } else if v == -2 {
                'X'
            } else {
                '0'
            }
        })
        .collect()
}
fn main() {
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        let state = text
            .bytes()
            .fold(State::default(), |s, x| C4.play(&s, x - b'0'));
        for horizon in 1..=4 {
            let mut visits = 0;
            let mask = label(&state, horizon, &mut visits);
            println!("{horizon} {text} {mask} {visits}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_payoff_splits_at_start() {
        let mut n = 0;
        for d in 1..=4 {
            assert_eq!(label(&State::default(), d, &mut n), "1111111");
        }
        assert_eq!(n, 4 * 7 + 3 * 49 + 2 * 343 + 2401);
    }
}
