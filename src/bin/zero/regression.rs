//! ZERO-014: why more training made the player worse. Every command reads the
//! repository of a finished loop and leaves it as it is.
use crate::args::*;
use crate::generations::players_of;
use crate::learning::cycle_of;
use knotrail_zero::arena::{play_match, Player, Score};
use knotrail_zero::cycle::{lessons, targets};
use knotrail_zero::exam::{answers, choices, kept, questions, Question, SOLVER_NODES};
use knotrail_zero::game::State;
use knotrail_zero::gate::Verdict;
use knotrail_zero::knot::Evaluator;
use knotrail_zero::learn::loss;
use knotrail_zero::mind::Mind;
use knotrail_zero::policy::Policy;
use knotrail_zero::teach::judge;
use std::collections::HashSet;
use std::sync::Arc;

/// Openings of these matches. The gate drew others.
pub const REJUDGE_SEED: u64 = 14_000_000;
pub const FIXED_SEED: u64 = 15_000_000;
pub const PARTS: [&str; 2] = ["evaluation", "policy"];

/// The repository of --file, at the line of history --line.
pub fn book_of(args: &[String]) -> Evaluator {
    let file: String = arg(args, "file", String::new());
    Evaluator::open_line(std::path::Path::new(&file), &line_of(args))
        .unwrap_or_else(|why| panic!("{file}: {why}"))
}
/// What the loop went on with, each time that changed, with the generation
/// and the part that changed it.
pub fn holders(book: &Evaluator) -> Vec<(u32, u32, Mind)> {
    let trials = book.trials().expect("trials");
    (trials.into_iter().filter(|t| t.verdict.is_accepted()))
        .map(|t| (t.generation, t.part, t.candidate))
        .collect()
}

/// Every candidate against the holder it met, over many more games than the
/// gate had.
pub fn rejudge(args: &[String]) {
    let book = book_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 1000);
    let sims = arg(args, "sims", 300);
    let mut all: Vec<(Verdict, Score)> = vec![];
    println!("| generation | part | terms | gate | points against the holder |");
    println!("|---:|---|---:|---|---:|");
    for t in book.trials().expect("trials") {
        let score = play_match(
            &book.game,
            &t.candidate.player(&book.game, sims),
            &t.holder.player(&book.game, sims),
            pairs,
            opening_of(&book.game),
            REJUDGE_SEED + 2 * t.generation as u64 + t.part as u64,
            threads,
        );
        let terms = [
            &t.candidate.model.terms.len(),
            &t.candidate.policy.terms.len(),
        ];
        println!(
            "| {} | {} | {} | {} | {} |",
            t.generation,
            PARTS[t.part as usize],
            terms[t.part as usize],
            t.verdict.word(),
            score.show()
        );
        all.push((t.verdict, score));
    }
    println!();
    println!("| gate | candidates | mean points | surely better | surely worse | open |");
    println!("|---|---:|---:|---:|---:|---:|");
    for verdict in [Verdict::Accepted, Verdict::Rejected, Verdict::Open] {
        let those: Vec<&Score> = all
            .iter()
            .filter(|a| a.0 == verdict)
            .map(|a| &a.1)
            .collect();
        let better = those
            .iter()
            .filter(|s| s.points() - s.margin() > 0.5)
            .count();
        let worse = those
            .iter()
            .filter(|s| s.points() + s.margin() < 0.5)
            .count();
        println!(
            "| {} | {} | {:.4} | {better} | {worse} | {} |",
            verdict.word(),
            those.len(),
            those.iter().map(|s| s.points()).sum::<f64>() / those.len().max(1) as f64,
            those.len() - better - worse
        );
    }
}

/// Every holder against the same opponents over the same openings: playouts,
/// and the minds of --others, which the loop never met.
pub fn against_fixed(args: &[String]) {
    let book = book_of(args);
    let game = &book.game;
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 500);
    let sims: u32 = arg(args, "sims", 300);
    let playouts: u32 = arg(args, "playouts", 10 * sims);
    let others: String = arg(args, "others", String::new());
    let mut opponents = vec![(format!("playouts {playouts}"), Player::rollout(playouts))];
    for path in others.split(',').filter(|p| !p.is_empty()) {
        opponents.push((path.to_string(), load_mind(path).player(game, sims)));
    }
    let names: Vec<&str> = opponents.iter().map(|o| o.0.as_str()).collect();
    println!("| generation | part | {} | mean |", names.join(" | "));
    println!("|---:|---|{}---:|", "---:|".repeat(names.len()));
    for (generation, part, mind) in holders(&book) {
        let me = mind.player(game, sims);
        let scores: Vec<Score> = (opponents.iter().enumerate())
            .map(|(i, (_, other))| {
                let seed = FIXED_SEED + i as u64;
                play_match(game, &me, other, pairs, opening_of(game), seed, threads)
            })
            .collect();
        let cells: Vec<String> = scores.iter().map(|s| s.show()).collect();
        let mean = scores.iter().map(|s| s.points()).sum::<f64>() / scores.len() as f64;
        println!(
            "| {generation} | {} | {} | {mean:.4} |",
            PARTS[part as usize],
            cells.join(" | ")
        );
    }
}

