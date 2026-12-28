//! Hold positions fixed, replace the teacher's effort, and fit a new
//! direct policy from scratch. Only root visits are supplied to the learner.
use crate::args::{arg, opening_of};
use crate::direct::Tests;
use crate::regression::FIXED_SEED;
use crate::study::pilot;
use knotrail_zero::arena::{play_match, Player};
use knotrail_zero::cycle::lessons;
use knotrail_zero::exam::answers;
use knotrail_zero::game::{State, C4};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::par;
use knotrail_zero::policy::Policy;
use knotrail_zero::rng::Rng;
use knotrail_zero::teach::{grow_fixed, judge, Cfg, Lesson};
use std::collections::HashSet;
use std::sync::Arc;

const BUDGETS: [u32; 4] = [300, 1000, 3000, 10000];
const HOLD: usize = 512;

/// Horizontal reflection is used only to separate data splits.
pub(crate) fn canonical(s: State) -> State {
    let flip = |bits: u64| {
        let mut out = 0;
        for x in 0..C4.w {
            for y in 0..C4.h {
                if bits & C4.bit(x, y) != 0 {
                    out |= C4.bit(C4.w - 1 - x, y);
                }
            }
        }
        out
    };
    s.min(State {
        mine: flip(s.mine),
        theirs: flip(s.theirs),
    })
}

fn label(s: State, seed: u64, i: usize) -> [Lesson; 4] {
    let mut teacher = Search::new(
        C4,
        s,
        Leaf::Rollout,
        Config::new(0),
        Rng::of(seed, 400, i as u64),
    );
    BUDGETS.map(|sims| {
        teacher.cfg.sims = sims;
        teacher.run();
        let moves = teacher.moves();
        let total: u32 = moves.iter().map(|m| m.1).sum();
        assert!(total > 0);
        let share = moves.iter().map(|m| m.1 as f64 / total as f64).collect();
        Lesson { s, share }
    })
}

