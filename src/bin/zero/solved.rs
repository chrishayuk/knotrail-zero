//! Connect Four positions with a known value.
use crate::args::*;
use knotrail_zero::arena::{Kind, Player};
use knotrail_zero::exam::{answers, questions, SOLVER_NODES};
use std::sync::Arc;

/// Late positions solved exactly, and who keeps their value.
pub fn solved(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let want = arg(args, "positions", 300usize);
    let limit: u64 = arg(args, "limit", SOLVER_NODES);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&game));
    let (positions, tried) = questions(&game, want, limit, threads);
    let n = positions.len() as f64;
    let count = |v: i8| positions.iter().filter(|p| p.value == v).count();
    println!("{} positions solved of {tried} tried (limit {limit} nodes); for the player to move {} won, {} drawn, {} lost", positions.len(), count(1), count(0), count(-1));
    let agree = positions
        .iter()
        .filter(|q| {
            let x = model.value(&q.s);
            (if x > 0.33 {
                1
            } else if x < -0.33 {
                -1
            } else {
                0
            }) == q.value
        })
        .count() as f64
        / n;
    let decided: Vec<_> = positions.iter().filter(|q| q.value != 0).collect();
    let side = decided
        .iter()
        .filter(|q| (model.value(&q.s) > 0.0) == (q.value > 0))
        .count() as f64
        / decided.len().max(1) as f64;
    println!("learned value: right class (won, drawn, lost) {agree:.4}; right side on the {} decided positions {side:.4}", decided.len());
    let chance = positions.iter().map(|q| q.chance()).sum::<f64>() / n;
    println!("| player | moves that keep the value |");
    println!("|---|---:|");
    println!("| random | {chance:.4} |");
    let mut players = vec![Player::Greedy(model.clone())];
    for sims in [100, 1000, 10000] {
        players.push(Player::rollout(sims));
    }
    for sims in [30, 100, 300, 1000] {
        players.push(Player::learned(sims, Kind::Lookahead, &model));
    }
    for sims in [30, 100, 300, 1000, 10000] {
        players.push(Player::learned(sims, Kind::Mixed, &model));
    }
    for p in players {
        let right = answers(&game, &p, &positions, threads);
        let kept = right.iter().filter(|k| **k).count() as f64 / n;
        println!("| {} | {kept:.4} |", p.name());
    }
}
