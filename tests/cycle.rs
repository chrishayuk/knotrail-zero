//! The learning loop goes on after a stop as if it had not stopped.
use knotrail_zero::cycle::{Cycle, Setup};
use knotrail_zero::game::TTT;
use std::path::PathBuf;

const STEPS: usize = 6;

fn at(name: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("knotrail-zero-cycle-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d.join("learning.knotrail")
}
fn setup(threads: usize) -> Setup {
    let mut s = Setup::usual(TTT, 3, threads).with_policy();
    (s.games, s.sims, s.pairs) = (150, 30, 10);
    s
}

#[test]
fn a_loop_that_stops_at_every_step_makes_the_same_commits() {
    let mut whole = Cycle::open(&at("whole"), setup(4)).unwrap();
    let mut commits = vec![];
    let mut verdicts = vec![];
    for _ in 0..STEPS {
        let step = whole.step().unwrap();
        verdicts.push(step.accepted);
        commits.push(whole.book.tip);
    }
    let file = at("stopped");
    for commit in &commits {
        // Everything but the file is gone, and the threads are others.
        let mut cycle = Cycle::open(&file, setup(2)).unwrap();
        cycle.step().unwrap();
        assert_eq!(cycle.book.tip, *commit);
    }
    let stopped = Cycle::open(&file, setup(1)).unwrap();
    assert_eq!(stopped.mind, whole.mind);
    assert_eq!(stopped.book.history(), whole.book.history());
    // Both verdicts occur, so both ways are tested, and what was rejected is
    // still there.
    assert!(verdicts.contains(&true) && verdicts.contains(&false));
    let rejected = stopped.book.rejected().unwrap();
    assert_eq!(rejected, whole.book.rejected().unwrap());
    assert_eq!(rejected.len(), verdicts.iter().filter(|v| !**v).count());
    for (_, _, commit) in rejected {
        assert!(!stopped.book.mind(commit).unwrap().model.terms.is_empty());
    }
}
#[test]
fn a_loop_with_another_setup_is_refused() {
    let file = at("setup");
    drop(Cycle::open(&file, setup(2)).unwrap());
    let mut other = setup(2);
    other.sims += 1;
    let refusal = Cycle::open(&file, other).err().unwrap();
    assert!(refusal.contains("another setup"));
}
