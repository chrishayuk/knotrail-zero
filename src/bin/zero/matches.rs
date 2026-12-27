//! Matches of a learned player against fixed ones and against its own past.
use crate::args::*;
use knotrail_zero::arena::{play_match, Kind, Player};
use std::sync::Arc;

/// ZERO-004: every kind of player against the same two references, with the
/// processor time each needs for a move.
pub fn arena(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let seed: u64 = arg(args, "seed", 1);
    let opening = opening_of(&game);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&game));
    println!(
        "model: {} terms, {} placement tests per evaluation",
        model.terms(),
        model.tests()
    );
    let refs = [
        Player::rollout(arg(args, "ref1", 300)),
        Player::rollout(arg(args, "ref2", 3000)),
    ];
    let mut players = vec![Player::Random];
    for sims in [30, 100, 300, 1000, 3000, 10000, 30000] {
        players.push(Player::rollout(sims));
    }
    players.push(Player::Greedy(model.clone()));
    for sims in [10, 30, 100, 300, 1000, 3000] {
        players.push(Player::learned(sims, Kind::Lookahead, &model));
    }
    for sims in [100, 300, 1000, 3000] {
        players.push(Player::learned(sims, Kind::Value, &model));
    }
    for sims in [30, 100, 300, 1000, 3000, 10000] {
        players.push(Player::learned(sims, Kind::Mixed, &model));
    }
    println!(
        "| player | against {} | against {} | ms per move |",
        refs[0].name(),
        refs[1].name()
    );
    println!("|---|---:|---:|---:|");
    for (i, p) in players.iter().enumerate() {
        let a = play_match(
            &game,
            p,
            &refs[0],
            pairs,
            opening,
            seed * 1000 + i as u64,
            threads,
        );
        let b = play_match(
            &game,
            p,
            &refs[1],
            pairs,
            opening,
            seed * 2000 + i as u64,
            threads,
        );
        let ms = 1000.0 * (a.cpu[0] + b.cpu[0]) / (a.moves[0] + b.moves[0]).max(1) as f64;
        println!("| {} | {} | {} | {:.3} |", p.name(), a.show(), b.show(), ms);
    }
    println!();
    println!("| learned | playouts | times the simulations | points of the learned player | learned ms per move | playouts ms per move | times the processor time |");
    println!("|---|---|---:|---:|---:|---:|---:|");
    for (kind, sims) in [
        (Kind::Lookahead, 100u32),
        (Kind::Lookahead, 300),
        (Kind::Lookahead, 1000),
        (Kind::Mixed, 100),
        (Kind::Mixed, 300),
        (Kind::Mixed, 1000),
    ] {
        for times in [1u32, 3, 10, 30] {
            let (a, b) = (
                Player::learned(sims, kind, &model),
                Player::rollout(sims * times),
            );
            let s = play_match(
                &game,
                &a,
                &b,
                pairs,
                opening,
                seed * 3000 + (sims * times) as u64,
                threads,
            );
            println!(
                "| {} | {} | {times} | {} | {:.3} | {:.3} | {:.2} |",
                a.name(),
                b.name(),
                s.show(),
                s.ms_per_move(0),
                s.ms_per_move(1),
                s.ms_per_move(1) / s.ms_per_move(0)
            );
        }
    }
}
/// Each generation against the first one, frozen, and against playouts.
pub fn ladder(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let sims = arg(args, "sims", 300);
    let dir: String = arg(args, "dir", String::new());
    let opening = opening_of(&game);
    let frozen = load_mind(&format!("{dir}/gen-1.model")).player(&game, sims);
    println!("| generation | terms | against generation 1, frozen | against playouts, {sims} simulations each | against playouts with 10 times the simulations |");
    println!("|---:|---:|---:|---:|---:|");
    for g in 1.. {
        let path = format!("{dir}/gen-{g}.model");
        if !std::path::Path::new(&path).exists() {
            break;
        }
        let mind = load_mind(&path);
        // What has learned nothing yet still plays with its empty evaluation.
        let me = if mind.model.terms.is_empty() {
            Player::learned(sims, Kind::Lookahead, &Arc::new(mind.model.compile(&game)))
        } else {
            mind.player(&game, sims)
        };
        let a = play_match(&game, &me, &frozen, pairs, opening, 40 + g, threads);
        let b = play_match(
            &game,
            &me,
            &Player::rollout(sims),
            pairs,
            opening,
            60 + g,
            threads,
        );
        let c = play_match(
            &game,
            &me,
            &Player::rollout(sims * 10),
            pairs,
            opening,
            80 + g,
            threads,
        );
        println!(
            "| {g} | {} | {} | {} | {} |",
            mind.model.terms.len(),
            a.show(),
            b.show(),
            c.show()
        );
    }
}
