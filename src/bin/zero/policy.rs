//! ZERO-009: a move policy learned from the search, and what it is worth.
use crate::args::*;
use knotrail_zero::arena::{play_match, Kind, Player, Score};
use knotrail_zero::game::Game;
use knotrail_zero::mcts::Config;
use knotrail_zero::policy::Policy;
use knotrail_zero::selfplay::{self_play, Play, Sample};
use knotrail_zero::teach::{judge, revise, Cfg, Lesson};
use std::sync::Arc;

/// One game in so many is held out.
const HELD_OUT: u32 = 10;
/// Separates the games for lessons from those of the learning loop.
const LESSON_SEED: u64 = 900_000;

/// The searched positions as lessons, of held-out games or of the others.
pub fn lessons(game: &Game, samples: &[Sample], hold: bool) -> Vec<Lesson> {
    let mut out: Vec<Lesson> = samples
        .iter()
        .filter(|s| s.game.is_multiple_of(HELD_OUT) == hold)
        .filter_map(|s| {
            let total: u32 = s.visits.iter().sum();
            let visits = &s.visits[..game.moves(&s.s).n as usize];
            (total > 0).then(|| Lesson {
                s: s.s,
                share: visits.iter().map(|&n| n as f64 / total as f64).collect(),
            })
        })
        .collect();
    // Lessons are drawn from all over, not game after game.
    let mut rng = knotrail_zero::rng::Rng::new(LESSON_SEED);
    for i in (1..out.len()).rev() {
        out.swap(i, rng.below(i + 1));
    }
    out
}

/// Teach a policy with the searches of a finished evaluation.
pub fn learn_policy(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let seed: u64 = arg(args, "seed", 1);
    let model = load(&arg(args, "model", String::new())).compile(&game);
    let play = Play {
        games: arg(args, "games", 3000),
        sims: arg(args, "sims", 600),
        kind: Kind::Lookahead,
        warm: 10,
        wander: 0.05,
        threads,
        prove: false,
    };
    let samples = self_play(&game, Some(&model), None, &play, LESSON_SEED + seed, 0);
    let (train, hold) = (
        lessons(&game, &samples, false),
        lessons(&game, &samples, true),
    );
    let mut cfg = Cfg::new(threads);
    cfg.rounds = arg(args, "rounds", cfg.rounds);
    cfg.grow = arg(args, "grow", cfg.grow);
    cfg.cells = arg(args, "cells", cfg.cells);
    cfg.passes = arg(args, "passes", cfg.passes);
    let start = std::time::Instant::now();
    let (policy, progress) = revise(&game, &Policy::default(), &train, &hold, &cfg, 1, seed);
    println!("lessons {} held out {}", train.len(), hold.len());
    println!("| terms | cross entropy above the least, held-out games |");
    println!("|---:|---:|");
    for p in &progress {
        println!("| {} | {:.4} |", p.terms, p.held_out);
    }
    let (loss, first) = judge(&game, &policy, &hold, threads);
    println!(
        "{} terms, {loss:.4} above the least, first move of the search in {first:.4}, {:.0} s",
        policy.terms.len(),
        start.elapsed().as_secs_f64()
    );
    let mut terms: Vec<_> = policy.terms.iter().collect();
    terms.sort_by(|a, b| b.weight.abs().total_cmp(&a.weight.abs()));
    for t in terms.iter().take(arg(args, "show", 12)) {
        println!("    {:+.3} `{}`", t.weight, t.template.show());
    }
    std::fs::write(
        arg(args, "out", "work/policy.txt".to_string()),
        policy.to_text(),
    )
    .unwrap();
}

/// Matches used to find the exploration of each player, and to find how many
/// simulations of the opponent take as long.
const TRIAL_PAIRS: usize = 60;
const TRIAL_SEED: u64 = 7_000_000;
const EXPLORATIONS: [f64; 6] = [0.5, 0.7, 1.0, 1.4, 2.0, 2.8];

/// First guess of the playouts that take as long as one learned simulation.
const PLAYOUTS_EACH: u32 = 5;
const BUDGETS: [u32; 3] = [100, 300, 1000];

/// How the matches of a command are played.
struct Table {
    game: Game,
    threads: usize,
    pairs: usize,
    opening: usize,
}
impl Table {
    fn new(args: &[String], pairs: usize) -> Table {
        let game = game_of(args);
        Table {
            threads: arg(args, "threads", 8),
            pairs: arg(args, "pairs", pairs),
            opening: opening_of(&game),
            game,
        }
    }
    fn trial(&self, a: &Player, b: &Player, seed: u64) -> Score {
        play_match(
            &self.game,
            a,
            b,
            TRIAL_PAIRS,
            self.opening,
            seed,
            self.threads,
        )
    }
    /// Playouts with this exploration that take as long as `me`.
    fn as_long(&self, me: &Player, sims: u32, c: f64, seed: u64) -> Player {
        let first = sims * PLAYOUTS_EACH;
        let trial = self.trial(me, &Player::rollout(1).with(c, first), seed);
        let same = first as f64 * trial.ms_per_move(0) / trial.ms_per_move(1);
        Player::rollout(1).with(c, same.round() as u32)
    }
    /// Play, and print a row. `c` holds the explorations to show.
    fn row(&self, a: &Player, b: &Player, c: [Option<f64>; 2], seed: u64) {
        let s = play_match(
            &self.game,
            a,
            b,
            self.pairs,
            self.opening,
            seed,
            self.threads,
        );
        let cell = |c: Option<f64>| c.map(|c| format!(" {c} |")).unwrap_or_default();
        println!(
            "| {} |{} {} |{} {} | {:.3} | {:.3} |",
            a.name(),
            cell(c[0]),
            b.name(),
            cell(c[1]),
            s.show(),
            s.ms_per_move(0),
            s.ms_per_move(1)
        );
    }
}

