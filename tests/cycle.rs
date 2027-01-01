//! The learning loop goes on after a stop as if it had not stopped.
use knotrail_zero::cycle::Cycle;
use knotrail_zero::game::TTT;
use knotrail_zero::gate::Verdict;
use knotrail_zero::knot::{Evaluator, Progress, Trial};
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
/// Another history leaves main where a candidate was rejected. Main stays as
/// it is, both share what came before, and each goes on after a stop.
#[test]
fn another_history_begins_with_a_rejected_candidate() {
    let file = at("fork");
    let mut first = Cycle::open(&file, setup(4)).unwrap();
    for _ in 0..STEPS {
        first.step().unwrap();
    }
    let (tip, trials) = (first.book.tip, first.book.trials().unwrap());
    let refused = trials.iter().find(|t| t.verdict == Verdict::Rejected);
    let refused = refused.unwrap().clone();
    drop(first);
    let mut other = setup(3);
    other.variant.reseed = Some((refused.generation, 8));
    let step = Progress {
        setup: other.text(),
        generation: refused.generation,
        part: refused.part,
    };
    for (line, reverse) in [("reversed", true), ("kept", false)] {
        let book = Evaluator::open(&file).unwrap();
        let begun = book.fork(line, &step, reverse).unwrap();
        let mind = begun.mind(begun.tip).unwrap();
        let wanted = [&refused.holder, &refused.candidate][reverse as usize];
        assert_eq!(&mind, wanted);
        drop(begun);
        let open = || {
            let book = Evaluator::open_line(&file, line).unwrap();
            Cycle::with(book, other.clone()).unwrap()
        };
        open().step().unwrap();
        let mut cycle = open();
        cycle.step().unwrap();
        // What came before the fork is the same, and the fork itself is no
        // candidate of the loop.
        let all = cycle.book.trials().unwrap();
        let before = |t: &&Trial| (t.generation, t.part) <= (step.generation, step.part);
        assert_eq!(
            all.iter().filter(before).count(),
            trials.iter().filter(before).count()
        );
        assert!(cycle.book.history().unwrap().len() > 2);
        // A line of that name is not begun twice.
        let again = Evaluator::open(&file).unwrap();
        assert!(again.fork(line, &step, reverse).is_err());
    }
    assert_eq!(Evaluator::open(&file).unwrap().tip, tip);
}
/// A verdict that let a candidate through is reversed too: the new line goes on
/// with the mind that was there before.
#[test]
fn another_history_takes_back_an_accepted_candidate() {
    let file = at("take-back");
    let mut first = Cycle::open(&file, setup(4)).unwrap();
    for _ in 0..STEPS {
        first.step().unwrap();
    }
    let trials = first.book.trials().unwrap();
    // One that replaced something, so that there is a mind to go back to.
    let taken = trials.iter().rfind(|t| t.verdict.is_accepted()).unwrap();
    assert!(!taken.holder.model.terms.is_empty());
    let step = Progress {
        setup: setup(4).text(),
        generation: taken.generation,
        part: taken.part,
    };
    let book = Evaluator::open(&file).unwrap();
    let begun = book.fork("back", &step, true).unwrap();
    assert_eq!(begun.mind(begun.tip).unwrap(), taken.holder);
}

#[test]
fn a_reserved_position_teaches_nothing() {
    let plain = || Cycle::open(&at("plain"), setup(4)).unwrap();
    let kept = TTT.play(&TTT.play(&TTT.start(), 4), 0);
    let before = plain().experience(0).unwrap().to_vec();
    let met: Vec<u32> = (before.iter().filter(|s| s.s == kept))
        .map(|s| s.game)
        .collect();
    assert!(!met.is_empty());
    let mut with = setup(4);
    with.variant.reserve = Some(Box::leak(Box::new([kept])));
    let mut cycle = Cycle::open(&at("reserve"), with.clone()).unwrap();
    // Whole games are left out, and the others stay as they were.
    let rest: Vec<_> = (before.iter().filter(|s| !met.contains(&s.game)))
        .map(|s| (s.game, s.s, s.visits))
        .collect();
    let after: Vec<_> = (cycle.experience(0).unwrap().iter())
        .map(|s| (s.game, s.s, s.visits))
        .collect();
    assert_eq!(after, rest);
    // The list is a part of the stored setup.
    assert!(with.text().contains("variant.reserve (1, "));
    assert!(!setup(4).text().contains("reserve"));
}
