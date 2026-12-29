//! Rules and random experience generator only. A pass has no board effect.
use std::io::{self, BufRead};
#[allow(dead_code)]
#[path = "../../src/rng.rs"]
mod rng;
use rng::Rng;
const WEST: u64 = 0x0101010101010101;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Board(u64, u64);
fn step(x: u64, d: i32) -> u64 {
    let mask = match d {
        1 | 9 | -7 => !(WEST << 7),
        -1 | -9 | 7 => !WEST,
        _ => !0,
    };
    if d > 0 {
        (x & mask) << d
    } else {
        (x & mask) >> -d
    }
}
const DIR: [i32; 8] = [-9, -8, -7, -1, 1, 7, 8, 9];
impl Board {
    fn start() -> Self {
        Self((1 << 28) | (1 << 35), (1 << 27) | (1 << 36))
    }
    fn swap(self) -> Self {
        Self(self.1, self.0)
    }
    fn legal(self) -> u64 {
        let mut out = 0;
        for d in DIR {
            let mut line = step(self.0, d) & self.1;
            for _ in 0..5 {
                line |= step(line, d) & self.1;
            }
            out |= step(line, d);
        }
        out & !(self.0 | self.1)
    }
    fn play(self, b: u64) -> Self {
        assert!(b.count_ones() == 1 && b & (self.0 | self.1) == 0);
        let mut captures = 0;
        for d in DIR {
            let mut p = step(b, d);
            let mut taken = 0;
            while p & self.1 != 0 {
                taken |= p;
                p = step(p, d);
            }
            if p & self.0 != 0 {
                captures |= taken
            }
        }
        assert_ne!(captures, 0);
        Self(self.1 ^ captures, self.0 | b | captures)
    }
    fn result(self) -> Option<i32> {
        (self.legal() == 0 && self.swap().legal() == 0)
            .then(|| (self.0.count_ones() as i32 - self.1.count_ones() as i32).signum())
    }
}
fn bits(mut v: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if v == 0 {
            return None;
        }
        let b = v & v.wrapping_neg();
        v ^= b;
        Some(b)
    })
}
fn generate(seed: u64, count: u64) {
    for game in 0..count {
        let mut random = Rng::of(seed, 8, game);
        let mut s = Board::start();
        let mut passes = 0;
        let mut seq = String::new();
        loop {
            let legal = s.legal();
            if legal == 0 {
                assert!(s.result().is_none());
                s = s.swap();
                passes += 1;
                seq.push_str("--");
                continue;
            }
            let b = bits(legal)
                .nth(random.below(legal.count_ones() as usize))
                .unwrap();
            seq.push_str(&format!("{:02x}", b.trailing_zeros()));
            let next = s.play(b);
            if let Some(z) = next.result() {
                println!("{:x} {:x} {:x} {} {} {}", s.0, s.1, next.1, -z, passes, seq);
                break;
            }
            s = next;
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args[1] == "generate" {
        generate(args[2].parse().unwrap(), args[3].parse().unwrap());
        return;
    }
    assert_eq!(args[1], "labels");
    for line in io::stdin().lock().lines() {
        let v: Vec<_> = line
            .unwrap()
            .split_whitespace()
            .take(2)
            .map(|x| u64::from_str_radix(x, 16).unwrap())
            .collect();
        let s = Board(v[0], v[1]);
        for b in bits(s.legal()) {
            let t = s.play(b);
            println!("{:x} {:x} {:x} {}", s.0, s.1, t.1, t.result().unwrap_or(2));
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn paths(s: Board, d: u32) -> usize {
        if d == 0 {
            return 1;
        }
        let legal = s.legal();
        if legal == 0 {
            return if s.result().is_some() {
                1
            } else {
                paths(s.swap(), d - 1)
            };
        }
        bits(legal).map(|b| paths(s.play(b), d - 1)).sum()
    }
    #[test]
    fn enumeration() {
        assert_eq!(
            (1..=6)
                .map(|d| paths(Board::start(), d))
                .collect::<Vec<_>>(),
            [4, 12, 56, 244, 1396, 8200]
        )
    }
    #[test]
    fn pass() {
        let s = Board(2, 1);
        assert_eq!(s.legal(), 0);
        assert_eq!(s.result(), None);
        assert_eq!(s.swap().legal(), 4);
        assert_eq!(s.swap().play(4).result(), Some(-1));
        assert_eq!(Board(1, 0x8000).result(), Some(0))
    }
    #[test]
    fn no_wrap() {
        assert_eq!(Board(1 << 7, 1 << 8).legal(), 0)
    }
}