pub fn teachers(args: &[String]) {
    let root: String = arg(args, "root", "work/experiments".into());
    let save: String = arg(args, "save", String::new());
    if !save.is_empty() {
        std::fs::create_dir_all(&save).unwrap();
    }
    let n = arg(args, "train", 6000usize);
    let tests = Tests::new(args);
    let threads = tests.threads;
    let cfg = Cfg {
        rounds: 16,
        grow: 8,
        ..Cfg::new(threads)
    };
    let truth = BUDGETS.map(|b| answers(&C4, &Player::rollout(b), &tests.solved, threads));
    println!(
        "# Each student starts empty. {n} training boards, {HOLD} held out, 16 rounds of 8 terms."
    );
    for seed in 1..=3 {
        let mut cycle = pilot(&root, seed, threads);
        let samples = cycle.experience(15).expect("experience");
        let mut used: HashSet<_> = tests
            .solved
            .iter()
            .map(|q| canonical(q.s))
            .chain(tests.open.iter().map(|t| canonical(t.s)))
            .collect();
        let mut take = |held, count| {
            lessons(&C4, samples, held)
                .into_iter()
                .map(|l| l.s)
                .filter(|s| C4.moves(s).n >= 2 && used.insert(canonical(*s)))
                .take(count)
                .collect::<Vec<_>>()
        };
        let hold = take(true, HOLD);
        let mut boards = take(false, n);
        assert_eq!((boards.len(), hold.len()), (n, HOLD));
        boards.extend(hold);
        let labels = par::map(&boards, threads, |i, &s| label(s, seed, i));
        for (k, budget) in BUDGETS.into_iter().enumerate() {
            let data: Vec<_> = labels.iter().map(|l| l[k].clone()).collect();
            let (train, hold) = data.split_at(n);
            let mut policy = Policy::default();
            for r in 0..cfg.rounds {
                grow_fixed(
                    &C4,
                    &mut policy,
                    train,
                    &cfg,
                    1 + r as u32,
                    seed * 1000 + r as u64,
                );
            }
            assert_eq!(policy.terms.len(), cfg.rounds * cfg.grow);
            if !save.is_empty() {
                std::fs::write(
                    format!("{save}/student-{seed}-{budget}.policy"),
                    policy.to_text(),
                )
                .unwrap();
            }
            let player = Player::Direct(Arc::new(policy.compile(&C4)));
            let (kl, hits) = judge(&C4, &policy, hold, threads);
            let kept = answers(&C4, &player, &tests.solved, threads);
            let pairs = kept.iter().zip(&truth[k]);
            let only_student = pairs.clone().filter(|(a, b)| **a && !**b).count();
            let only_teacher = pairs.filter(|(a, b)| !**a && **b).count();
            let teacher = truth[k].iter().filter(|&&a| a).count();
            let score = play_match(
                &C4,
                &player,
                &Player::rollout(100),
                tests.pairs,
                opening_of(&C4),
                FIXED_SEED,
                threads,
            );
            println!("# {seed} {budget} KL {kl:.6} agreement {hits:.4} teacher_kept {teacher} student_only {only_student} teacher_only {only_teacher} vs100 {:.4} {}/{}/{}",score.points(),score.wins,score.draws,score.losses);
            tests.row(&format!("{seed} {budget} direct"), &player);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn teacher_prefixes_equal_separate_searches() {
        let s = C4.play(&C4.start(), 2);
        assert_eq!(canonical(s), canonical(C4.play(&C4.start(), 4)));
        for (b, l) in BUDGETS.into_iter().zip(label(s, 1, 0)) {
            let mut search = Search::new(C4, s, Leaf::Rollout, Config::new(b), Rng::of(1, 400, 0));
            search.run();
            let moves = search.moves();
            let n: u32 = moves.iter().map(|m| m.1).sum();
            for ((m, count, _), (&legal, p)) in moves
                .into_iter()
                .zip(C4.moves(&s).as_slice().iter().zip(l.share))
            {
                assert_eq!(m, legal);
                assert_eq!(count as f64 / n as f64, p);
            }
        }
    }
}

/// No new fit. Decrease the search budget for each saved student while
/// holding conventional leaf playouts and the opponent fixed.
pub fn withdraw(args: &[String]) {
    let dir: String = arg(args, "students", "results/composition/students".into());
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "match-pairs", 500);
    let (mut exam, _) =
        knotrail_zero::exam::questions(&C4, 2000, knotrail_zero::exam::SOLVER_NODES, threads);
    exam.retain(|q| q.is_open());
    println!(
        "# seed teacher student_sims vs100 wins draws losses kept_on_{} student_us",
        exam.len()
    );
    for seed in 1..=3 {
        for budget in BUDGETS {
            let path = format!("{dir}/student-{seed}-{budget}.policy");
            let p = Arc::new(crate::args::load_policy(&path).compile(&C4));
            for b in [100, 30, 10, 0] {
                let student = Player::student(b, &p);
                let kept = answers(&C4, &student, &exam, threads)
                    .into_iter()
                    .filter(|&a| a)
                    .count();
                let s = play_match(
                    &C4,
                    &student,
                    &Player::rollout(100),
                    pairs,
                    opening_of(&C4),
                    FIXED_SEED,
                    threads,
                );
                println!(
                    "{seed} {budget} {b} {:.4} {} {} {} {kept} {:.3}",
                    s.points(),
                    s.wins,
                    s.draws,
                    s.losses,
                    s.ms_per_move(0) * 1000.
                );
                if b == 0 {
                    let t = play_match(
                        &C4,
                        &student,
                        &Player::rollout(budget),
                        100,
                        opening_of(&C4),
                        FIXED_SEED,
                        threads,
                    );
                    println!(
                        "# {seed} {budget} direct_vs_teacher {:.4} {}/{}/{}",
                        t.points(),
                        t.wins,
                        t.draws,
                        t.losses
                    );
                }
            }
        }
    }
}

#[cfg(test)]
mod withdrawal {
    use super::*;
    use knotrail_zero::arena::Kind;
    #[test]
    fn only_the_zero_budget_bypasses_search() {
        let p = Arc::new(Policy::default().compile(&C4));
        assert!(matches!(Player::student(0, &p), Player::Direct(_)));
        assert!(matches!(
            Player::student(30, &p),
            Player::Mcts {
                kind: Kind::Prior,
                model: None,
                sims: 30,
                ..
            }
        ));
        assert!(matches!(Kind::Prior.leaf(None, Some(&p)), Leaf::Prior(_)));
    }
}
