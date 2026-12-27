//! ZERO-001: tic-tac-toe against its complete solution.
use crate::args::*;
use knotrail_zero::arena::{cpu, greedy};
use knotrail_zero::game::{Game, State, TTT};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::model::Model;
use knotrail_zero::par;
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::solve_all;
use std::collections::HashMap;

/// Whether a move keeps the value of the position.
pub fn keeps(game: &Game, truth: &HashMap<State, i8>, s: &State, mv: u8) -> bool {
    -truth[&game.play(s, mv)] == truth[s]
}
/// ZERO-001: tic-tac-toe, every position against the complete solution.
pub fn truth(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let game = TTT;
    let all = solve_all(&game);
    let mut open: Vec<State> = all
        .keys()
        .copied()
        .filter(|s| game.outcome(s).is_none())
        .collect();
    open.sort();
    let count = |v: i8| open.iter().filter(|s| all[*s] == v).count();
    println!(
        "positions: {} reachable, {} not finished",
        all.len(),
        open.len()
    );
    println!(
        "for the player to move: {} won, {} drawn, {} lost; the start is {}",
        count(1),
        count(0),
        count(-1),
        all[&game.start()]
    );
    let chance: f64 = open
        .iter()
        .map(|s| {
            let moves = game.moves(s);
            moves
                .as_slice()
                .iter()
                .filter(|&&m| keeps(&game, &all, s, m))
                .count() as f64
                / moves.n as f64
        })
        .sum::<f64>()
        / open.len() as f64;
    println!(
        "a random move keeps the value in {:.4} of positions",
        chance
    );
    println!("| simulations | shared | moves that keep the value | positions stored, mean | playout moves, mean | ms per position |");
    println!("|---:|---|---:|---:|---:|---:|");
    for sims in [25u32, 100, 400, 1600, 6400] {
        for share in [false, true] {
            let rows = par::map(&open, threads, |i, s| {
                let start = cpu();
                let mut search = Search::new(
                    game,
                    *s,
                    Leaf::Rollout,
                    Config {
                        share,
                        ..Config::new(sims)
                    },
                    Rng::of(11, sims as u64, i as u64),
                );
                search.run();
                (
                    keeps(&game, &all, s, search.best().0),
                    search.nodes(),
                    search.playout_moves,
                    cpu() - start,
                )
            });
            let n = rows.len() as f64;
            println!(
                "| {sims} | {} | {} of {} ({:.4}) | {:.1} | {:.0} | {:.3} |",
                if share { "graph" } else { "tree" },
                rows.iter().filter(|r| r.0).count(),
                rows.len(),
                rows.iter().filter(|r| r.0).count() as f64 / n,
                rows.iter().map(|r| r.1 as f64).sum::<f64>() / n,
                rows.iter().map(|r| r.2 as f64).sum::<f64>() / n,
                1000.0 * rows.iter().map(|r| r.3).sum::<f64>() / n,
            );
        }
    }
}
/// How a model does against the complete solution of a small game.
pub fn against_truth(
    game: &Game,
    all: &HashMap<State, i8>,
    model: &Model,
    sims: u32,
    threads: usize,
) -> (f64, f64, f64, f64) {
    let compiled = model.compile(game);
    let mut open: Vec<State> = all
        .keys()
        .copied()
        .filter(|s| game.outcome(s).is_none())
        .collect();
    open.sort();
    let n = open.len() as f64;
    let no_search = open
        .iter()
        .filter(|s| keeps(game, all, s, greedy(game, &compiled, s).0))
        .count() as f64
        / n;
    let sign = open
        .iter()
        .filter(|s| {
            let v = compiled.value(s);
            (if v > 0.33 {
                1
            } else if v < -0.33 {
                -1
            } else {
                0
            }) == all[*s]
        })
        .count() as f64
        / n;
    let with = par::map(&open, threads, |i, s| {
        let mut search = Search::new(
            *game,
            *s,
            Leaf::Lookahead(&compiled),
            Config::new(sims),
            Rng::of(13, 1, i as u64),
        );
        search.run();
        keeps(game, all, s, search.best().0)
    })
    .iter()
    .filter(|k| **k)
    .count() as f64
        / n;
    let plain = par::map(&open, threads, |i, s| {
        let mut search = Search::new(
            *game,
            *s,
            Leaf::Rollout,
            Config::new(sims),
            Rng::of(13, 2, i as u64),
        );
        search.run();
        keeps(game, all, s, search.best().0)
    })
    .iter()
    .filter(|k| **k)
    .count() as f64
        / n;
    (no_search, sign, with, plain)
}
