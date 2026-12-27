//! ZERO-014: three questions to every generation of a loop, and a ladder of
//! tactics. Does it predict itself better, does it beat others more often, and
//! does it know the game better? The loop itself uses none of the answers.
use crate::args::*;
use crate::learning::cycle_of;
use crate::regression::{book_of, holders, FIXED_SEED, PARTS};
use knotrail_zero::arena::{play_match, Player};
use knotrail_zero::cycle::targets;
use knotrail_zero::exam::{answers, questions, SOLVER_NODES};
use knotrail_zero::learn::loss;
use knotrail_zero::mind::Mind;
use knotrail_zero::policy::Policy;
use knotrail_zero::tactics::{masters, tasks, Answer, Level, Set, Task};
use std::sync::Arc;

/// Simulations of the opponent for one of the player.
const TIMES: u32 = 10;

/// One line for each generation, for people and for Zero Arena: the training
/// run, the generation, the points against conventional search with ten times
/// the simulations and their margin, the squared error on held-out games of
/// that generation itself, and the share of solved positions whose value it
/// keeps. Takes the options of `learn`: the games are played again.
pub fn curves(args: &[String]) {
    let mut cycle = cycle_of(args);
    let (game, threads) = (cycle.setup.game, cycle.setup.threads);
    let sims = cycle.setup.sims;
    let pairs = arg(args, "match-pairs", 1000);
    let want = arg(args, "positions", 2000);
    let (mut solved, _) = questions(&game, want, arg(args, "limit", SOLVER_NODES), threads);
    solved.retain(|q| q.is_open());
    let other = Player::rollout(TIMES * sims);
    println!(
        "# {sims} simulations. {} games against {}, {} solved positions.",
        2 * pairs,
        other.name(),
        solved.len()
    );
    println!("# run, generation, points, margin (95%), squared error on its own games, solved positions kept");
    let minds = cycle.generations().expect("generations");
    for (g, mind) in minds.iter().filter(|m| !m.1.model.terms.is_empty()) {
        let me = mind.player(&game, sims);
        // The same openings for every generation, so that they compare.
        let score = play_match(
            &game,
            &me,
            &other,
            pairs,
            opening_of(&game),
            FIXED_SEED,
            threads,
        );
        let own = targets(cycle.experience(*g).expect("games"), true);
        let kept = answers(&game, &me, &solved, threads);
        println!(
            "{} {g} {:.4} {:.4} {:.4} {:.4}",
            cycle.setup.seed,
            score.points(),
            score.margin(),
            loss(&game, &mind.model, &own, threads),
            kept.iter().filter(|k| **k).count() as f64 / kept.len().max(1) as f64
        );
    }
}

/// Every holder of a loop on the ladder of tactics, with search and without,
/// and conventional search beside it.
pub fn ladder_of_tactics(args: &[String]) {
    let book = book_of(args);
    let game = &book.game;
    let threads = arg(args, "threads", 8);
    let sims = arg(args, "sims", 300);
    let limit = arg(args, "limit", SOLVER_NODES);
    let set = if args.iter().any(|a| a == "--sealed") {
        println!("THE SEALED SET. Note this look in REPORT.md.");
        Set::Sealed
    } else {
        Set::Open
    };
    let all = tasks(game, set, arg(args, "each", 300), limit, threads);
    println!("| level | positions | a random move |");
    println!("|---|---:|---:|");
    for level in Level::ALL {
        let those: Vec<&Task> = all.iter().filter(|t| t.level == level).collect();
        let chance = those
            .iter()
            .map(|t| t.right.len() as f64 / t.moves as f64)
            .sum::<f64>();
        // On the last level one move is only the beginning.
        println!(
            "| {} | {} | {:.3} |",
            level.name(),
            those.len(),
            chance / those.len().max(1) as f64
        );
    }
    println!();
    println!("Share of right moves, of others that win more slowly, and of wrong ones. The solver could not judge the rest.");
    let heads: Vec<&str> = Level::ALL.iter().map(|l| l.name()).collect();
    println!("| player | {} |", heads.join(" | "));
    println!("|---|{}", "---:|".repeat(heads.len()));
    let row = |name: String, player: &Player| {
        let done = masters(game, player, &all, limit, threads);
        let cells: Vec<String> = (Level::ALL.iter())
            .map(|level| {
                let those: Vec<Answer> = (all.iter().zip(&done))
                    .filter(|t| t.0.level == *level)
                    .map(|t| *t.1)
                    .collect();
                let share = |answer: Answer| {
                    let n = those.iter().filter(|a| **a == answer).count();
                    n as f64 / those.len().max(1) as f64
                };
                format!(
                    "{:.3}, {:.3}, {:.3}",
                    share(Answer::Right),
                    share(Answer::Slower),
                    share(Answer::Wrong)
                )
            })
            .collect();
        println!("| {name} | {} |", cells.join(" | "));
    };
    for budget in [sims, TIMES * sims] {
        let player = Player::rollout(budget);
        row(player.name(), &player);
    }
    // Which part is to blame: the parts of the last holder, each without the
    // other's change since the first.
    let all_holders = holders(&book);
    if let (Some((first, _, old)), Some((last, _, new))) = (all_holders.first(), all_holders.last())
    {
        let mix = |model: &Mind, policy: Policy| Mind {
            model: model.model.clone(),
            policy,
        };
        let player = |mind: Mind| mind.player(game, sims);
        row(
            format!("evaluation of {last}, no policy"),
            &player(mix(new, Policy::default())),
        );
        row(
            format!("evaluation of {first}, policy of {last}"),
            &player(mix(old, new.policy.clone())),
        );
    }
    for (generation, part, mind) in all_holders {
        let name = format!("generation {generation}, {}", PARTS[part as usize]);
        row(
            format!("{name}, {sims} simulations"),
            &mind.player(game, sims),
        );
        // The policy has no say without a search.
        if part == 0 {
            let alone = Player::Greedy(Arc::new(mind.model.compile(game)));
            row(format!("{name}, no search"), &alone);
        }
    }
}
