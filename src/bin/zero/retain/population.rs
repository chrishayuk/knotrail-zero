use super::*;
use crate::{
    direct::{Tests, LIMIT},
    teachers::canonical,
};
use knotrail_zero::{
    arena::play_match,
    cycle::Cycle,
    exam::{answers, questions_from, Question, SOLVER_NODES},
    game::State,
    knot::Evaluator,
    setup::Setup,
    starts::Kind,
    tactics::{right_moves, tasks_from, Level, Task},
};
use std::{collections::HashSet, path::Path};

/// Reconstruct training and holdout positions before generating the
/// replication tests. Cache the sorted board keys for the shorter experiments.
pub fn long(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let mut seen = HashSet::new();
    let mut models = Vec::new();
    let mut stores = log(
        "storage",
        "window seed generation model_terms policy_terms policy_bytes repository_bytes",
    );
    for (name, window) in [("long", 6), ("control", 3)] {
        for seed in 101..=103 {
            let folder = format!("work/retention/{name}-{seed}");
            let mut s = Setup::usual(C4, seed, threads).with_policy();
            s.games = 100;
            s.sims = 100;
            s.pairs = 25;
            s.value.rounds = 1;
            s.policy.as_mut().unwrap().rounds = 1;
            s.variant.starts = Some((Kind::Mixed, 0.5));
            s.variant.window = window;
            let book = Evaluator::open(&Path::new(&folder).join("learning.knotrail")).unwrap();
            let c = Cycle::with(book, s).unwrap();
            assert_eq!(c.at.generation, 100);
            assert_eq!(c.at.part, c.setup.last_part());
            let all = c.generations().unwrap();
            let log = fs::read_to_string(format!("{folder}/learn.log")).unwrap();
            let sizes: Vec<usize> = log
                .lines()
                .filter(|x| x.contains("the repository has"))
                .map(|x| x.split_whitespace().rev().nth(1).unwrap().parse().unwrap())
                .collect();
            assert_eq!(sizes.len(), 200);
            for (&g, m) in all.range(1..) {
                writeln!(
                    stores,
                    "{window} {seed} {g} {} {} {} {}",
                    m.model.terms.len(),
                    m.policy.terms.len(),
                    m.policy.to_text().len(),
                    sizes[2 * g as usize - 1]
                )
                .unwrap();
            }
            models.push((window, seed, all));
            c.replay_samples(|_, data| seen.extend(data.iter().map(|s| canonical(s.s))))
                .unwrap();
            println!("replayed {name} {seed}, {} unique states", seen.len());
        }
    }
    let mut keys: Vec<_> = seen.iter().copied().collect();
    keys.sort_unstable();
    let mut file = BufWriter::new(fs::File::create("work/retention/long-boards").unwrap());
    for s in keys {
        writeln!(file, "{} {}", s.mine, s.theirs).unwrap();
    }
    drop(file);
    let t = Tests::suite(args);
    let fresh = independent(threads, &t, &mut seen);
    let mut out=log("long","window seed generation terms pairs points wins draws losses cpu_us solved win block double prevent prepare force fresh_solved fresh_win fresh_block fresh_double fresh_prevent fresh_prepare fresh_force");
    for (window, seed, all) in models {
        let mut previous = None;
        for (&g, m) in all.range(1..) {
            let p = &m.policy;
            if previous == Some(p) && ![5, 15, 25, 50, 75, 100].contains(&g) {
                continue;
            }
            let a = direct(p);
            let pairs = if [5, 15, 25, 50, 75, 100].contains(&g) {
                2401
            } else {
                300
            };
            let score = play_match(&C4, &a, &Player::rollout(100), pairs, 4, 93_700, threads);
            let known = measure(&a, &t.solved, &t.open, threads);
            let new = measure(&a, &fresh.0, &fresh.1, threads);
            writeln!(
                out,
                "{window} {seed} {g} {} {pairs} {:.6} {} {} {} {:.3} {known} {new}",
                p.terms.len(),
                score.points(),
                score.wins,
                score.draws,
                score.losses,
                score.ms_per_move(0) * 1000.
            )
            .unwrap();
            previous = Some(p);
        }
        out.flush().unwrap();
    }
}
pub(super) fn measure(p: &Player, exam: &[Question], tasks: &[Task], threads: usize) -> String {
    let kept = answers(&C4, p, exam, threads)
        .iter()
        .filter(|&&a| a)
        .count();
    let right = right_moves(&C4, p, tasks, LIMIT, threads);
    let counts = Level::ALL.map(|level| {
        tasks
            .iter()
            .zip(&right)
            .filter(|(t, r)| t.level == level && **r)
            .count()
            .to_string()
    });
    format!("{kept} {}", counts.join(" "))
}
pub(super) fn independent(
    threads: usize,
    t: &Tests,
    seen: &mut HashSet<State>,
) -> (Vec<Question>, Vec<Task>) {
    for seed in 1..=3 {
        for g in 0..15 {
            let text = fs::read_to_string(format!("work/retention/{seed}/{g}.lessons")).unwrap();
            for row in text.lines() {
                let mut words = row.split_whitespace().skip(1);
                seen.insert(canonical(State {
                    mine: words.next().unwrap().parse().unwrap(),
                    theirs: words.next().unwrap().parse().unwrap(),
                }));
            }
        }
    }
    seen.extend(t.open.iter().map(|x| canonical(x.s)));
    seen.extend(t.solved.iter().map(|x| canonical(x.s)));
    population(threads, seen, 97_201)
}

pub(super) fn population(
    threads: usize,
    seen: &mut HashSet<State>,
    seed: u64,
) -> (Vec<Question>, Vec<Task>) {
    let q: Vec<_> = questions_from(&C4, 2500, SOLVER_NODES, threads, seed)
        .0
        .into_iter()
        .filter(|q| q.is_open() && seen.insert(canonical(q.s)))
        .take(742)
        .collect();
    let mut n = [0; 6];
    let tasks = tasks_from(&C4, seed + 1, 450, LIMIT, threads)
        .into_iter()
        .filter(|x| {
            let k = &mut n[x.level as usize];
            if *k == 300 || !seen.insert(canonical(x.s)) {
                return false;
            }
            *k += 1;
            true
        })
        .collect();
    assert_eq!(n, [300; 6]);
    assert_eq!(q.len(), 742);
    (q, tasks)
}