/// Pairs that find out how long a player takes for a move.
const TIMING_PAIRS: usize = 60;

/// Holders against each other, so that a circle would show: the later one
/// beats the one before, and loses to an old one. All that differ, or those of
/// --generations. With --equal-time each gets the simulations that take as
/// long as those of the first.
pub fn round_robin(args: &[String]) {
    let book = book_of(args);
    let game = &book.game;
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 500);
    let sims: u32 = arg(args, "sims", 300);
    let wanted: String = arg(args, "generations", String::new());
    let mut ends: Vec<(u32, Mind)> = vec![];
    for (g, _, mind) in holders(&book) {
        // The last one of a generation is what the next one began with.
        ends.retain(|e| e.0 != g);
        ends.push((g, mind));
    }
    if !wanted.is_empty() {
        let wanted: Vec<u32> = wanted.split(',').filter_map(|g| g.parse().ok()).collect();
        ends.retain(|e| wanted.contains(&e.0));
    }
    let first = ends[0].1.player(game, sims);
    let mut picked: Vec<(u32, Player)> = vec![];
    println!("| generation | terms of the evaluation, policy | simulations | ms per move |");
    println!("|---:|---:|---:|---:|");
    for (g, mind) in &ends {
        let me = mind.player(game, sims);
        let opening = opening_of(game);
        let timing = play_match(
            game,
            &me,
            &first,
            TIMING_PAIRS,
            opening,
            FIXED_SEED,
            threads,
        );
        let mut budget = sims;
        if args.iter().any(|a| a == "--equal-time") {
            budget = (sims as f64 * timing.ms_per_move(1) / timing.ms_per_move(0)).round() as u32;
        }
        println!(
            "| {g} | {}, {} | {budget} | {:.3} |",
            mind.model.terms.len(),
            mind.policy.terms.len(),
            timing.ms_per_move(0)
        );
        picked.push((*g, mind.player(game, budget)));
    }
    println!();
    let heads: Vec<String> = picked.iter().map(|p| format!("against {}", p.0)).collect();
    println!("| generation | {} |", heads.join(" | "));
    println!("|---:|{}", "---:|".repeat(heads.len()));
    for (i, (g, me)) in picked.iter().enumerate() {
        let cells: Vec<String> = (picked[..i].iter())
            .map(|(_, other)| {
                let s = play_match(
                    game,
                    me,
                    other,
                    pairs,
                    opening_of(game),
                    FIXED_SEED,
                    threads,
                );
                format!("{:.3} ±{:.3}", s.points(), s.margin())
            })
            .chain(picked[i..].iter().map(|_| String::new()))
            .collect();
        println!("| {g} | {} |", cells.join(" | "));
    }
}

fn share(right: &[bool]) -> f64 {
    right.iter().filter(|r| **r).count() as f64 / right.len().max(1) as f64
}
/// Questions right in `now` and wrong in `then`, and the other way round.
pub fn changes(then: &[bool], now: &[bool]) -> (usize, usize) {
    assert_eq!(then.len(), now.len());
    let count = |a: bool, b: bool| {
        let pairs = then.iter().zip(now);
        pairs.filter(|p| *p.0 == a && *p.1 == b).count()
    };
    (count(false, true), count(true, false))
}

/// Every move of every player in the exam, for Zero Arena. The first line names
/// the players by generation and the letter of the part that was replaced. The
/// others have the moves to a position, its value for the player to move, the
/// moves that keep it, and the move that each player chose.
fn answer_sheet(all: &[Question], chosen: &[(u32, u32, Vec<u8>)]) -> String {
    let heads: Vec<String> = (chosen.iter())
        .map(|c| format!("{}{}", c.0, &PARTS[c.1 as usize][..1]))
        .collect();
    let mut out = heads.join(" ") + "\n";
    let digits = |moves: &mut dyn Iterator<Item = u8>| -> String {
        moves.map(|m| (b'0' + m) as char).collect()
    };
    for (i, q) in all.iter().enumerate() {
        out += &format!(
            "{} {} {} {}\n",
            digits(&mut q.moves.iter().copied()),
            q.value,
            digits(&mut q.keeps.iter().filter(|k| k.1).map(|k| k.0)),
            digits(&mut chosen.iter().map(|c| c.2[i])),
        );
    }
    out
}

