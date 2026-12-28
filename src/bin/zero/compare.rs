//! Compare Connect Four runs on the same questions, open tactics and openings.
//! zero compare --files A.knotrail,B.knotrail --reference 10 --generation 15
use crate::args::{arg, opening_of};
use crate::measures::{tactic_counts, TIMES};
use crate::regression::{changes, FIXED_SEED};
use knotrail_zero::arena::{play_match, Player};
use knotrail_zero::exam::{answers, questions, SOLVER_NODES};
use knotrail_zero::game::C4;
use knotrail_zero::mind::Mind;
use knotrail_zero::tactics::{masters, tasks, Level, Set};

fn checkpoints(file: &str, wanted: [u32; 2]) -> Result<[Mind; 2], String> {
    let mut all = crate::generations::finished(file)?;
    let mut read = |g| {
        all.remove(&g)
            .ok_or_else(|| format!("generation {g} is not finished"))
    };
    Ok([read(wanted[0])?, read(wanted[1])?])
}

pub fn compare(args: &[String]) {
    let files: String = arg(args, "files", String::new());
    let reference = arg(args, "reference", 10);
    let generation = arg(args, "generation", 15);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "match-pairs", 500);
    let sims = arg(args, "sims", 300);
    let want = arg(args, "positions", 2000);
    let each = arg(args, "each", 300);
    let limit = arg(args, "tactics-limit", 1_000_000);
    let steps = [reference, generation];
    assert!(reference < generation && sims > 0 && each > 0);
    assert!(!files.is_empty(), "give --files A.knotrail,B.knotrail");
    let runs: Vec<_> = files
        .split(',')
        .map(|file| {
            let minds = checkpoints(file, steps).unwrap_or_else(|e| panic!("{file}: {e}"));
            (file, minds)
        })
        .collect();

    let (mut exam, _) = questions(&C4, want, SOLVER_NODES, threads);
    exam.retain(|q| q.is_open());
    assert!(!exam.is_empty(), "no solved positions");
    let open = tasks(&C4, Set::Open, each, limit, threads);
    for level in Level::ALL {
        assert_eq!(
            open.iter().filter(|t| t.level == level).count(),
            each,
            "{}",
            level.name()
        );
    }
    let other = Player::rollout(TIMES * sims);
    println!(
        "# {sims} simulations against {}. Matches use the trained policy.",
        other.name()
    );
    println!("# {} solved positions. Gains and losses since generation {reference} with the same policy setting.", exam.len());
    println!("# Open tactics, {each} per level. Counts are right / slower / wrong / unresolved.");
    let levels = Level::ALL.map(|l| l.name()).join(" | ");
    println!("| file | generation | policy | points (W/D/L) | kept | gained | lost | {levels} |");
    println!(
        "|---|---:|---|---|---:|---:|---:|{}",
        "---:|".repeat(Level::ALL.len())
    );
    for (file, minds) in runs {
        for trained in [true, false] {
            let policy = if trained { "trained" } else { "off" };
            let mut before = None;
            for (g, mut mind) in steps.into_iter().zip(minds.clone()) {
                if !trained {
                    mind.policy = Default::default();
                }
                let player = mind.player(&C4, sims);
                let points = if trained && pairs > 0 {
                    let s = play_match(
                        &C4,
                        &player,
                        &other,
                        pairs,
                        opening_of(&C4),
                        FIXED_SEED,
                        threads,
                    );
                    format!("{:.4} ({}/{}/{})", s.points(), s.wins, s.draws, s.losses)
                } else {
                    String::from("-")
                };
                let right = answers(&C4, &player, &exam, threads);
                let n = right.iter().filter(|r| **r).count();
                let (gain, loss) = changes(before.get_or_insert_with(|| right.clone()), &right);
                let done = masters(&C4, &player, &open, limit, threads);
                let cells = Level::ALL.map(|level| {
                    tactic_counts(&open, &done, level)
                        .map(|n| n.to_string())
                        .join("/")
                });
                println!(
                    "| {file} | {g} | {policy} | {points} | {n} | {gain} | {loss} | {} |",
                    cells.join(" | ")
                );
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::knot::{Evaluator, Progress};
    use knotrail_zero::setup::Setup;

    #[test]
    fn checkpoints_include_unchanged_generations_and_exclude_partial_ones() {
        let dir = std::env::temp_dir().join(format!("zero-compare-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("test.knotrail");
        let path = file.to_str().unwrap();
        let setup = Setup::usual(C4, 1, 1).with_policy();
        let step = |generation, part| Progress {
            setup: setup.text(),
            generation,
            part,
        };
        let learned = Mind::from_text(include_str!("../../../bench/c4-seed-1.model")).unwrap();
        let mut book = Evaluator::create(&file, &C4).unwrap();
        book.pass(&step(0, 1), "start").unwrap();
        book.accept(&learned, &step(1, 0), "new evaluation")
            .unwrap();
        book.pass(&step(1, 1), "same policy").unwrap();
        book.pass(&step(2, 0), "same evaluation").unwrap();
        book.pass(&step(2, 1), "same policy").unwrap();
        book.pass(&step(3, 0), "same evaluation").unwrap();
        drop(book);
        assert_eq!(
            checkpoints(path, [0, 1]).unwrap(),
            [Mind::default(), learned.clone()]
        );
        assert_eq!(
            checkpoints(path, [1, 2]).unwrap(),
            [learned.clone(), learned]
        );
        assert!(checkpoints(path, [2, 3])
            .unwrap_err()
            .contains("generation 3"));
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn gains_and_losses_count_only_disagreements() {
        let before = [false, true, false, true, false];
        let after = [true, false, false, true, true];
        assert_eq!(changes(&before, &after), (2, 1));
        assert_eq!(changes(&before, &before), (0, 0));
    }
}
