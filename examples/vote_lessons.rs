//! Zero Guided plays itself, and writes down where its search went on every board.
//! vote_lessons MODEL BOARDS SIMS SEED THREADS KEPT > lessons
//! A line is the moves so far, then the share of the search that each column got.
use knotrail_zero::{
    game::{State, C4},
    mcts::{Config, Leaf, Search},
    mind::Mind,
    rng::Rng,
};
use std::{collections::HashSet, env, fs, io::Write};

/// The same board however it was reached, and its mirror image.
pub fn same(s: &State) -> (u64, u64) {
    let flip = |v: u64| {
        (0..64)
            .filter(|i| v >> i & 1 == 1 && i % 8 < 7)
            .map(|i| 1u64 << (i / 8 * 8 + 6 - i % 8))
            .sum::<u64>()
    };
    (s.mine, s.theirs).min((flip(s.mine), flip(s.theirs)))
}
/// foundation/direct/bits.h: half of the openings of six moves are never searched here.
pub fn held_out(s: &State) -> bool {
    let turn = |v: u64| {
        (0..64)
            .filter(|i| v >> i & 1 == 1)
            .map(|i| 1u64 << (7 * (i % 8) + i / 8))
            .sum::<u64>()
    };
    let flip = |v: u64| (0..7).fold(0, |r, i| r | (v >> (7 * i) & 63) << (7 * (6 - i)));
    let (a, b) = (turn(s.mine), turn(s.theirs));
    let x = (2 * a + b)
        .min(2 * flip(a) + flip(b))
        .wrapping_mul(0x9e3779b97f4a7c15);
    (x ^ x >> 31) & 1 == 1
}
fn main() {
    let a: Vec<String> = env::args().collect();
    let mind = Mind::from_text(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    let (boards, sims, seed, threads) = (n(2), n(3) as u32, n(4) as u64, n(5));
    let kept: HashSet<_> = (fs::read_to_string(&a[6]).unwrap().lines())
        .map(|l| same(&l.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'))))
        .collect();
    assert!(!kept.is_empty());
    let (value, policy) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    std::thread::scope(|t| {
        for j in 0..threads {
            let (kept, value, policy) = (&kept, &value, &policy);
            t.spawn(move || {
                let mut rng = Rng::new(seed * 1_000_003 + j as u64);
                let mut done = 0;
                while done < boards / threads {
                    let (mut s, mut line, mut out) = (C4.start(), String::new(), String::new());
                    let random = rng.below(16);
                    while C4.outcome(&s).is_none() {
                        let ply = line.len();
                        if ply == 6 && held_out(&s) || kept.contains(&same(&s)) {
                            break;
                        }
                        let moves = C4.moves(&s);
                        let mut pick = moves.as_slice()[rng.below(moves.as_slice().len())];
                        if ply >= random {
                            let leaf = Leaf::Ordered(value, policy);
                            let mut tree =
                                Search::new(C4, s, leaf, Config::new(sims), Rng::new(rng.draw()));
                            tree.run();
                            let mut share = [0.; 7];
                            for (m, n, _) in tree.moves() {
                                share[m as usize] = n as f64 / sims as f64;
                            }
                            if moves.as_slice().len() > 1 {
                                let best = tree.best().0;
                                let row: Vec<_> = share.iter().map(|x| format!("{x:.4}")).collect();
                                out += &format!("x{line} {best} {}\n", row.join(" "));
                                done += 1;
                            }
                            if rng.below(100) >= 15 {
                                pick = tree.best().0;
                            }
                        }
                        s = C4.play(&s, pick);
                        line.push((b'0' + pick) as char);
                    }
                    std::io::stdout().lock().write_all(out.as_bytes()).unwrap();
                }
            });
        }
    });
}