/// Every holder on the same solved positions. No opponent is involved, and
/// what was right before and is wrong now has been forgotten.
pub fn exam(args: &[String]) {
    let (game, mut players) = players_of(args);
    if args.iter().any(|a| a == "--no-policy") {
        // What the evaluation alone knows, with search but nothing to steer it.
        players.retain(|p| p.1 == 0);
        for p in &mut players {
            p.2.policy = Policy::default();
        }
    }
    let game = &game;
    let threads = arg(args, "threads", 8);
    let sims = arg(args, "sims", 300);
    let want = arg(args, "positions", 2000);
    let reference: u32 = arg(args, "reference", 10);
    let (mut all, tried) = questions(game, want, arg(args, "limit", SOLVER_NODES), threads);
    all.retain(|q| q.is_open());
    println!(
        "{} positions, of {tried} tried, in which some move gives value away; a random move keeps it in {:.4}",
        all.len(),
        all.iter().map(|q| q.chance()).sum::<f64>() / all.len().max(1) as f64
    );
    let truth: Vec<(State, f64)> = all.iter().map(|q| (q.s, q.value as f64)).collect();
    let mut chosen = vec![];
    let rows: Vec<_> = (players.into_iter())
        .map(|(generation, part, mind)| {
            let moves = choices(game, &mind.player(game, sims), &all, threads);
            let searched = kept(&all, &moves);
            chosen.push((generation, part, moves));
            let model = Arc::new(mind.model.compile(game));
            let alone = answers(game, &Player::Greedy(model), &all, threads);
            let error = loss(game, &mind.model, &truth, threads);
            (generation, part, searched, alone, error)
        })
        .collect();
    let answers_file: String = arg(args, "answers", String::new());
    if !answers_file.is_empty() {
        std::fs::write(&answers_file, answer_sheet(&all, &chosen)).expect("the answers");
    }
    let first = rows.iter().rfind(|r| r.0 <= reference).expect("a holder");
    println!("| generation | part | {sims} simulations | no search | squared error of the value | gained, lost since the holder before | gained, lost since generation {reference} |");
    println!("|---:|---|---:|---:|---:|---:|---:|");
    let mut before = &rows[0];
    for row in &rows {
        let (step, whole) = (changes(&before.2, &row.2), changes(&first.2, &row.2));
        println!(
            "| {} | {} | {:.4} | {:.4} | {:.4} | {}, {} | {}, {} |",
            row.0,
            PARTS[row.1 as usize],
            share(&row.2),
            share(&row.3),
            row.4,
            step.0,
            step.1,
            whole.0,
            whole.1
        );
        before = row;
    }
}

/// What the loop learned from, and how well each mind predicts the games of
/// every other time. Takes the options of `learn`: the games are played again.
pub fn experience(args: &[String]) {
    let mut cycle = cycle_of(args);
    let (game, threads) = (cycle.setup.game, cycle.setup.threads);
    let every: u32 = arg(args, "every", 5);
    let minds = cycle.generations().expect("generations");
    let last = *minds.keys().max().expect("a generation");
    println!("| generation | positions | different | also in the three generations before | held-out positions that were also trained on | plies | first player's points |");
    println!("|---:|---:|---:|---:|---:|---:|---:|");
    let mut seen: Vec<HashSet<State>> = vec![];
    let mut held = vec![];
    for g in 0..=last {
        let samples = cycle.experience(g).expect("games");
        let all: HashSet<State> = samples.iter().map(|s| s.s).collect();
        let recent = &seen[seen.len().saturating_sub(3)..];
        let old = (all.iter())
            .filter(|s| recent.iter().any(|r| r.contains(s)))
            .count();
        let (train, hold) = (targets(samples, false), targets(samples, true));
        let trained: HashSet<State> = train.iter().map(|t| t.0).collect();
        let both = hold.iter().filter(|t| trained.contains(&t.0)).count();
        let starts: Vec<f64> = (samples.iter().filter(|s| s.s == game.start()))
            .map(|s| 0.5 + 0.5 * s.z)
            .collect();
        println!(
            "| {g} | {} | {:.4} | {:.4} | {:.4} | {:.1} | {:.3} |",
            samples.len(),
            all.len() as f64 / samples.len() as f64,
            old as f64 / all.len() as f64,
            both as f64 / hold.len() as f64,
            samples.len() as f64 / starts.len() as f64,
            starts.iter().sum::<f64>() / starts.len() as f64
        );
        if g % every == 0 {
            held.push((g, hold, lessons(&game, samples, true)));
        }
        seen.push(all);
    }
    let heads: Vec<String> = held.iter().map(|h| format!("games of {}", h.0)).collect();
    for (part, name) in PARTS.iter().enumerate() {
        println!();
        println!("Error of the {name} on held-out games:");
        println!("| generation | {} |", heads.join(" | "));
        println!("|---:|{}", "---:|".repeat(heads.len()));
        for (g, mind) in minds.iter().filter(|m| m.0 % every == 0 && *m.0 > 0) {
            let cells: Vec<String> = (held.iter())
                .map(|(_, values, moves)| {
                    let error = match part {
                        0 => loss(&game, &mind.model, values, threads),
                        _ => judge(&game, &mind.policy, moves, threads).0,
                    };
                    format!("{error:.4}")
                })
                .collect();
            println!("| {g} | {} |", cells.join(" | "));
        }
    }
}
