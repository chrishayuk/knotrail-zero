//! The learning loop goes on after a stop as if it had not stopped.
use knotrail_zero::cycle::Cycle;
use knotrail_zero::game::TTT;
use knotrail_zero::gate::Verdict;
use knotrail_zero::mind::Mind;
use knotrail_zero::setup::Setup;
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
        verdicts.push(step.verdict.unwrap());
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
    assert!(verdicts.contains(&Verdict::Accepted) && verdicts.contains(&Verdict::Rejected));
    // The candidates come back with their verdicts, each beside the mind that
    // the loop had when it was judged.
    let trials = stopped.book.trials().unwrap();
    let judged: Vec<Verdict> = trials.iter().map(|t| t.verdict).collect();
    assert_eq!(judged, verdicts);
    let mut holder = Mind::default();
    for t in &trials {
        assert_eq!(t.holder, holder);
        assert_ne!(t.candidate, holder);
        if t.verdict.is_accepted() {
            holder = t.candidate.clone();
        }
    }
    assert_eq!(holder, stopped.mind);
    let rejected = stopped.book.refused(Verdict::Rejected).unwrap();
    assert_eq!(rejected, whole.book.refused(Verdict::Rejected).unwrap());
    assert_eq!(
        rejected.len(),
        verdicts.iter().filter(|v| !v.is_accepted()).count()
    );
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
/// The same with everything a variant can change, and a candidate that the
/// games could not decide is kept apart from the rejected ones.
#[test]
fn a_loop_with_a_variant_goes_on_too() {
    let varied = |threads| {
        let mut s = setup(threads);
        s.variant.adaptive = Some(16);
        s.variant.window = 2;
        s.variant.past = 0.5;
        s
    };
    let mut whole = Cycle::open(&at("varied"), varied(4)).unwrap();
    let mut commits = vec![];
    for _ in 0..STEPS {
        whole.step().unwrap();
        commits.push(whole.book.tip);
    }
    let file = at("varied-stopped");
    for commit in &commits {
        let mut cycle = Cycle::open(&file, varied(2)).unwrap();
        cycle.step().unwrap();
        assert_eq!(cycle.book.tip, *commit);
    }
    let open = whole.book.refused(Verdict::Open).unwrap();
    let trials = whole.book.trials().unwrap();
    let judged_open = trials.iter().filter(|t| t.verdict == Verdict::Open);
    assert!(!open.is_empty());
    assert_eq!(judged_open.count(), open.len());
}
