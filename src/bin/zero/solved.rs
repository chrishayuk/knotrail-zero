//! Connect Four positions with a known value.
use crate::args::*;
use knotrail_zero::arena::{Kind, Player};
use knotrail_zero::par;
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::Solver;
use std::sync::Arc;

/// Late positions solved exactly, and who keeps their value.
pub fn solved(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let want = arg(args, "positions", 300usize);
    let limit: u64 = arg(args, "limit", 3_000_000);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&game));
    // Positions from games of weak searchers that often move at random.
    let seeds: Vec<u64> = (0..want as u64 * 2).collect();
    let found = par::map(&seeds, threads, |_, &i| {
        let mut rng = Rng::of(4242, 9, i);
        let stop = 14 + rng.below(16);
        let mut s = game.start();
        let weak = Player::rollout(100);
        for _ in 0..stop {
            if game.outcome(&s).is_some() {
                return None;
            }
            let mv = if rng.unit() < 0.25 {
                Player::Random.choose(&game, &s, &mut rng)
            } else {
                weak.choose(&game, &s, &mut rng)
            };
            s = game.play(&s, mv);
        }
        if game.outcome(&s).is_some() {
            return None;
        }
        let mut solver = Solver::new(game, limit);
        let value = solver.solve(&s)?;
        let mut keep = vec![];
        for &m in game.moves(&s).as_slice() {
            keep.push((m, -solver.solve(&game.play(&s, m))? == value));
        }
        Some((s, value, keep))
    });
    let tried = found.len();
    let positions: Vec<_> = found.into_iter().flatten().take(want).collect();
    let n = positions.len() as f64;
    let count = |v: i8| positions.iter().filter(|p| p.1 == v).count();
    println!("{} positions solved of {tried} tried (limit {limit} nodes); for the player to move {} won, {} drawn, {} lost", positions.len(), count(1), count(0), count(-1));
    let agree = positions
        .iter()
        .filter(|(s, v, _)| {
            let x = model.value(s);
            (if x > 0.33 {
                1
            } else if x < -0.33 {
                -1
            } else {
                0
            }) == *v
        })
        .count() as f64
        / n;
    let decided: Vec<_> = positions.iter().filter(|p| p.1 != 0).collect();
    let side = decided
        .iter()
        .filter(|(s, v, _)| (model.value(s) > 0.0) == (*v > 0))
        .count() as f64
        / decided.len().max(1) as f64;
    println!("learned value: right class (won, drawn, lost) {agree:.4}; right side on the {} decided positions {side:.4}", decided.len());
    let chance = positions
        .iter()
        .map(|p| p.2.iter().filter(|k| k.1).count() as f64 / p.2.len() as f64)
        .sum::<f64>()
        / n;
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
        let kept = par::map(&positions, threads, |i, (s, _, keep)| {
            let mv = p.choose(&game, s, &mut Rng::of(77, 3, i as u64));
            keep.iter().any(|k| k.0 == mv && k.1)
        })
        .iter()
        .filter(|k| **k)
        .count() as f64
            / n;
        println!("| {} | {kept:.4} |", p.name());
    }
}
