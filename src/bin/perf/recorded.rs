//! ZERO-PERF-006: all legal moves of recorded positions, none of them played,
//! then the played one. The positions are chosen before any run and kept in a
//! file. Here the project's own evaluator does the work, as the search does it.
//! That is the baseline for any other way of doing it.
use crate::meter::{footprint, instructions};
use knotrail_zero::arena::cpu;
use knotrail_zero::game::{Game, State, C4};
use knotrail_zero::model::{Compiled, Model, Side};
use knotrail_zero::rng::Rng;
use std::time::Instant;

/// Times the whole file is gone through, for time and instructions.
const PASSES: usize = 100;
/// FNV-1a, a name for a long list of results.
const FNV_START: u64 = 0xcbf2_9ce4_8422_2325;
const FNV_PRIME: u64 = 0x0100_0000_01b3;

/// A position of a game and the move that was played there.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Record {
    pub game: u32,
    pub s: State,
    pub played: u8,
}
/// The first positions of random games, game after game.
pub fn choose(game: &Game, count: usize, seed: u64) -> Vec<Record> {
    let mut rng = Rng::new(seed);
    let mut out = vec![];
    for number in 0.. {
        let mut s = game.start();
        while game.outcome(&s).is_none() {
            if out.len() == count {
                return out;
            }
            let moves = game.moves(&s);
            let played = moves.m[rng.below(moves.n as usize)];
            out.push(Record {
                game: number,
                s,
                played,
            });
            s = game.play(&s, played);
        }
    }
    out
}
pub fn to_text(records: &[Record]) -> String {
    let line = |r: &Record| format!("{} {} {} {}\n", r.game, r.s.mine, r.s.theirs, r.played);
    records.iter().map(line).collect()
}
pub fn from_text(text: &str) -> Option<Vec<Record>> {
    let one = |line: &str| {
        let mut n = line.split(' ');
        Some(Record {
            game: n.next()?.parse().ok()?,
            s: State {
                mine: n.next()?.parse().ok()?,
                theirs: n.next()?.parse().ok()?,
            },
            played: n.next()?.parse().ok()?,
        })
    };
    text.lines().map(one).collect()
}

