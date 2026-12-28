//! Evaluation runs only on frozen files. Scores never feed back into fit.
use super::{
    methods::routed,
    population::{independent, measure},
    *,
};
use crate::direct::Tests;
use knotrail_zero::{arena::play_match, exam::answers, game::State, tactics::right_moves};
const ARMS: [&str; 8] = ["early", "late", "refit", "001", "002", "003", "004", "005"];
fn read(seed: usize, name: &str) -> Policy {
    let t = fs::read_to_string(format!("{OUT}/models/{seed}-{name}.policy")).unwrap();
    Policy::from_text(&t).unwrap()
}

fn player(seed: usize, name: &str) -> Player {
    if name == "004" {
        let tree = fs::read_to_string(format!("{OUT}/models/{seed}-004.tree")).unwrap();
        routed(&read(seed, "early"), &read(seed, "late"), &tree)
    } else {
        direct(&read(seed, name))
    }
}
fn responses(t: &Tests, p: &Player) -> Vec<bool> {
    let mut a = answers(&C4, p, &t.solved, t.threads);
    a.extend(right_moves(
        &C4,
        p,
        &t.open,
        crate::direct::LIMIT,
        t.threads,
    ));
    a
}
pub fn evaluate(args: &[String]) {
    let t = Tests::suite(args);
    let mut seen = training();
    let fresh = independent(t.threads, &t, &mut seen);
    let mut results=log("evaluation","seed arm points100 cpu_us fresh_six_ply_points100 solved win block double prevent prepare force fresh_solved fresh_win fresh_block fresh_double fresh_prevent fresh_prepare fresh_force");
    let mut repairs = log(
        "repairs",
        "seed arm task losses recovered gains sacrificed common_right_lost common_wrong_repaired",
    );
    let mut details = log(
        "matches",
        "seed arm match_seed plies wins draws losses learner_cpu_us opponent_cpu_us",
    );
    for seed in [3, 1, 2] {
        let old = responses(&t, &player(seed, "early"));
        let late = responses(&t, &player(seed, "late"));
        for name in ARMS {
            let p = player(seed, name);
            let now = responses(&t, &p);
            let mut categories = vec![0; t.solved.len()];
            categories.extend(t.open.iter().map(|x| 1 + x.level as usize));
            for (i, kind) in [
                "exam", "win", "block", "double", "prevent", "prepare", "force",
            ]
            .iter()
            .enumerate()
            {
                let mut counts = [0; 6];
                for j in 0..now.len() {
                    if categories[j] != i {
                        continue;
                    }
                    let (a, b, c) = (old[j], late[j], now[j]);
                    for (k, yes) in [
                        a && !b,
                        a && !b && c,
                        !a && b,
                        !a && b && !c,
                        a && b && !c,
                        !a && !b && c,
                    ]
                    .into_iter()
                    .enumerate()
                    {
                        counts[k] += usize::from(yes)
                    }
                }
                writeln!(
                    repairs,
                    "{seed} {name} {kind} {}",
                    counts.map(|n| n.to_string()).join(" ")
                )
                .unwrap();
            }
            let mut points = 0.;
            let mut us = 0.;
            let mut fresh_score = 0.;
            for key in [81001, 81002, 81003, 81004, 81005, 93701] {
                let ply = if key == 93701 { 6 } else { 4 };
                let m = play_match(&C4, &p, &Player::rollout(100), 2401, ply, key, t.threads);
                writeln!(
                    details,
                    "{seed} {name} {key} {ply} {} {} {} {:.4} {:.4}",
                    m.wins,
                    m.draws,
                    m.losses,
                    m.ms_per_move(0) * 1000.,
                    m.ms_per_move(1) * 1000.
                )
                .unwrap();
                if ply == 4 {
                    points += m.points() / 5.;
                    us += m.ms_per_move(0) * 200.;
                } else {
                    fresh_score = m.points()
                }
            }
            let known = measure(&p, &t.solved, &t.open, t.threads);
            let other = measure(&p, &fresh.0, &fresh.1, t.threads);
            writeln!(
                results,
                "{seed} {name} {points:.7} {us:.3} {fresh_score:.7} {known} {other}"
            )
            .unwrap();
            results.flush().unwrap();
        }
    }
}

fn training() -> std::collections::HashSet<State> {
    let data = fs::read_to_string("work/retention/long-boards").expect("run retain-long first");
    data.lines()
        .map(|line| {
            let (m, y) = line.split_once(' ').unwrap();
            State {
                mine: m.parse().unwrap(),
                theirs: y.parse().unwrap(),
            }
        })
        .collect()
}

pub fn confirm(args: &[String]) {
    let threads = arg(args, "threads", 8);
    super::methods::confirm_models(threads);
    let mut f = log(
        "confirmation-matches",
        "seed arm match_seed plies points wins draws losses us_per_move",
    );
    let mut positions = log(
        "confirmation",
        "seed arm terms bytes exam win block double prevent prepare force",
    );
    let mut ledger = log(
        "answers",
        "set seed kind index mine theirs early late replay_order3",
    );
    for seed in [3, 1, 2] {
        for name in ["early", "late", "confirmed"] {
            let a = player(seed, name);
            for key in [82001, 82002, 82003, 82004, 82005, 93702] {
                let ply = if key == 93702 { 6 } else { 4 };
                let m = play_match(&C4, &a, &Player::rollout(100), 2401, ply, key, threads);
                writeln!(
                    f,
                    "{seed} {name} {key} {ply} {:.7} {} {} {} {:.4}",
                    m.points(),
                    m.wins,
                    m.draws,
                    m.losses,
                    m.ms_per_move(0) * 1000.
                )
                .unwrap();
            }
            f.flush().unwrap();
        }
    }
    let mut t = Tests::suite(args);
    let mut seen = training();
    let _ = independent(threads, &t, &mut seen);
    let fresh = super::population::population(threads, &mut seen, 98_201);
    for set in ["open", "confirmation"] {
        if set == "confirmation" {
            t.solved.clone_from(&fresh.0);
            t.open.clone_from(&fresh.1);
        }
        for seed in 1..=3 {
            let scores = ["early", "late", "confirmed"].map(|name| {
                let a = player(seed, name);
                if set == "confirmation" {
                    let p = read(seed, name);
                    writeln!(
                        positions,
                        "{seed} {name} {} {} {}",
                        p.terms.len(),
                        p.to_text().len(),
                        measure(&a, &t.solved, &t.open, threads)
                    )
                    .unwrap();
                }
                responses(&t, &a)
            });
            for (i, &earlier) in scores[0].iter().enumerate() {
                let (kind, id, s) = if i < t.solved.len() {
                    ("exam", i, t.solved[i].s)
                } else {
                    let j = i - t.solved.len();
                    let task = &t.open[j];
                    (
                        ["win", "block", "double", "prevent", "prepare", "force"]
                            [task.level as usize],
                        j,
                        task.s,
                    )
                };
                writeln!(
                    ledger,
                    "{set} {seed} {kind} {id} {} {} {} {} {}",
                    s.mine,
                    s.theirs,
                    u8::from(earlier),
                    u8::from(scores[1][i]),
                    u8::from(scores[2][i])
                )
                .unwrap();
            }
        }
    }
}
