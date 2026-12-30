#![allow(dead_code)]
mod dump;
mod game;
mod mcts;
mod model;
mod policy;
mod rng;
use game::{State, ENV};
use rng::Rng;
use std::cell::Cell;
thread_local! {
static PICK:Cell<u8>=const{Cell::new(64)};
static VALUE:Cell<bool>=const{Cell::new(false)};
}
fn blend(s: State, rollout: f64) -> f64 {
    if !VALUE.get() {
        return rollout;
    }
    let sum = |mut x: u64| {
        let mut z = 0.;
        while x != 0 {
            z += W[x.trailing_zeros() as usize];
            x &= x - 1;
        }
        z
    };
    0.6 * rollout + 0.4 * (sum(s.mine) - sum(s.theirs)).clamp(-1., 1.)
}
fn cpu() -> f64 {
    extern "C" {
        fn clock_gettime_nsec_np(clock: u32) -> u64;
    }
    unsafe { clock_gettime_nsec_np(12) as f64 / 1000. }
}
fn ab(s: State, d: u32, mut lo: i32, hi: i32) -> i32 {
    if let Some(x) = ENV.outcome(&s) {
        return 100 * x as i32;
    }
    if d == 0 {
        return s.mine.count_ones() as i32 - s.theirs.count_ones() as i32;
    }
    for &m in ENV.moves(&s).as_slice() {
        lo = lo.max(-ab(ENV.play(&s, m), d - 1, -hi, -lo));
        if lo >= hi {
            break;
        }
    }
    lo
}
fn main() {
    for row in std::io::stdin().lines() {
        let r = row.unwrap();
        let mut t = r.split_whitespace().map(|v| v.parse::<u64>().unwrap());
        let s = State {
            mine: t.next().unwrap(),
            theirs: t.next().unwrap(),
        };
        let seed = t.next().unwrap();
        let ply = t.next().unwrap();
        let sims = t.next().unwrap() as u32;
        let budget = t.next().unwrap() as f64;
        let p = t.next().unwrap() as u8;
        PICK.set(p);
        VALUE.set(t.next().unwrap() == 1);
        let start = cpu();
        let (a, n) = if p == 65 {
            (
                *ENV.moves(&s)
                    .as_slice()
                    .iter()
                    .max_by_key(|&&m| -ab(ENV.play(&s, m), 2, -101, 101))
                    .unwrap(),
                0,
            )
        } else {
            let mut u = mcts::Search::new(
                ENV,
                s,
                mcts::Leaf::Rollout,
                mcts::Config::new(sims),
                Rng::of(677403, seed, ply),
            );
            if budget > 0. {
                while u.sims < 2 || cpu() - start < budget {
                    u.simulate();
                }
            } else {
                u.run();
            }
            (u.best().0, u.sims)
        };
        println!("{a} {n} {}", cpu() - start);
    }
}
