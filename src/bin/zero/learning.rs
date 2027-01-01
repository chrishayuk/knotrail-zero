//! ZERO-002 and 004: the learning loop, and what teaching with exact values gives.
use crate::args::*;
use crate::truth::*;
use knotrail_zero::arena::{play_match, Kind, Player};
use knotrail_zero::cycle::{targets, Cycle};
use knotrail_zero::game::{Game, State, C4, TTT};
use knotrail_zero::knot::{hex, Evaluator, BRANCH};
use knotrail_zero::learn::{self, Cfg};
use knotrail_zero::mcts::Noise;
use knotrail_zero::mind::Mind;
use knotrail_zero::model::Model;
use knotrail_zero::rng::Rng;
use knotrail_zero::selfplay::{self_play, Past, Play, Side};
use knotrail_zero::setup::Setup;
use knotrail_zero::solve::solve_all;
use knotrail_zero::starts;
use std::collections::HashMap;
use std::sync::Arc;

/// Pairs that the adaptive gate plays at most: about two points in a hundred
/// can then be told apart.
const ADAPTIVE_PAIRS: usize = 2000;

/// Half of the games begin elsewhere.
const STARTS_SHARE: f64 = 0.5;
/// AlphaZero's share, and its rule of about 10 over the number of moves.
const NOISE_SHARE: f64 = 0.25;
const NOISE_ALPHA: f64 = 1.4;

