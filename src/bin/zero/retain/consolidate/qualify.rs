//! Only read frozen snapshots. Never send an outcome back into training.
use super::*;
use crate::{args::load_mind, teachers::canonical};
use knotrail_zero::{
    arena::shuffled_openings,
    mcts::{Config, Leaf, Search},
    strategy::verify,
    tactics::Level,
};
use std::collections::HashSet;

struct Case {
    id: String,
    full: bool,
    m: Mind,
}
fn cases(Dirs { work, out: result }: &Dirs) -> Vec<Case> {
    let mut out = vec![];
    let extension = fs::read_to_string(format!("{result}/extend.txt")).unwrap();
    for seed in 1..=3 {
        out.push(Case {
            id: format!("{seed} Start 0 slow"),
            full: true,
            m: load_mind(&format!("{work}/C2-{seed}-100/0-slow.model")),
        });
        for (end, arms, steps) in [
            (100, ARMS.to_vec(), vec![25, 50, 75, 100]),
            (
                500,
                extension.trim().split(',').collect(),
                vec![200, 300, 400, 500],
            ),
        ] {
            for arm in arms {
                for &g in &steps {
                    let full = matches!(g, 100 | 300 | 500);
                    let mut add = |a: &str, label: &str, full| {
                        out.push(Case {
                            id: format!("{seed} {a} {g} {label}"),
                            full,
                            m: load_mind(&format!("{work}/{arm}-{seed}-{end}/{g}-{label}.model")),
                        })
                    };
                    if arm == "C2" {
                        add("C1", "fast", full)
                    }
                    if arm.starts_with('S') {
                        add(arm, "pre", false);
                        add(arm, "merge", false);
                    }
                    if full && arm != "C2" && (!arm.starts_with('S') || arm == "S3" || end == 500) {
                        add(arm, "fast", false)
                    }
                    add(arm, "slow", full);
                }
            }
        }
    }
    out
}
fn file(out: &str, name: &str, cols: &str) -> BufWriter<fs::File> {
    let mut f = BufWriter::new(fs::File::create(format!("{out}/{name}.txt")).unwrap());
    writeln!(f, "seed arm step stage {cols}").unwrap();
    f
}
const STREAM: u64 = 1_100_017;
pub(super) fn repeat(dirs: &Dirs, threads: usize) {
    let mut log = file(&dirs.out, "repeat", "stream wins draws losses");
    for c in cases(dirs) {
        let fields: Vec<_> = c.id.split_whitespace().collect();
        if !matches!(fields[2], "0" | "100" | "500")
            || !matches!(
                fields[1],
                "Start" | "C1" | "C2" | "C6" | "S3" | "S4" | "S5" | "S6" | "S7"
            )
            || fields[3] == "fast" && fields[1] != "C1"
        {
            continue;
        }
        let a = direct(&c.m.policy);
        for stream in 1_100_041..=1_100_043 {
            let s = play_match(&C4, &a, &Player::rollout(100), 2401, 4, stream, threads);
            writeln!(log, "{} {stream} {} {} {}", c.id, s.wins, s.draws, s.losses).unwrap();
        }
        log.flush().unwrap();
    }
}
pub(super) fn matches(dirs: &Dirs, threads: usize) {
    let mut log = file(
        &dirs.out,
        "matches",
        "pairs wins draws losses cpu_us policy value bytes",
    );
    for c in cases(dirs) {
        let step =
            c.id.split_whitespace()
                .nth(2)
                .unwrap()
                .parse::<usize>()
                .unwrap();
        let pairs = if matches!(step, 0 | 100 | 300 | 500) {
            2401
        } else {
            500
        };
        let a = direct(&c.m.policy);
        let s = play_match(&C4, &a, &Player::rollout(100), pairs, 4, STREAM, threads);
        writeln!(
            log,
            "{} {pairs} {} {} {} {:.3} {} {} {}",
            c.id,
            s.wins,
            s.draws,
            s.losses,
            1e6 * s.cpu[0] / s.moves[0] as f64,
            c.m.policy.terms.len(),
            c.m.model.terms.len(),
            c.m.to_text().len()
        )
        .unwrap();
        log.flush().unwrap();
    }
}

