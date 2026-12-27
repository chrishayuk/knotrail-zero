//! ZERO-014: other histories. What the two parts of a generation are worth
//! together, and how a loop goes on after another decision.
use crate::args::*;
use crate::learning::setup_of;
use crate::regression::{book_of, REJUDGE_SEED};
use knotrail_zero::arena::{Fixture, Score};
use knotrail_zero::knot::{hex, Evaluator, Progress, Trial};
use knotrail_zero::mind::Mind;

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

/// Begin another history in the repository of --file: the step of
/// --generation and --part is decided the other way with --accept, or as it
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
    let begun = (book.fork(&line, &step, args.iter().any(|a| a == "--accept")))
        .unwrap_or_else(|why| panic!("{why}"));
    println!("{line} begins at {}", hex(&begun.tip));
}