/// The setup that the options ask for.
pub fn setup_of(args: &[String]) -> Setup {
    let game = game_of(args);
    let has = |name: &str| args.iter().any(|a| a == name);
    assert!(!has("--reserve") || game == C4, "--reserve is for connect-four");
    let mut s = Setup::usual(game, arg(args, "seed", 1), arg(args, "threads", 8));
    if has("--policy") {
        s = s.with_policy();
    }
    s.games = arg(args, "games", s.games);
    s.sims = arg(args, "sims", s.sims);
    s.pairs = arg(args, "pairs", s.pairs);
    s.gate = arg(args, "gate", s.gate);
    s.wander = arg(args, "wander", s.wander);
    s.prove = has("--prove");
    if has("--adaptive") {
        s.variant.adaptive = Some(arg(args, "most-pairs", ADAPTIVE_PAIRS));
    }
    s.variant.window = arg(args, "window", s.variant.window);
    s.variant.past = arg(args, "past", s.variant.past);
    s.variant.ungated = has("--ungated");
    if has("--starts") {
        let name: String = arg(args, "starts", String::new());
        let kind = starts::Kind::by_name(&name).expect("random, past, disputed or mixed");
        s.variant.starts = Some((kind, arg(args, "starts-share", STARTS_SHARE)));
    }
    if has("--noise") {
        s.variant.noise = Some(Noise {
            share: arg(args, "noise", NOISE_SHARE),
            alpha: arg(args, "noise-alpha", NOISE_ALPHA),
        });
    }
    if has("--reseed") {
        s.variant.reseed = Some((arg(args, "reseed-from", 0), arg(args, "reseed", 0)));
    }
    if has("--reserve") {
        // With earlier players as opponents, their positions are not seen.
        assert!(s.variant.past == 0.0, "--reserve does not go with --past");
        s.variant.reserve = Some(reserve_of(&game, &arg(args, "reserve", String::new())));
    }
    let v = &mut s.value;
    v.span = arg(args, "span", v.span);
    v.rounds = arg(args, "rounds", v.rounds);
    v.grow = arg(args, "grow", v.grow);
    v.gain = arg(args, "gain", v.gain);
    v.terms = arg(args, "terms", v.terms);
    v.better = arg(args, "better", v.better);
    v.beam = arg(args, "beam", v.beam);
    v.cells = arg(args, "cells", v.cells);
    if let Some(p) = &mut s.policy {
        p.rounds = arg(args, "policy-rounds", p.rounds);
        p.reach = arg(args, "policy-reach", p.reach);
        p.cells = arg(args, "policy-cells", p.cells);
        p.grow = arg(args, "policy-grow", p.grow);
        p.passes = arg(args, "policy-passes", p.passes);
        p.better = arg(args, "policy-better", p.better);
        p.scored = arg(args, "policy-scored", p.scored);
    }
    s
}
/// The positions of a file with the moves of one in each line, and their
/// mirror images.
fn reserve_of(game: &Game, path: &str) -> &'static [State] {
    let text = std::fs::read_to_string(path).expect("a file of reserved positions");
    let mut out = vec![];
    for line in text.lines() {
        for flip in [false, true] {
            out.push(line.bytes().fold(game.start(), |s, c| {
                let m = c - b'0';
                let m = if flip { game.w as u8 - 1 - m } else { m };
                assert!(game.moves(&s).as_slice().contains(&m), "a move in {line}");
                game.play(&s, m)
            }));
        }
    }
    assert!(!out.is_empty(), "no reserved positions");
    Box::leak(out.into_boxed_slice())
}
/// The file of a loop: --file, or learning.knotrail in --out.
pub fn cycle_of(args: &[String]) -> Cycle {
    let setup = setup_of(args);
    let out = arg(
        args,
        "out",
        format!("work/{}-{}", setup.game.name, setup.seed),
    );
    let file: String = arg(args, "file", format!("{out}/learning.knotrail"));
    let path = std::path::Path::new(&file);
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder).unwrap();
    }
    let line = line_of(args);
    let cycle = if line == BRANCH {
        Cycle::open(path, setup)
    } else {
        Evaluator::open_line(path, &line).and_then(|book| Cycle::with(book, setup))
    };
    cycle.unwrap_or_else(|why| panic!("{why}"))
}
/// How strong a mind is, for people to follow the loop. Nothing in the loop
/// depends on it.
fn report(s: &Setup, mind: &Mind, generation: u32, all: Option<&HashMap<State, i8>>) {
    let (game, sims) = (&s.game, s.sims);
    if let Some(all) = all {
        let (no_search, sign, with, plain) = against_truth(game, all, &mind.model, sims, s.threads);
        println!("    against the solution: no search {no_search:.4}, value class {sign:.4}, with {sims} simulations {with:.4}, playouts with {sims} simulations {plain:.4}");
        return;
    }
    let against = |me: &Player, seeds: u64| {
        let playouts = Player::rollout(sims);
        let seed = s.seed * seeds + generation as u64;
        play_match(game, me, &playouts, s.pairs / 2, s.opening, seed, s.threads).show()
    };
    println!(
        "    against playouts with {sims} simulations: with search {}, without search {}",
        against(&mind.player(game, sims), 99),
        against(&Player::Greedy(Arc::new(mind.model.compile(game))), 98)
    );
}
/// Everything that lies in the folder under the repository's name: the
/// database, its log and packs.
fn bytes(cycle: &Cycle) -> u64 {
    let file = &cycle.book.file;
    let name = file.file_name().unwrap().to_string_lossy();
    let folder = std::fs::read_dir(file.parent().unwrap()).unwrap();
    folder
        .flatten()
        .filter(|f| f.file_name().to_string_lossy().starts_with(&*name))
        .map(|f| f.metadata().map_or(0, |m| m.len()))
        .sum()
}
/// ZERO-002 and 014: self-play, revision, qualification, generation after
/// generation. The state is a Knotrail repository. If it is there already, the
/// loop goes on from its last finished step.
pub fn learn_loop(args: &[String]) {
    let start = std::time::Instant::now();
    let mut cycle = cycle_of(args);
    let opened = start.elapsed();
    let small = cycle.setup.game == TTT;
    let generations: u32 = arg(args, "generations", if small { 6 } else { 8 });
    let all = small.then(|| solve_all(&cycle.setup.game));
    let start = std::time::Instant::now();
    println!(
        "{}: opened in {:.1} ms with {} bytes, {} generations finished, {} asked for",
        cycle.book.file.display(),
        1e3 * opened.as_secs_f64(),
        bytes(&cycle),
        cycle.at.generation,
        generations
    );
    let finished = |c: &Cycle| c.at.part == c.setup.policy.is_some() as u32;
    while cycle.at.generation < generations || !finished(&cycle) {
        let step = cycle.step().unwrap_or_else(|why| panic!("{why}"));
        for line in &step.told {
            println!("{line}");
        }
        println!(
            "    stored in {:.1} ms, the repository has {} bytes",
            1e3 * step.storing.as_secs_f64(),
            bytes(&cycle)
        );
        if step.ends {
            report(&cycle.setup, &cycle.mind, step.generation, all.as_ref());
            println!("    {:.0} s so far", start.elapsed().as_secs_f64());
        }
    }
    println!(
        "done: {} terms, policy {} terms, commit {}",
        cycle.mind.model.terms.len(),
        cycle.mind.policy.terms.len(),
        hex(&cycle.book.tip)
    );
}
/// Text files made from a repository, for the commands that measure players:
/// each generation, the last one, and held-out positions of the last games.
/// Takes the options of `learn`, since the games are played again.
pub fn export(args: &[String]) {
    let mut cycle = cycle_of(args);
    let to: String = arg(args, "to", String::new());
    std::fs::create_dir_all(&to).unwrap();
    let put = |name: &str, text: String| std::fs::write(format!("{to}/{name}"), text).unwrap();
    let all = cycle.generations().expect("generations");
    for (g, mind) in &all {
        put(&format!("gen-{g}.model"), mind.to_text());
    }
    let (last, mind) = all.last_key_value().expect("a finished generation");
    put("final.model", mind.to_text());
    let hold = targets(cycle.experience(*last).expect("games"), true);
    let line = |(s, y): &(State, f64)| format!("{} {} {y:?}\n", s.mine, s.theirs);
    put("held-out.txt", hold.iter().map(line).collect());
    println!("{} generations in {to}", all.len());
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
            warm: 3,
            wander: 0.1,
            threads,
            prove: false,
            noise: None,
        };
        let me = Side {
            kind: Kind::Rollout,
            model: None,
            policy: None,
        };
        let seen = self_play(&game, me, Past::NONE, &[], &play, 4242, 0);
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