/// The matches of a position as both players see it, carried along a game.
struct Carried<'a> {
    game: &'a Game,
    model: &'a Compiled,
    own: Vec<u8>,
    turned: Vec<u8>,
    scratch: Vec<u8>,
}
impl<'a> Carried<'a> {
    fn new(game: &'a Game, model: &'a Compiled) -> Self {
        let zero = vec![0; model.terms()];
        Carried {
            game,
            model,
            own: zero.clone(),
            turned: zero.clone(),
            scratch: zero,
        }
    }
    fn begin(&mut self, s: &State) {
        self.model.counts(s, &mut self.own);
        self.model.counts(&s.turned(), &mut self.turned);
    }
    /// The score after a move that is not played.
    fn attempt(&mut self, s: &State, mv: u8) -> f64 {
        let landing = self.game.landing(s, mv);
        self.model
            .raw_after(&self.turned, s, landing, &mut self.scratch)
    }
    fn play(&mut self, s: &State, mv: u8) {
        let landing = self.game.landing(s, mv);
        self.model.fill(&mut self.own, s, landing, Side::Mine);
        self.model
            .fill(&mut self.turned, &s.turned(), landing, Side::Theirs);
        std::mem::swap(&mut self.own, &mut self.turned);
    }
}
/// Go through all records once and hand on the score of every move tried.
fn pass(game: &Game, model: &Compiled, records: &[Record], mut to: impl FnMut(usize, u8, f64)) {
    let mut at = Carried::new(game, model);
    let mut before = None;
    for (i, r) in records.iter().enumerate() {
        if before != Some(r.game) {
            at.begin(&r.s);
            before = Some(r.game);
        }
        for &mv in game.moves(&r.s).as_slice() {
            to(i, mv, at.attempt(&r.s, mv));
        }
        at.play(&r.s, r.played);
    }
}
pub fn record(count: usize, seed: u64, path: &str) {
    std::fs::write(path, to_text(&choose(&C4, count, seed))).expect("a file to write");
}
/// Run one model in one process, or the memory of one hides in that of another.
pub fn trials(model_path: &str, path: &str) {
    let game = C4;
    let read = |p: &str| std::fs::read_to_string(p).expect("a file");
    let records = from_text(&read(path)).expect("records");
    let model = Model::from_text(&read(model_path)).expect("a model");
    let (small, _) = footprint();
    let compiled = model.compile(&game);
    let (now, _) = footprint();
    // Every score against the definition, and a name for all of them.
    let (mut tried, mut name) = (0u64, FNV_START);
    pass(&game, &compiled, &records, |i, mv, v| {
        let after = game.play(&records[i].s, mv);
        assert_eq!(v.to_bits(), model.raw(&game, &after).to_bits());
        tried += 1;
        for byte in v.to_bits().to_le_bytes() {
            name = (name ^ byte as u64).wrapping_mul(FNV_PRIME);
        }
    });
    let mut keep = 0.0;
    let (start, begun) = (cpu(), instructions());
    for _ in 0..PASSES {
        pass(&game, &compiled, &records, |_, _, v| keep += v);
    }
    let (time, work) = (cpu() - start, instructions() - begun);
    std::hint::black_box(keep);
    let (_, peak) = footprint();
    let steps = steps(&game, &compiled, &records);
    let all = (tried * PASSES as u64) as f64;
    println!(
        "| {path} | {} | {} | {tried} | {name:016x} | {:.3} | {:.0} | {:.2} | {:.2} | {} | {} |",
        model.terms.len(),
        records.len(),
        1e6 * time / all,
        work as f64 / all,
        steps[steps.len() / 2],
        steps[steps.len() - 1],
        now.saturating_sub(small) / 1024,
        peak / 1024
    );
}
/// Microseconds of each step, all moves tried and one made, in rising order.
/// Each step is the median of all passes, so that other programs matter less.
fn steps(game: &Game, model: &Compiled, records: &[Record]) -> Vec<f64> {
    let mut times = vec![Vec::with_capacity(PASSES); records.len()];
    for _ in 0..PASSES {
        let mut at = Carried::new(game, model);
        for (i, r) in records.iter().enumerate() {
            let start = Instant::now();
            if i == 0 || records[i - 1].game != r.game {
                at.begin(&r.s);
            }
            for &mv in game.moves(&r.s).as_slice() {
                std::hint::black_box(at.attempt(&r.s, mv));
            }
            at.play(&r.s, r.played);
            times[i].push(1e6 * start.elapsed().as_secs_f64());
        }
    }
    let mut out: Vec<f64> = times
        .iter_mut()
        .map(|t| {
            t.sort_by(f64::total_cmp);
            t[t.len() / 2]
        })
        .collect();
    out.sort_by(f64::total_cmp);
    out
}
pub fn trials_head() {
    println!("| positions from | terms | positions | moves tried | name of all scores | us per move tried, the played move included | instructions per move tried, the played move included | us per position, median | slowest | KiB for the compiled model | KiB of the process at its peak |");
    println!("|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn records_are_the_same_for_a_seed_and_survive_a_file() {
        let few = choose(&C4, 50, 7);
        assert_eq!(few.len(), 50);
        assert_eq!(few, choose(&C4, 500, 7)[..50]);
        assert_ne!(few, choose(&C4, 50, 8));
        assert_eq!(from_text(&to_text(&few)).unwrap(), few);
    }
    #[test]
    fn carried_scores_equal_the_definition() {
        let model = Model::from_text(include_str!("../../../bench/c4-seed-1.model")).unwrap();
        let records = choose(&C4, 60, 9);
        let mut tried = 0;
        pass(&C4, &model.compile(&C4), &records, |i, mv, v| {
            let after = C4.play(&records[i].s, mv);
            assert_eq!(v.to_bits(), model.raw(&C4, &after).to_bits());
            tried += 1;
        });
        assert!(tried > records.len());
    }
}
