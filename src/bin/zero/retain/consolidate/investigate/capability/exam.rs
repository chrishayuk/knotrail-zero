//! Frozen policies only. No path from this module back into fitting.
use super::*;
use knotrail_zero::tactics::{tasks_from, Level};

fn players(d: &Dirs) -> Vec<(String, Player)> {
    let mut rows = vec![];
    for seed in ALL {
        let path = folder(d, seed);
        let external = pairs(d, seed);
        for g in [0, 100, 200, 300, 400, 500] {
            let add = |name: &str| format!("{seed} {g} {name}");
            rows.push((add("sleep"), direct(&read(&external, g, "slow").policy)));
            if g == 0 {
                continue;
            }
            if g == 100 {
                for name in fit::SHORT.into_iter().chain(["reference"]) {
                    rows.push((add(name), direct(&read(&path, g, name).policy)));
                }
            } else {
                for name in fit::LONG {
                    rows.push((add(name), direct(&read(&path, g, name).policy)))
                }
                for name in ["single", "route"] {
                    rows.push((add(name), gate::load(d, seed, g, name)))
                }
            }
        }
    }
    rows
}

pub(super) fn matches(d: &Dirs, threads: usize) {
    let mut out = log(
        d,
        "matches",
        "seed step method stream wins draws losses cpu_us",
    );
    for (id, p) in players(d) {
        let g = id
            .split_whitespace()
            .nth(1)
            .unwrap()
            .parse::<u32>()
            .unwrap();
        if !matches!(g, 0 | 100 | 500) {
            continue;
        }
        for stream in [1200013, 1200014] {
            let s = play_match(&C4, &p, &Player::rollout(100), 2401, 4, stream, threads);
            writeln!(
                out,
                "{id} {stream} {} {} {} {:.3}",
                s.wins,
                s.draws,
                s.losses,
                1e6 * s.cpu[0] / s.moves[0] as f64
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
}
pub(super) fn proofs(d: &Dirs, threads: usize, more: bool) {
    let cases = if more { followup(d) } else { players(d) };
    let prev = Dirs {
        work: "work/repair".into(),
        out: "results/repair".into(),
    };
    let mut seen = measure::exclude(&prev);
    let old = fs::read_to_string("results/repair/roots.txt").unwrap();
    let originals: Vec<_> = old
        .lines()
        .skip(1)
        .map(|l| {
            let f: Vec<_> = l.split_whitespace().collect();
            (
                f[0],
                State {
                    mine: f[2].parse().unwrap(),
                    theirs: f[3].parse().unwrap(),
                },
            )
        })
        .collect();
    let mut inputs = HashSet::new();
    for seed in ALL {
        let path = pairs(d, seed);
        for line in fs::read_to_string(format!("{path}/boards"))
            .unwrap()
            .lines()
        {
            let (a, b) = line.split_once(' ').unwrap();
            inputs.insert(canonical(State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }));
        }
        for line in fs::read_to_string(format!("{}/sets-{seed}.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = line.split_whitespace().collect();
            for i in [3, 6] {
                inputs.insert(canonical(State {
                    mine: f[i].parse().unwrap(),
                    theirs: f[i + 1].parse().unwrap(),
                }));
            }
        }
        let source = &source(d, seed);
        let old = direct(&read(&path, 0, "slow").policy);
        let current = direct(&read(&path, 100, "slow").policy);
        for a in anchors(source, seed).iter().filter(|a| a.slot < 2 && a.old) {
            if let Some(f) = locate::failure(a, &old, &current) {
                inputs.insert(canonical(f.own[f.first]));
            }
        }
    }
    assert!(originals
        .iter()
        .all(|(_, s)| !inputs.contains(&canonical(*s))));
    seen.extend(inputs);
    seen.extend(originals.iter().map(|(_, s)| canonical(*s)));
    println!("{} canonical exclusions", seen.len());
    if more {
        for row in fs::read_to_string(format!("{}/roots.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = row.split_whitespace().collect();
            seen.insert(canonical(State {
                mine: f[2].parse().unwrap(),
                theirs: f[3].parse().unwrap(),
            }));
        }
    }
    let mut roots = log(
        d,
        if more { "more-roots" } else { "roots" },
        "panel index mine theirs",
    );
    let mut proofs = log(
        d,
        if more { "more-proof" } else { "proof" },
        if more {
            "seed method panel index result calls witness"
        } else {
            "seed step method panel index result calls witness"
        },
    );
    for (key, panel) in ["A", "B", "C", "D", "E", "F"].into_iter().enumerate() {
        if (key >= 4) != more {
            continue;
        }
        let states: Vec<_> = if key < 2 {
            originals
                .iter()
                .filter(|(p, _)| *p == panel)
                .map(|x| x.1)
                .collect()
        } else {
            tasks_from(
                &C4,
                1300020 + key as u64,
                450,
                crate::direct::LIMIT,
                threads,
            )
            .into_iter()
            .filter(|t| t.level == Level::Force && seen.insert(canonical(t.s)))
            .take(300)
            .map(|t| t.s)
            .collect()
        };
        assert_eq!(states.len(), 300);
        for (i, s) in states.iter().enumerate() {
            writeln!(roots, "{panel} {i} {} {}", s.mine, s.theirs).unwrap()
        }
        roots.flush().unwrap();
        for (id, p) in &cases {
            let checked = par::map(&states, threads, |_, &s| check(p, s));
            for (i, (z, n, line)) in checked.into_iter().enumerate() {
                writeln!(proofs, "{id} {panel} {i} {z} {n} {line}").unwrap()
            }
        }
        proofs.flush().unwrap();
        println!("panel {panel} resolved")
    }
}

fn followup(d: &Dirs) -> Vec<(String, Player)> {
    let mut out = vec![];
    for seed in ALL {
        let path = folder(d, seed);
        for name in [
            "reference",
            "sleep",
            "early",
            "route",
            "flat",
            "joint",
            "shuffle1",
            "grow",
            "growshuffle",
        ] {
            let p = match name {
                "route" => gate::load(d, seed, 500, "route"),
                "early" => direct(&read(&path, 500, "route").policy),
                "sleep" => direct(&read(&pairs(d, seed), 500, "slow").policy),
                "reference" => direct(&read(&path, 100, "reference").policy),
                _ => direct(&read(&path, 500, name).policy),
            };
            out.push((format!("{seed} {name}"), p))
        }
    }
    out
}
pub(super) fn repeat(d: &Dirs, threads: usize) {
    let mut out = log(
        d,
        "repeat",
        "seed method plies fixture_id wins draws losses",
    );
    let players = followup(d);
    let opponent = Player::rollout(100);
    for (id, p) in players {
        let name = id.split_whitespace().nth(1).unwrap();
        if !matches!(name, "reference" | "sleep" | "early" | "route") {
            continue;
        }
        for stream in 1300041..=1300047 {
            let opening = if stream <= 1300045 { 4 } else { 5 };
            let fixture = knotrail_zero::arena::Fixture {
                game: C4,
                seed: if opening == 5 { 1300046 } else { stream },
                opening,
                threads,
            };
            let begin = if stream == 1300047 { 2401 } else { 0 };
            let s = fixture.play(&p, &opponent, begin..begin + 2401);
            writeln!(
                out,
                "{id} {opening} {stream} {} {} {}",
                s.wins, s.draws, s.losses
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
}
