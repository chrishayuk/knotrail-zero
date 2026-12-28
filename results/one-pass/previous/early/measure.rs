//! Measurement only. Nothing here can change a threshold.
use super::*;
use std::{collections::BTreeMap, hint::black_box};

/// Agreement on self-play that calibration never saw, by whole games.
pub(super) fn holdout(d: &Dirs, threads: usize) {
    let used = recorded();
    let rows = par::map(&ALL, threads, |_, &seed| {
        let q = Quick::load(d, seed);
        let tuned = read_boards(&format!("{}/calibration-{seed}", d.work));
        let games = episodes(&q, HOLDOUT, seed, EPISODES, &[&used, &tuned]);
        save_boards(d, "holdout", seed, &games);
        let mut text = String::new();
        for (name, id) in ARMS.into_iter().skip(1) {
            let mut clusters = BTreeMap::new();
            for game in games.iter().filter(|g| !g.is_empty()) {
                let mut n = [0usize; 5];
                for e in game {
                    let (m, k, short) = q.act(id, e.x, e.last);
                    // The small policy alone is all shortcut.
                    let short = short || id == SMALL;
                    if !short {
                        assert_eq!((m, k), e.want);
                    }
                    let same = m == e.want.0;
                    for (v, yes) in n.iter_mut().zip([
                        true,
                        short,
                        !same,
                        same && k != e.want.1,
                        q.unsafe_((m, k), e.want),
                    ]) {
                        *v += usize::from(yes)
                    }
                }
                *clusters.entry(n).or_insert(0usize) += 1
            }
            for (n, count) in clusters {
                let n = n.map(|v| v.to_string()).join(" ");
                text += &format!("{seed} {name} {n} {count}\n")
            }
        }
        text
    });
    let mut out = log(
        d,
        "holdout",
        "seed method examples shortcuts move_errors owner_errors unsafe games",
    );
    for r in rows {
        out.write_all(r.as_bytes()).unwrap()
    }
}
struct Trace {
    // State, controller before, move and controller after of each own turn.
    turns: Vec<(State, usize, u8, usize)>,
    z: usize,
    short: usize,
    cpu: f64,
}
/// The protocol of `games`, keeping the decisions. The opponent draws the
/// same numbers for every method, so two games are equal up to the first
/// different move.
fn trace(q: &Quick, id: usize, line: &[u8], side: usize, key: u64, game: usize) -> Trace {
    let mut rng = Rng::of(key, 2, game as u64);
    let mut s = line.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
    let mut last = NONE;
    let mut t = Trace {
        turns: vec![],
        z: 0,
        short: 0,
        cpu: 0.,
    };
    loop {
        let own = C4.ply(&s) as usize % 2 == side;
        if let Some(value) = C4.outcome(&s) {
            t.z = (1. - if own { value } else { -value }) as usize;
            return t;
        }
        let m = if own {
            let start = cpu();
            let (m, k, short) = q.act(id, s, last);
            t.cpu += cpu() - start;
            t.short += usize::from(short);
            t.turns.push((s, last, m, k));
            last = k;
            m
        } else {
            Player::rollout(100).choose(&C4, &s, &mut rng)
        };
        s = C4.play(&s, m)
    }
}
pub(super) fn matches(d: &Dirs, threads: usize) {
    let key = 1903001;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(
        d,
        "games",
        "seed method wins draws losses decisions shortcuts cpu_us move_diverged owner_first outcome_better outcome_worse",
    );
    for seed in ALL {
        let q = Quick::load(d, seed);
        let mut base: Vec<Trace> = vec![];
        for (name, id) in ARMS {
            let all: Vec<Trace> = par::map(&openings, threads, |i, line| {
                [0, 1].map(|side| trace(&q, id, line, side, key, i * 2 + side))
            })
            .into_iter()
            .flatten()
            .collect();
            let mut n = [0usize; 9];
            for (i, t) in all.iter().enumerate() {
                n[t.z] += 1;
                n[3] += t.turns.len();
                n[4] += t.short;
                let Some(b) = base.get(i) else { continue };
                let pairs = || t.turns.iter().zip(&b.turns);
                let moved = pairs().position(|(a, b)| a.2 != b.2);
                let owned = pairs().position(|(a, b)| a.3 != b.3);
                if moved.is_none() {
                    assert_eq!((t.z, t.turns.len()), (b.z, b.turns.len()));
                }
                n[5] += usize::from(moved.is_some());
                n[6] += usize::from(owned.is_some_and(|k| moved.is_none_or(|m| k < m)));
                n[7] += usize::from(t.z < b.z);
                n[8] += usize::from(t.z > b.z);
            }
            let time = all.iter().map(|t| t.cpu).sum::<f64>() * 1e6 / n[3] as f64;
            let text = n.map(|v| v.to_string());
            writeln!(
                out,
                "{seed} {name} {} {time:.5} {}",
                text[..5].join(" "),
                text[5..].join(" ")
            )
            .unwrap();
            out.flush().unwrap();
            if id == FULL {
                base = all
            }
        }
    }
}
/// The same decisions for every method, one thread, methods in rotation.
pub(super) fn bench(d: &Dirs) {
    const ROUNDS: usize = 25;
    let key = 1904001;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(d, "bench", "seed method decisions round cpu_us");
    for seed in ALL {
        let q = Quick::load(d, seed);
        let states: Vec<(State, usize)> = openings[..300]
            .iter()
            .enumerate()
            .flat_map(|(i, line)| trace(&q, FULL, line, i % 2, key, i).turns)
            .map(|t| (t.0, t.1))
            .collect();
        for round in 0..=ROUNDS {
            for j in 0..ARMS.len() {
                let (name, id) = ARMS[(round + j) % ARMS.len()];
                let start = cpu();
                for &(x, last) in &states {
                    black_box(q.act(id, black_box(x), last));
                }
                let time = (cpu() - start) * 1e6 / states.len() as f64;
                // The first round only fills the caches.
                if round > 0 {
                    writeln!(out, "{seed} {name} {} {round} {time:.5}", states.len()).unwrap()
                }
            }
        }
    }
}
/// Where the time goes, and which decisions the shortcuts take. The states
/// are those of the benchmark.
pub(super) fn profile(d: &Dirs) {
    let key = 1904001;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(
        d,
        "profile",
        "seed decisions agreed exit exit_agreed first first_agreed select_us one_policy_us votes_us choices_us full_agreed_us full_disputed_us",
    );
    for seed in ALL {
        let q = Quick::load(d, seed);
        let b = &q.a.bank;
        let states: Vec<(State, usize)> = openings[..300]
            .iter()
            .enumerate()
            .flat_map(|(i, line)| trace(&q, FULL, line, i % 2, key, i).turns)
            .map(|t| (t.0, t.1))
            .collect();
        let (agreed, disputed): (Vec<_>, Vec<_>) =
            states.iter().partition(|(x, _)| b.choices(*x).len() == 1);
        let takes =
            |rows: &[(State, usize)], id| rows.iter().filter(|&&(x, k)| q.act(id, x, k).2).count();
        let time = |rows: &[(State, usize)], f: &dyn Fn(State, usize)| {
            let mut runs: Vec<f64> = (0..15)
                .map(|_| {
                    let start = cpu();
                    for &(x, k) in rows {
                        f(black_box(x), k)
                    }
                    (cpu() - start) * 1e6 / rows.len() as f64
                })
                .collect();
            runs.sort_by(f64::total_cmp);
            runs[7]
        };
        let costs = [
            time(&states, &|x, _| {
                black_box(q.old(x));
            }),
            time(&states, &|x, _| {
                black_box(fast(&q.early[0], x));
            }),
            time(&states, &|x, _| {
                black_box(b.dict.votes(&C4, &x));
            }),
            time(&states, &|x, _| {
                black_box(b.choices(x));
            }),
            time(&agreed, &|x, k| {
                black_box(q.act(FULL, x, k));
            }),
            time(&disputed, &|x, k| {
                black_box(q.act(FULL, x, k));
            }),
        ];
        writeln!(
            out,
            "{seed} {} {} {} {} {} {} {}",
            states.len(),
            agreed.len(),
            takes(&states, EXIT),
            takes(&agreed, EXIT),
            takes(&states, FIRST),
            takes(&agreed, FIRST),
            costs.map(|c| format!("{c:.4}")).join(" ")
        )
        .unwrap()
    }
}
/// The shortcut again from the definitions: uncompiled sums and fresh votes.
fn alternate(q: &Quick, check: &Cross, id: usize, x: State, last: usize) -> (u8, usize) {
    let slow = |p: &Policy| rank(x, |m| p.raw(&C4, &x, m));
    let old = q.old(x);
    match id {
        SMALL => (slow(&q.a.small).0, NONE),
        LEGACY | EXIT => {
            let (m, gap) = slow(&q.a.bank.ps[old]);
            let limit = if id == EXIT { q.exit } else { q.a.threshold };
            if gap < limit {
                return check.decision(x, last);
            }
            let keeps = id == EXIT && last != NONE && pick(&check.plain[last], x) == m;
            (m, if keeps { last } else { old })
        }
        FIRST => {
            let (m, gap) = slow(&q.a.small);
            if gap < q.first {
                return check.decision(x, last);
            }
            (m, if last == NONE { old } else { last })
        }
        _ => check.decision(x, last),
    }
}
/// Complete strategies on exposed roots. Every verdict is reached twice.
pub(super) fn panels(d: &Dirs, threads: usize) {
    let (_, historical) = original(threads);
    let mut probes = HashSet::new();
    for s in ALL {
        for t in ["boards", "fit"] {
            probes.extend(read_boards(&format!("{}/{t}-{s}", source().work)))
        }
    }
    let clean: Vec<State> = historical
        .iter()
        .copied()
        .filter(|&x| !probes.contains(&canonical(x)))
        .collect();
    let mut out = log(
        d,
        "panels",
        "panel seed method roots original full wins original_kept full_kept gained",
    );
    let mut skipped = log(d, "excluded", "panel roots contaminated");
    let mut all = vec![("historical", historical.len(), clean)];
    for name in ["repeat1", "repeat2", "repeat3", "sealed"] {
        let text = fs::read_to_string(format!("work/continue/{name}")).unwrap();
        let roots: Vec<State> = text
            .lines()
            .map(|l| {
                let (a, b) = l.split_once(' ').unwrap();
                State {
                    mine: a.parse().unwrap(),
                    theirs: b.parse().unwrap(),
                }
            })
            .collect();
        let n = roots.len();
        let kept: Vec<_> = roots
            .into_iter()
            .filter(|&x| !probes.contains(&canonical(x)))
            .collect();
        all.push((name, n, kept))
    }
    for (panel, n, roots) in all {
        // The last holdout of GENERALISE has been read since.
        let panel = if panel == "sealed" { "spent" } else { panel };
        writeln!(skipped, "{panel} {n} {}", n - roots.len()).unwrap();
        let mut clusters = vec![[0usize; 7]; roots.len()];
        for seed in ALL {
            let q = Quick::load(d, seed);
            let plain: Vec<_> = q.a.bank.ps.iter().map(direct).collect();
            let check = Cross {
                b: &q.a.bank,
                rules: q.rule(),
                current: false,
                plain: &plain,
            };
            let wins = par::map(&roots, threads, |_, &x| {
                let original = prove(x, NONE, &mut 5_000_000, &|s, k| q.a.play(0, s, k));
                let won = ARMS.map(|(_, id)| {
                    let act = |s, k| {
                        let (m, k, _) = q.act(id, s, k);
                        (m, k)
                    };
                    let win = prove(x, NONE, &mut 5_000_000, &act).expect("incomplete proof");
                    let again = backward(x, NONE, &mut HashMap::new(), &|s, k| {
                        alternate(&q, &check, id, s, k)
                    });
                    assert_eq!(win, again);
                    win
                });
                (original.unwrap(), won)
            });
            for (i, (name, _)) in ARMS.iter().enumerate() {
                let count = |f: &dyn Fn(bool, bool, bool) -> bool| {
                    wins.iter().filter(|(o, w)| f(*o, w[0], w[i])).count()
                };
                writeln!(
                    out,
                    "{panel} {seed} {name} {} {} {} {} {} {} {}",
                    roots.len(),
                    count(&|o, _, _| o),
                    count(&|_, f, _| f),
                    count(&|_, _, w| w),
                    count(&|o, _, w| o && w),
                    count(&|_, f, w| f && w),
                    count(&|_, f, w| !f && w)
                )
                .unwrap()
            }
            for ((_, w), c) in wins.iter().zip(&mut clusters) {
                for (v, yes) in c.iter_mut().zip([
                    w[0],
                    w[1],
                    w[0] && w[1],
                    w[2],
                    w[0] && w[2],
                    w[3],
                    w[0] && w[3],
                ]) {
                    *v += usize::from(yes)
                }
            }
            out.flush().unwrap()
        }
        let mut same = BTreeMap::new();
        for c in clusters {
            *same.entry(c).or_insert(0usize) += 1
        }
        for (c, n) in same {
            let c = c.map(|v| v.to_string()).join(" ");
            writeln!(out, "{panel} all cluster {c} {n}").unwrap()
        }
    }
}
