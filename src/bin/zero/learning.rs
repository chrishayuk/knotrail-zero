//! ZERO-002 and 004: the learning loop, and what teaching with exact values gives.
use crate::args::*;
use crate::policy::lessons;
use crate::truth::*;
use knotrail_zero::arena::{play_match, Kind, Player};
use knotrail_zero::game::{State, TTT};
use knotrail_zero::learn::{self, Cfg};
use knotrail_zero::mind::Mind;
use knotrail_zero::model::Model;
use knotrail_zero::rng::Rng;
use knotrail_zero::selfplay::{self_play, Play, Sample};
use knotrail_zero::solve::solve_all;
use knotrail_zero::teach;
use std::io::Write;
use std::sync::Arc;

pub fn targets(samples: &[Sample], hold: bool) -> Vec<(State, f64)> {
    samples
        .iter()
        .filter(|s| (s.game % 10 == 0) == hold)
        .map(|s| (s.s, 0.5 * s.z + 0.5 * s.q))
        .collect()
}
/// Rounds of growth that the policy gets in one generation.
const POLICY_ROUNDS: usize = 4;

/// ZERO-002: self-play, revision, qualification, generation after generation.
/// With --policy it is ZERO-014: the policy is revised in the loop too, has a
/// gate of its own, and orders the moves of the next games.
pub fn learn_loop(args: &[String]) {
    let game = game_of(args);
    let small = game == TTT;
    let seed: u64 = arg(args, "seed", 1);
    let threads = arg(args, "threads", 8);
    let generations: u32 = arg(args, "generations", if small { 6 } else { 8 });
    let games = arg(args, "games", if small { 600 } else { 1200 });
    let sims = arg(args, "sims", if small { 50 } else { 200 });
    let pairs = arg(args, "pairs", 50);
    let out: String = arg(args, "out", format!("work/{}-{seed}", game.name));
    std::fs::create_dir_all(&out).unwrap();
    let mut log = std::fs::File::create(format!("{out}/log.txt")).unwrap();
    let mut say = |line: String| {
        println!("{line}");
        writeln!(log, "{line}").unwrap();
    };
    let mut cfg = Cfg::new(threads);
    cfg.span = arg(args, "span", (game.w.min(game.h) as i32).min(4));
    cfg.rounds = arg(args, "rounds", cfg.rounds);
    cfg.grow = arg(args, "grow", cfg.grow);
    cfg.gain = arg(args, "gain", cfg.gain);
    cfg.terms = arg(args, "terms", cfg.terms);
    cfg.better = arg(args, "better", cfg.better);
    cfg.beam = arg(args, "beam", cfg.beam);
    cfg.cells = arg(args, "cells", cfg.cells);
    let opening = opening_of(&game);
    let with_policy = args.iter().any(|a| a == "--policy");
    let mut policy_cfg = teach::Cfg::new(threads);
    policy_cfg.rounds = arg(args, "policy-rounds", POLICY_ROUNDS);
    // A candidate has already predicted held-out games better. It replaces
    // the holder unless it plays worse. A higher bar, such as the 55% of
    // AlphaGo Zero, stalls in a game that good players draw.
    let bar: f64 = arg(args, "gate", 0.5);
    let all = if small { Some(solve_all(&game)) } else { None };
    let play = Play {
        games,
        sims,
        kind: Kind::Rollout,
        warm: if small { 3 } else { 8 },
        wander: arg(args, "wander", if small { 0.1 } else { 0.03 }),
        threads,
        prove: args.iter().any(|a| a == "--prove"),
    };
    say(format!("game {} seed {seed} generations {generations} games {games} simulations {sims} span {} cells {} gate {bar}{}", game.name, cfg.span, cfg.cells, if play.prove { " with proved values" } else { "" }));
    let mut mind = Mind::default();
    let mut data: Vec<Vec<Sample>> = vec![];
    let start = std::time::Instant::now();
    data.push(self_play(&game, None, None, &play, seed * 1000, 0));
    say(format!(
        "generation 0: {} positions from playouts alone, {:.0} s",
        data[0].len(),
        start.elapsed().as_secs_f64()
    ));
    std::fs::write(format!("{out}/gen-0.model"), mind.to_text()).unwrap();
    for generation in 1..=generations {
        let window: Vec<Sample> = data.iter().rev().take(3).flatten().copied().collect();
        let (train, hold) = (targets(&window, false), targets(&window, true));
        let (candidate, report) = learn::revise(
            &game,
            &mind.model,
            &train,
            &hold,
            &cfg,
            generation,
            seed * 1000 + generation as u64,
        );
        let candidate = Mind {
            model: candidate,
            policy: mind.policy.clone(),
        };
        let gate = play_match(
            &game,
            &candidate.player(&game, sims),
            &mind.player(&game, sims),
            pairs,
            opening,
            seed * 77 + generation as u64,
            threads,
        );
        let accepted = gate.points() >= bar;
        say(format!(
            "generation {generation}: train {} hold {} | held-out error {:.4} -> fitted {:.4} -> grown {:.4} | +{} terms in {} rounds, -{} | {} terms | against the holder {} | {}",
            train.len(), hold.len(), report.hold_before, report.hold_fitted, report.hold_after, report.added.len(), report.rounds_kept, report.dropped,
            candidate.model.terms.len(), gate.show(), if accepted { "ACCEPTED" } else { "rejected" }
        ));
        for (shown, gain) in &report.added {
            say(format!("    new {gain:.4} {shown}"));
        }
        std::fs::write(
            format!("{out}/candidate-{generation}.model"),
            candidate.to_text(),
        )
        .unwrap();
        if accepted {
            mind = candidate;
        }
        if with_policy && !mind.model.terms.is_empty() {
            let (taught, progress) = teach::revise(
                &game,
                &mind.policy,
                &lessons(&game, &window, false),
                &lessons(&game, &window, true),
                &policy_cfg,
                generation,
                seed * 1000 + generation as u64,
            );
            let candidate = Mind {
                model: mind.model.clone(),
                policy: taught,
            };
            let gate = play_match(
                &game,
                &candidate.player(&game, sims),
                &mind.player(&game, sims),
                pairs,
                opening,
                seed * 78 + generation as u64,
                threads,
            );
            let accepted = gate.points() >= bar;
            say(format!(
                "    policy {generation}: held-out cross entropy {:.4} -> {:.4} | {} terms | against the holder {} | {}",
                progress[0].held_out,
                progress[progress.len() - 1].held_out,
                candidate.policy.terms.len(),
                gate.show(),
                if accepted { "ACCEPTED" } else { "rejected" }
            ));
            std::fs::write(
                format!("{out}/candidate-policy-{generation}.model"),
                candidate.to_text(),
            )
            .unwrap();
            if accepted {
                mind = candidate;
            }
        }
        std::fs::write(format!("{out}/gen-{generation}.model"), mind.to_text()).unwrap();
        if let Some(all) = &all {
            let (no_search, sign, with, plain) =
                against_truth(&game, all, &mind.model, sims, threads);
            say(format!("    against the solution: no search {no_search:.4}, value class {sign:.4}, with {sims} simulations {with:.4}, playouts with {sims} simulations {plain:.4}"));
        } else {
            let compiled = Arc::new(mind.model.compile(&game));
            let base = play_match(
                &game,
                &mind.player(&game, sims),
                &Player::rollout(sims),
                pairs / 2,
                opening,
                seed * 99 + generation as u64,
                threads,
            );
            let none = play_match(
                &game,
                &Player::Greedy(compiled.clone()),
                &Player::rollout(sims),
                pairs / 2,
                opening,
                seed * 98 + generation as u64,
                threads,
            );
            say(format!(
                "    against playouts with {sims} simulations: with search {}, without search {}",
                base.show(),
                none.show()
            ));
        }
        let known = !mind.model.terms.is_empty();
        let compiled = mind.model.compile(&game);
        let order = mind.policy.compile(&game);
        let next = Play {
            kind: if order.terms() > 0 {
                Kind::Ordered
            } else {
                Kind::Lookahead
            },
            ..play
        };
        let from = data
            .iter()
            .map(|d| d.last().map(|s| s.game + 1).unwrap_or(0))
            .max()
            .unwrap_or(0);
        data.push(self_play(
            &game,
            known.then_some(&compiled),
            (order.terms() > 0).then_some(&order),
            &next,
            seed * 1000 + generation as u64,
            from,
        ));
        say(format!(
            "    {} new positions, {:.0} s so far",
            data.last().unwrap().len(),
            start.elapsed().as_secs_f64()
        ));
    }
    std::fs::write(format!("{out}/final.model"), mind.to_text()).unwrap();
    // Experience for others to test on: the last generation's held-out games.
    let hold = targets(data.last().unwrap(), true);
    let text: String = hold
        .iter()
        .map(|(s, y)| format!("{} {} {y:?}\n", s.mine, s.theirs))
        .collect();
    std::fs::write(format!("{out}/held-out.txt"), text).unwrap();
    say(format!(
        "done: {} terms, {:.0} s",
        mind.model.terms.len(),
        start.elapsed().as_secs_f64()
    ));
}
pub fn held_out(path: &str) -> Vec<(State, f64)> {
    std::fs::read_to_string(path)
        .expect("held-out positions")
        .lines()
        .filter_map(|l| {
            let mut w = l.split_whitespace();
            Some((
                State {
                    mine: w.next()?.parse().ok()?,
                    theirs: w.next()?.parse().ok()?,
                },
                w.next()?.parse().ok()?,
            ))
        })
        .collect()
}
/// A diagnostic, not part of the loop: give the learner the exact value of
/// every position of a solved game and see how far the form of the model
/// goes. It tells a limit of the form from a limit of self-play.
pub fn ceiling(args: &[String]) {
    let game = TTT;
    let threads = arg(args, "threads", 8);
    let rounds: u32 = arg(args, "revisions", 16);
    let all = solve_all(&game);
    let mut open: Vec<State> = all
        .keys()
        .copied()
        .filter(|s| game.outcome(s).is_none())
        .collect();
    open.sort();
    let mut rng = Rng::new(arg(args, "seed", 1));
    for i in (1..open.len()).rev() {
        open.swap(i, rng.below(i + 1));
    }
    let mut data: Vec<(State, f64)> = open.iter().map(|s| (*s, 0.9 * all[s] as f64)).collect();
    if args.iter().any(|a| a == "--visited") {
        // Exact values, but only for the positions that self-play visits,
        // and as often as it visits them.
        let play = Play {
            games: 4800,
            sims: 50,
            kind: Kind::Rollout,
            warm: 3,
            wander: 0.1,
            threads,
            prove: false,
        };
        let seen = self_play(&game, None, None, &play, 4242, 0);
        let distinct: std::collections::HashSet<State> = seen.iter().map(|s| s.s).collect();
        println!(
            "self-play visits {} of the {} positions, {} times in all",
            distinct.len(),
            open.len(),
            seen.len()
        );
        data = seen.iter().map(|s| (s.s, 0.9 * all[&s.s] as f64)).collect();
        for i in (1..data.len()).rev() {
            data.swap(i, rng.below(i + 1));
        }
    }
    let cut = data.len() / 10;
    let (hold, train) = data.split_at(cut);
    let mut cfg = Cfg::new(threads);
    cfg.span = 3;
    cfg.terms = arg(args, "terms", 400);
    cfg.gain = arg(args, "gain", 0.0005);
    cfg.better = 0.0;
    println!(
        "exact values of {} positions to learn from, {} held out",
        train.len(),
        hold.len()
    );
    println!("| revision | terms | error on the positions learned from | error on held-out positions | no search, moves that keep the value | value in the right class | with 50 simulations |");
    println!("|---:|---:|---:|---:|---:|---:|---:|");
    let mut model = Model::default();
    for g in 1..=rounds {
        let (next, _) = learn::revise(&game, &model, train, hold, &cfg, g, g as u64);
        model = next;
        let (no_search, class, with, _) = against_truth(&game, &all, &model, 50, threads);
        println!(
            "| {g} | {} | {:.4} | {:.4} | {no_search:.4} | {class:.4} | {with:.4} |",
            model.terms.len(),
            learn::loss(&game, &model, train, threads),
            learn::loss(&game, &model, hold, threads)
        );
    }
}