fn timed(m: &Mind, threads: usize) -> [f64; 5] {
    let model = m.model.compile(&C4);
    let policy = m.policy.compile(&C4);
    let lines = shuffled_openings(&C4, 4, STREAM + 1);
    let games = par::map(&lines[..100], threads, |i, opening| {
        let mut stats = [0.; 5];
        for colour in 0..2 {
            let mut s = opening.iter().fold(C4.start(), |s, &mv| C4.play(&s, mv));
            let mut r = Rng::of(STREAM + 1, i as u64, colour as u64);
            let mut side = colour;
            loop {
                if let Some(z) = C4.outcome(&s) {
                    stats[0] += 0.5 + if side == 0 { z } else { -z } * 0.5;
                    break;
                }
                let leaf = if side == 0 {
                    Leaf::Ordered(&model, &policy)
                } else {
                    Leaf::Rollout
                };
                let t = cpu();
                let mv = {
                    let mut tree = Search::new(C4, s, leaf, Config::new(100), Rng(r.draw()));
                    tree.simulate();
                    tree.simulate();
                    while cpu() - t < 0.0003 {
                        tree.simulate()
                    }
                    tree.best().0
                };
                stats[1 + side] += cpu() - t;
                stats[3 + side] += 1.;
                side = 1 - side;
                s = C4.play(&s, mv);
            }
        }
        stats
    });
    let mut sums = [0.; 5];
    for x in games {
        for (v, d) in sums.iter_mut().zip(x) {
            *v += d
        }
    }
    sums
}
pub(super) fn guided(dirs: &Dirs, threads: usize) {
    let mut log=file(&dirs.out,"guided","wins draws losses guided_us rollout_us timed_points_of_200 timed_guided_us timed_rollout_us");
    for c in cases(dirs).into_iter().filter(|c| c.full) {
        let s = play_match(
            &C4,
            &c.m.player(&C4, 100),
            &Player::rollout(100),
            150,
            4,
            STREAM + 1,
            threads,
        );
        let [pts, t0, t1, n0, n1] = timed(&c.m, threads);
        writeln!(
            log,
            "{} {} {} {} {:.2} {:.2} {pts} {:.2} {:.2}",
            c.id,
            s.wins,
            s.draws,
            s.losses,
            1e6 * s.cpu[0] / s.moves[0] as f64,
            1e6 * s.cpu[1] / s.moves[1] as f64,
            1e6 * t0 / n0,
            1e6 * t1 / n1
        )
        .unwrap();
        log.flush().unwrap();
    }
}
pub(super) fn exclusions(work: &str) -> HashSet<State> {
    let mut seen = HashSet::new();
    for dir in fs::read_dir(work).unwrap() {
        let path = dir.unwrap().path().join("boards");
        let text = fs::read_to_string(&path).unwrap();
        let n = text.lines().count();
        assert!(matches!(n, 12800 | 64000));
        for row in text.lines() {
            let (mine, theirs) = row.split_once(' ').unwrap();
            seen.insert(canonical(State {
                mine: mine.parse().unwrap(),
                theirs: theirs.parse().unwrap(),
            }));
        }
    }
    for path in [
        "results/strategy/answers.txt",
        "results/strategy/confirm/answers.txt",
    ] {
        for row in fs::read_to_string(path).unwrap().lines().skip(1) {
            let mut it = row.split_whitespace().skip(1);
            seen.insert(canonical(State {
                mine: it.next().unwrap().parse().unwrap(),
                theirs: it.next().unwrap().parse().unwrap(),
            }));
        }
    }
    seen
}
pub(super) fn proofs(dirs: &Dirs, threads: usize) {
    let battery = super::super::rehearsal::future::strategy::battery(
        threads,
        exclusions(&dirs.work),
        1_100_027,
    );
    let out = &dirs.out;
    let mut roots = fs::File::create(format!("{out}/roots.txt")).unwrap();
    writeln!(roots, "kind mine theirs").unwrap();
    for q in &battery.exam {
        writeln!(roots, "exam {} {}", q.s.mine, q.s.theirs).unwrap()
    }
    for t in &battery.tasks {
        writeln!(roots, "{:?} {} {}", t.level, t.s.mine, t.s.theirs).unwrap()
    }
    let forced: Vec<_> = battery
        .tasks
        .iter()
        .filter(|t| t.level == Level::Force)
        .collect();
    assert_eq!(forced.len(), 300);
    let mut log = file(&dirs.out, "proof", "index result calls witness");
    let mut accuracy = file(
        &dirs.out,
        "accuracy",
        "solved win block double prevent prepare",
    );
    for c in cases(dirs) {
        let p = direct(&c.m.policy);
        let pick = |s| p.choose(&C4, &s, &mut Rng::new(0));
        let solved = battery
            .exam
            .iter()
            .filter(|q| q.is_kept_by(pick(q.s)))
            .count();
        let mut counts = [0; 5];
        for t in battery.tasks.iter().filter(|t| t.level != Level::Force) {
            counts[t.level as usize] += usize::from(t.right.contains(&pick(t.s)));
        }
        let [a, b, d, e, f] = counts;
        writeln!(accuracy, "{} {solved} {a} {b} {d} {e} {f}", c.id).unwrap();
        let proof = par::map(&forced, threads, |_, t| verify(t.s, |_, s| pick(s)));
        for (idx, (result, n, line)) in proof.into_iter().enumerate() {
            writeln!(log, "{} {idx} {result} {n} {line}", c.id).unwrap();
        }
        log.flush().unwrap();
    }
}