/// Players with and without the policy against the same opponents, with the
/// processor time each needs for a move.
pub fn policy_arena(args: &[String]) {
    let table = Table::new(args, 100);
    let seed: u64 = arg(args, "seed", 1);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&table.game));
    let policy = Arc::new(load_policy(&arg(args, "policy", String::new())).compile(&table.game));
    println!("policy: {} terms", policy.terms());
    println!("| player | opponent | points | ms per move | opponent's ms per move |");
    println!("|---|---|---:|---:|---:|");
    let row = |a: &Player, b: &Player, salt: u64| table.row(a, b, [None; 2], seed * 5000 + salt);
    for sims in BUDGETS {
        let plain = Player::learned(sims, Kind::Lookahead, &model);
        let playouts = Player::rollout(sims * PLAYOUTS_EACH);
        for kind in [Kind::Ordered, Kind::Policy] {
            let guided = Player::guided(sims, kind, &model, &policy);
            row(&guided, &plain, sims as u64);
            row(&guided, &playouts, sims as u64 + 1);
        }
        row(&plain, &playouts, sims as u64 + 1);
    }
}

/// ZERO-011: the same processor time for both. Each side first gets the
/// exploration that does best against a fixed opponent, on other openings
/// than the match.
pub fn equal_time(args: &[String]) {
    let table = Table::new(args, 300);
    let seed: u64 = arg(args, "seed", 1);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&table.game));
    let policy: String = arg(args, "policy", String::new());
    let mut learners = vec![Player::learned(1, Kind::Lookahead, &model)];
    if !policy.is_empty() {
        let policy = Arc::new(load_policy(&policy).compile(&table.game));
        learners.push(Player::guided(1, Kind::Ordered, &model, &policy));
        learners.push(Player::guided(1, Kind::Policy, &model, &policy));
    }
    let usual = Config::new(1).c;
    let tuned = |p: &Player, sims: u32| {
        let judge = Player::learned(sims, Kind::Lookahead, &model);
        let best = EXPLORATIONS.map(|c| {
            let s = table.trial(&p.clone().with(c, sims), &judge, TRIAL_SEED);
            (s.points(), c)
        });
        best.into_iter()
            .fold((0.0, usual), |a, b| if b.0 > a.0 { b } else { a })
            .1
    };
    println!("| player | exploration | opponent | exploration | points | ms per move | opponent's ms per move |");
    println!("|---|---:|---|---:|---:|---:|---:|");
    for sims in BUDGETS.into_iter().chain([3000]) {
        let plain = tuned(&Player::rollout(1), sims * PLAYOUTS_EACH);
        for learner in &learners {
            let c = tuned(learner, sims);
            let me = learner.clone().with(c, sims);
            let other = table.as_long(&me, sims, plain, TRIAL_SEED + 1);
            table.row(
                &me,
                &other,
                [Some(c), Some(plain)],
                seed * 6000 + sims as u64,
            );
        }
    }
}

/// Whether the result of `equal_time` hangs on the exploration that the
/// opponent got: the learned player as it is, with nothing tuned, against
/// playouts for the same processor time, with every exploration or only
/// with `--exploration`.
pub fn every_exploration(args: &[String]) {
    let table = Table::new(args, 200);
    let seed: u64 = arg(args, "seed", 1);
    let sims: u32 = arg(args, "sims", 1000);
    let only: f64 = arg(args, "exploration", 0.0);
    let me = mind_of(args).player(&table.game, sims);
    println!("| player | opponent | opponent's exploration | points | ms per move | opponent's ms per move |");
    println!("|---|---|---:|---:|---:|---:|");
    for (i, c) in EXPLORATIONS.into_iter().enumerate() {
        if only == 0.0 || only == c {
            let other = table.as_long(&me, sims, c, TRIAL_SEED + 2);
            table.row(&me, &other, [None, Some(c)], seed * 8000 + i as u64);
        }
    }
}

/// Two minds against each other with equal simulations. The table shows what
/// each needs for a move.
pub fn versus(args: &[String]) {
    let table = Table::new(args, 400);
    let seed: u64 = arg(args, "seed", 1);
    let other = load_mind(&arg(args, "other", String::new()));
    let me = mind_of(args);
    println!("| player | opponent | points | ms per move | opponent's ms per move |");
    println!("|---|---|---:|---:|---:|");
    for sims in BUDGETS {
        table.row(
            &me.player(&table.game, sims),
            &other.player(&table.game, sims),
            [None; 2],
            seed * 9000 + sims as u64,
        );
    }
}
