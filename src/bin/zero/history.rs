//! ZERO-014: other histories. What the two parts of a generation are worth
//! together, and how a loop goes on after another decision.
use crate::args::*;
use crate::learning::{cycle_of, setup_of};
use crate::regression::{book_of, REJUDGE_SEED};
use knotrail_zero::arena::{Fixture, Score};
use knotrail_zero::cycle::targets;
use knotrail_zero::exam::{questions, SOLVER_NODES};
use knotrail_zero::knot::{hex, Evaluator, Progress, Trial};
use knotrail_zero::learn::loss;
use knotrail_zero::mind::Mind;
use knotrail_zero::policy::Policy;

/// Two candidates of one generation, one for each part.
fn pairs_of(trials: &[Trial]) -> Vec<(&Trial, &Trial)> {
    (trials.windows(2))
        .filter(|w| w[0].generation == w[1].generation)
        .map(|w| (&w[0], &w[1]))
        .collect()
}

/// The evaluation and the policy of each generation, alone and together,
/// against the mind the generation began with. All over the same openings.
pub fn joint(args: &[String]) {
    let book = book_of(args);
    let game = book.game;
    let sims = arg(args, "sims", 300);
    let games = arg(args, "pairs", 1000);
    let trials = book.trials().expect("trials");
    println!("| generation | evaluation alone | policy alone | both | both, beyond the sum of the two | accepted |");
    println!("|---:|---:|---:|---:|---:|---|");
    for (value, moves) in pairs_of(&trials) {
        let base = value.holder.player(&game, sims);
        let fixture = Fixture {
            game,
            opening: opening_of(&game),
            seed: REJUDGE_SEED + 2 * value.generation as u64,
            threads: arg(args, "threads", 8),
        };
        let play = |model: &Mind, policy: &Mind| -> Score {
            let mind = Mind {
                model: model.model.clone(),
                policy: policy.policy.clone(),
            };
            fixture.play(&mind.player(&game, sims), &base, 0..games)
        };
        let scores = [
            play(&value.candidate, &value.holder),
            play(&value.holder, &moves.candidate),
            play(&value.candidate, &moves.candidate),
        ];
        let [a, b, both] = scores.map(|s| s.points() - 0.5);
        println!(
            "| {} | {} | {} | {} | {:+.3} | {}, {} |",
            value.generation,
            scores[0].show(),
            scores[1].show(),
            scores[2].show(),
            both - a - b,
            value.verdict.word(),
            moves.verdict.word()
        );
    }
}

/// Every candidate of the evaluation against the holder it met, both with the
/// same policy, taken from several generations. If the candidates do better
/// under old policies, evaluation and policy have grown apart. If they lose
/// under all of them, the evaluation itself is worse.
pub fn frozen_policy(args: &[String]) {
    let book = book_of(args);
    let game = book.game;
    let sims = arg(args, "sims", 300);
    let pairs = arg(args, "pairs", 1000);
    let numbers = |name: &str, usual: &str| -> Vec<u32> {
        let given: String = arg(args, name, usual.to_string());
        given.split(',').filter_map(|g| g.parse().ok()).collect()
    };
    let (generations, policies) = (
        numbers("generations", "8,9,10,11,12,13,14,15,16"),
        numbers("policies", "1,7,10,13"),
    );
    let trials = book.trials().expect("trials");
    let policy_after = |g: u32| -> &Policy {
        let held = trials
            .iter()
            .rfind(|t| t.generation <= g && t.verdict.is_accepted());
        &held.expect("a holder").candidate.policy
    };
    let heads: Vec<String> = policies.iter().map(|g| format!("policy of {g}")).collect();
    println!("| evaluation of | {} | no policy |", heads.join(" | "));
    println!("|---:|{}---:|", "---:|".repeat(heads.len()));
    let none = Policy::default();
    for t in trials
        .iter()
        .filter(|t| t.part == 0 && generations.contains(&t.generation))
    {
        let fixture = Fixture {
            game,
            opening: opening_of(&game),
            seed: REJUDGE_SEED + 2 * t.generation as u64,
            threads: arg(args, "threads", 8),
        };
        let cells: Vec<String> = (policies.iter().map(|g| policy_after(*g)))
            .chain([&none])
            .map(|policy| {
                let [me, other] = [&t.candidate, &t.holder].map(|m| {
                    let mind = Mind {
                        model: m.model.clone(),
                        policy: policy.clone(),
                    };
                    mind.player(&game, sims)
                });
                fixture.play(&me, &other, 0..pairs).show()
            })
            .collect();
        println!("| {} | {} |", t.generation, cells.join(" | "));
    }
}

/// The error of every candidate of the evaluation, and of the holder it met,
/// on held-out games of several times and on solved positions. Takes the
/// options of `learn`: the games are played again.
pub fn replay(args: &[String]) {
    let mut cycle = cycle_of(args);
    let (game, threads) = (cycle.setup.game, cycle.setup.threads);
    let every: u32 = arg(args, "every", 4);
    let trials = cycle.book.trials().expect("trials");
    let last = cycle.at.generation;
    let mut tests = vec![];
    for g in (0..=last).step_by(every as usize) {
        let games = targets(cycle.experience(g).expect("games"), true);
        tests.push((format!("games of {g}"), games));
    }
    let limit = arg(args, "limit", SOLVER_NODES);
    let (solved, _) = questions(&game, arg(args, "positions", 2000), limit, threads);
    let truth = solved.iter().map(|q| (q.s, q.value as f64)).collect();
    tests.push(("solved positions".to_string(), truth));
    let heads: Vec<&str> = tests.iter().map(|t| t.0.as_str()).collect();
    println!("Squared error, the holder's and then the candidate's.");
    println!("| generation | terms | verdict | {} |", heads.join(" | "));
    println!("|---:|---:|---|{}", "---:|".repeat(heads.len()));
    for t in trials.iter().filter(|t| t.part == 0) {
        let cells: Vec<String> = (tests.iter())
            .map(|(_, data)| {
                let [old, new] =
                    [&t.holder, &t.candidate].map(|m| loss(&game, &m.model, data, threads));
                format!("{old:.4} → {new:.4}")
            })
            .collect();
        println!(
            "| {} | {} | {} | {} |",
            t.generation,
            t.candidate.model.terms.len(),
            t.verdict.word(),
            cells.join(" | ")
        );
    }
}

/// Begin another history in the repository of --file: the step of
/// --generation and --part is decided the other way with --reverse, or as it
/// was, for comparison. Takes the options of `learn`, with --line for the name
/// of the history. `learn` with the same options goes on from there.
pub fn fork(args: &[String]) {
    let setup = setup_of(args);
    let file: String = arg(args, "file", String::new());
    let line: String = arg(args, "line", String::new());
    let step = Progress {
        setup: setup.text(),
        generation: arg(args, "generation", 0),
        part: arg(args, "part", 0),
    };
    let book = Evaluator::open(std::path::Path::new(&file)).expect("a repository");
    let begun = (book.fork(&line, &step, args.iter().any(|a| a == "--reverse")))
        .unwrap_or_else(|why| panic!("{why}"));
    println!("{line} begins at {}", hex(&begun.tip));
}
