//! Standalone evaluation after every history is frozen.
use super::*;
use knotrail_zero::tactics::{tasks_from, Level};

pub(super) fn exclude(d: &Dirs) -> HashSet<State> {
    let mut seen = super::super::qualify::exclusions("work/consolidate");
    let board = |x: &str, y: &str| State {
        mine: x.parse().unwrap(),
        theirs: y.parse().unwrap(),
    };
    for (file, i) in [("roots", 1), ("transfer-proof", 3), ("defences", 1)] {
        for line in fs::read_to_string(format!("results/consolidate/{file}.txt"))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = line.split_whitespace().collect();
            let mut s = board(f[i], f[i + 1]);
            seen.insert(canonical(s));
            if file == "defences" && f[3] == "F" {
                for c in f[4].bytes() {
                    s = C4.play(&s, c - b'1');
                    seen.insert(canonical(s));
                }
            }
        }
    }
    for seed in SEEDS {
        let path = dir(d, seed);
        for file in
            std::iter::once("boards".to_owned()).chain(long::METHODS.map(|m| format!("inputs-{m}")))
        {
            let data = fs::read_to_string(format!("{path}/{file}")).unwrap();
            if file == "boards" {
                assert_eq!(data.lines().count(), 64000)
            }
            for line in data.lines() {
                let (x, y) = line.split_once(' ').unwrap();
                seen.insert(canonical(board(x, y)));
            }
        }
        for row in fs::read_to_string(format!("{}/cases-{seed}.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = row.split_whitespace().collect();
            let mut s = board(f[0], f[1]);
            if f[6] != "-" {
                for c in f[6].bytes() {
                    s = C4.play(&s, c - b'1');
                    seen.insert(canonical(s));
                }
            }
        }
        for row in fs::read_to_string(format!("{}/branches-{seed}.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = row.split_whitespace().collect();
            seen.insert(canonical(board(f[4], f[5])));
            if f[6] != "-" {
                for pair in f[6].split('/') {
                    let (x, y) = pair.split_once(',').unwrap();
                    seen.insert(canonical(board(x, y)));
                }
            }
        }
    }
    crate::retain::rehearsal::future::strategy::exclude_history(seen)
}
fn cases(d: &Dirs) -> Vec<(String, Player)> {
    let mut players = vec![];
    for seed in SEEDS {
        let path = dir(d, seed);
        let mut add = |g: u32, label: &str, file: &str| {
            let m = read(&path, g, file);
            players.push((format!("{seed} {g} {label}"), direct(&m.policy)));
        };
        add(0, "start", "slow");
        for name in ["root", "random", "fragile", "minimum", "branches", "solver"] {
            add(100, name, name);
        }
        for g in (100..=500).step_by(100) {
            for method in long::METHODS {
                add(g, method, &format!("long-{method}"))
            }
        }
    }
    players
}
pub(super) fn matches(d: &Dirs, threads: usize) {
    let mut out = log(d, "matches", "seed step method stream wins draws losses");
    for (id, p) in cases(d) {
        for stream in [1200013, 1200014] {
            let score = play_match(&C4, &p, &Player::rollout(100), 2401, 4, stream, threads);
            writeln!(
                out,
                "{id} {stream} {} {} {}",
                score.wins, score.draws, score.losses
            )
            .unwrap();
        }
        out.flush().unwrap()
    }
}
pub(super) fn proofs(d: &Dirs, threads: usize) {
    let players = cases(d);
    let mut seen = exclude(d);
    println!("excluding {} canonical roots", seen.len());
    let mut boards = log(d, "roots", "panel index mine theirs");
    let mut records = log(
        d,
        "proof",
        "seed step method panel index result calls refutation",
    );
    for (panel, key) in [("A", 1200011), ("B", 1200012)] {
        let qs: Vec<_> = tasks_from(&C4, key, 450, crate::direct::LIMIT, threads)
            .into_iter()
            .filter(|t| t.level == Level::Force && seen.insert(canonical(t.s)))
            .take(300)
            .map(|t| t.s)
            .collect();
        assert_eq!(qs.len(), 300);
        for (i, s) in qs.iter().enumerate() {
            writeln!(boards, "{panel} {i} {} {}", s.mine, s.theirs).unwrap()
        }
        boards.flush().unwrap();
        for (id, p) in &players {
            let results = par::map(&qs, threads, |_, &s| check(p, s));
            for (i, (status, calls, line)) in results.into_iter().enumerate() {
                writeln!(records, "{id} {panel} {i} {status} {calls} {line}").unwrap()
            }
        }
        records.flush().unwrap();
        println!("completed {panel}");
    }
}