pub(super) fn transfer(dirs: &Dirs, threads: usize) {
    let Dirs { out, work } = dirs;
    let mut seen = exclusions(work);
    for name in ["roots", "defences"] {
        for row in fs::read_to_string(format!("{out}/{name}.txt"))
            .unwrap()
            .lines()
            .skip(1)
        {
            let fields: Vec<_> = row.split_whitespace().collect();
            let mut s = State {
                mine: fields[1].parse().unwrap(),
                theirs: fields[2].parse().unwrap(),
            };
            seen.insert(canonical(s));
            if name == "defences" && fields[3] == "F" {
                for c in fields[4].bytes() {
                    s = C4.play(&s, c - b'1');
                    seen.insert(canonical(s));
                }
            }
        }
    }
    let battery = super::super::rehearsal::future::strategy::battery(threads, seen, 1_100_059);
    let targets: Vec<_> = battery
        .tasks
        .iter()
        .filter(|t| t.level == Level::Force)
        .collect();
    assert_eq!(targets.len(), 300);
    let mut data = fs::File::create(format!("{out}/transfer.txt")).unwrap();
    let mut proof = BufWriter::new(fs::File::create(format!("{out}/transfer-proof.txt")).unwrap());
    writeln!(data, "seed method wins draws losses").unwrap();
    writeln!(proof, "seed method index mine theirs outcome calls witness").unwrap();
    for seed in 1..=3 {
        for name in ["start", "pre", "slow", "uniform", "refuted", "divergence"] {
            let label = if name == "start" {
                "0-slow".to_string()
            } else {
                format!("100-{name}")
            };
            let m = load_mind(&format!("{work}/S4-{seed}-100/{label}.model"));
            let p = direct(&m.policy);
            let results = par::map(&targets, threads, |_, t| {
                verify(t.s, |_, s| p.choose(&C4, &s, &mut Rng::new(0)))
            });
            for (i, (status, n, line)) in results.into_iter().enumerate() {
                let s = targets[i].s;
                writeln!(
                    proof,
                    "{seed} {name} {i} {} {} {status} {n} {line}",
                    s.mine, s.theirs
                )
                .unwrap();
            }
            let score = play_match(&C4, &p, &Player::rollout(100), 2401, 4, 1_100_061, threads);
            writeln!(
                data,
                "{seed} {name} {} {} {}",
                score.wins, score.draws, score.losses
            )
            .unwrap();
        }
    }
}
