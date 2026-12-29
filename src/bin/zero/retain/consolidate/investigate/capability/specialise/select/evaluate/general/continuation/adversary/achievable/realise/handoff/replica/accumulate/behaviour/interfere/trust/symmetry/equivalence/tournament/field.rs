use super::*;
use knotrail_zero::{
    arena::Kind as Type,
    mcts::{Config as SearchConfig, Search as Tree},
    policy::Policy,
};
use std::sync::Arc;
pub(super) const QUALIFY: usize = 96;
pub(super) const PAIRS: usize = 192;
pub(super) fn openings() -> Vec<Vec<u8>> {
    let mut seen = HashSet::new();
    let mut xs = knotrail_zero::arena::shuffled_openings(&C4, 4, 244000);
    xs.retain(|line| {
        let x = start(line);
        x != reflect(x) && seen.insert(canonical(x))
    });
    assert!(xs.len() >= QUALIFY + PAIRS);
    xs
}
pub(super) fn start(line: &[u8]) -> State {
    line.iter().fold(C4.start(), |x, &a| C4.play(&x, a))
}
pub(super) enum Engine {
    Classic(Player, bool),
    Selector(Box<sharing::Player>, &'static str),
}
impl Engine {
    pub fn direct(&self) -> bool {
        !matches!(self, Self::Classic(Player::Mcts { .. }, _))
    }
    pub fn act(&self, x: State, k: usize, r: &mut Rng, until: Option<f64>) -> Move {
        match self {
            Self::Selector(v, method) => v.act(method, x, k),
            Self::Classic(
                Player::Mcts {
                    sims,
                    kind,
                    model,
                    policy,
                    c,
                },
                proof,
            ) if until.is_some() || *proof => {
                let mut cfg = SearchConfig::new(*sims);
                cfg.c = c.unwrap_or(cfg.c);
                cfg.prove = *proof;
                let mut tree = Tree::new(
                    C4,
                    x,
                    kind.leaf(model.as_deref(), policy.as_deref()),
                    cfg,
                    Rng(r.draw()),
                );
                if let Some(deadline) = until {
                    tree.simulate();
                    tree.simulate();
                    while cpu() < deadline && tree.root_proved().is_none() {
                        tree.simulate()
                    }
                } else {
                    tree.run()
                }
                (tree.best().0, NONE)
            }
            Self::Classic(p, _) => (p.choose(&C4, &x, r), NONE),
        }
    }
}
fn reflected(m: &mut Mind) {
    let expand = |terms: &mut Vec<knotrail_zero::model::Term>| {
        let mut extra = vec![];
        for term in terms.iter_mut() {
            term.weight /= 2.;
            let mut t = term.clone();
            for q in &mut t.template.preds {
                q.dx = -q.dx
            }
            t.template.preds.sort();
            extra.push(t)
        }
        terms.extend(extra)
    };
    expand(&mut m.policy.terms);
    expand(&mut m.model.terms);
}
pub(super) fn roster() -> Vec<String> {
    let mut names = vec![];
    for s in 1..=3 {
        for g in 1..=10 {
            names.push(format!("arena-{s}-{g}"))
        }
        names.push(format!("guided-{s}"));
        for arm in ["early", "confirmed", "pooled"] {
            names.push(format!("{arm}-{s}"))
        }
    }
    for s in ALL {
        for arm in ["frame", "shared"] {
            names.push(format!("{arm}-{s}"))
        }
    }
    for w in [3, 6] {
        for s in 101..=103 {
            names.push(format!("ema-{w}-{s}"))
        }
    }
    for name in [
        "ema-direct",
        "mirror-ema",
        "joint",
        "joint-mirror",
        "joint-prove",
        "joint-fast",
    ] {
        names.push(name.to_string())
    }
    names
}
pub(super) fn engine(d: &Dirs, id: &str) -> Engine {
    let simple = |p| Engine::Classic(p, false);
    let direct = |q: Policy| simple(Player::Direct(Arc::new(q.compile(&C4))));
    let load = |name: &str| crate::args::load_mind(&format!("{}/players/{name}.model", d.out));
    let repair = |name: &str| {
        Policy::from_text(
            &fs::read_to_string(format!("results/retention/models/{name}.policy")).unwrap(),
        )
        .unwrap()
    };
    let (name, suffix) = id.split_once('-').unwrap_or((id, ""));
    match name {
        "frame" | "shared" => Engine::Selector(
            Box::new(sharing::Player::load(
                &Dirs {
                    out: "results/equivalence".into(),
                    work: "work/equivalence".into(),
                },
                suffix.parse().unwrap(),
            )),
            if name == "frame" { "frame" } else { "shared" },
        ),
        "arena" | "guided" => {
            let file = if name == "arena" {
                let (s, g) = suffix.split_once('-').unwrap();
                format!("seed-{s}-gen-{g}")
            } else {
                format!("seed-{suffix}-guided")
            };
            simple(crate::args::load_mind(&format!("arena/Players/{file}.model")).player(&C4, 100))
        }
        "early" | "confirmed" | "pooled" => {
            let mut m = Mind {
                policy: repair(&format!(
                    "{suffix}-{}",
                    if name == "early" {
                        "early"
                    } else {
                        "confirmed"
                    }
                )),
                ..Mind::default()
            };
            if name == "pooled" {
                reflected(&mut m)
            }
            direct(m.policy)
        }
        "ema" if suffix != "direct" => simple(load(id).player(&C4, 100)),
        _ => {
            let mut m = load("ema-6-101");
            if id == "ema-direct" {
                return direct(m.policy);
            }
            if id.starts_with("joint") {
                m.policy = repair("3-confirmed")
            }
            if id != "joint" {
                reflected(&mut m)
            }
            if id == "joint-fast" {
                return simple(Player::guided(
                    100,
                    Type::Policy,
                    &Arc::new(m.model.compile(&C4)),
                    &Arc::new(m.policy.compile(&C4)),
                ));
            }
            assert!(matches!(
                id,
                "joint" | "joint-prove" | "joint-mirror" | "mirror-ema"
            ));
            Engine::Classic(m.player(&C4, 100), id == "joint-prove")
        }
    }
}
pub(super) struct ResultRow {
    pub points: [usize; 3],
    pub calls: [usize; 2],
    pub time: [f64; 2],
    pub pairs: Vec<u8>,
}
pub(super) fn contest(
    e: &Engine,
    xs: &[Vec<u8>],
    threads: usize,
    key: u64,
    limit: Option<f64>,
    opponent: impl Fn(State, &mut Rng) -> u8 + Sync,
) -> ResultRow {
    games(e, xs, threads, key, limit, |x, _, r| (opponent(x, r), NONE))
}
fn games(
    e: &Engine,
    xs: &[Vec<u8>],
    threads: usize,
    key: u64,
    limit: Option<f64>,
    opponent: impl Fn(State, usize, &mut Rng) -> Move + Sync,
) -> ResultRow {
    let rows = par::map(xs, threads, |i, line| {
        let mut out = ([0usize; 3], [0; 2], [0.; 2], 0u8);
        for side in 0..2 {
            let mut x = start(line);
            let mut rng = [
                Rng::of(key, 1, (2 * i + side) as u64),
                Rng::of(key, 2, (2 * i + side) as u64),
            ];
            let mut owner = [NONE; 2];
            loop {
                let j = (C4.ply(&x) as usize % 2) ^ side;
                if let Some(z) = C4.outcome(&x) {
                    let rank = (1. - if j == 0 { z } else { -z }) as usize;
                    out.0[rank] += 1;
                    out.3 = out.3 * 3 + (2 - rank) as u8;
                    break;
                }
                let t = cpu();
                let (m, k) = if j == 0 {
                    e.act(x, owner[0], &mut rng[0], limit.map(|l| t + l))
                } else {
                    opponent(x, owner[1], &mut rng[1])
                };
                owner[j] = k;
                out.2[j] += cpu() - t;
                out.1[j] += 1;
                assert!(C4.moves(&x).as_slice().contains(&m));
                x = C4.play(&x, m)
            }
        }
        out
    });
    let mut result = ResultRow {
        points: [0; 3],
        calls: [0; 2],
        time: [0.; 2],
        pairs: vec![],
    };
    for (p, c, t, j) in rows {
        for (a, b) in result.points.iter_mut().zip(p) {
            *a += b
        }
        for i in 0..2 {
            result.calls[i] += c[i];
            result.time[i] += t[i]
        }
        result.pairs.push(j)
    }
    result
}
pub(super) const HEADER: &str =
    "id track opponent wins draws losses calls other_calls us other_us pairs";
pub(super) fn write(f: &mut impl Write, id: &str, e: &Engine, vs: &str, v: &ResultRow) {
    let [w, d, l] = v.points;
    let [a, b] = v.calls;
    let pairs = v
        .pairs
        .iter()
        .map(|&k| char::from(b'0' + k))
        .collect::<String>();
    let track = if e.direct() { "Direct" } else { "Guided" };
    writeln!(
        f,
        "{id} {track} {vs} {w} {d} {l} {a} {b} {:.2} {:.2} {pairs}",
        v.time[0] * 1e6,
        v.time[1] * 1e6
    )
    .unwrap();
    f.flush().unwrap()
}
pub(super) fn play(d: &Dirs, threads: usize, screen: bool) {
    let all = openings();
    let xs = if screen {
        &all[..QUALIFY]
    } else {
        &all[QUALIFY..QUALIFY + PAIRS]
    };
    let mut f = log(d, if screen { "screen" } else { "ladder" }, HEADER);
    let names = if screen { roster() } else { finalists(d) };
    for id in &names {
        let e = engine(d, id);
        let budgets: &[u32] = if screen {
            &[100]
        } else {
            &[0, 30, 100, 300, 1000, 3000, 10000]
        };
        for &sims in budgets {
            let opp = if sims == 0 {
                Player::Random
            } else {
                Player::rollout(sims)
            };
            let v = contest(
                &e,
                xs,
                threads,
                if screen { 244001 } else { 244002 },
                None,
                |x, r| opp.choose(&C4, &x, r),
            );
            write(&mut f, id, &e, &sims.to_string(), &v)
        }
    }
}
pub(super) fn finalists(d: &Dirs) -> Vec<String> {
    let mut ids = [
        "early-3",
        "confirmed-3",
        "pooled-3",
        "shared-3",
        "frame-3",
        "ema-direct",
        "ema-6-101",
        "guided-1",
        "mirror-ema",
        "joint",
        "joint-mirror",
        "joint-prove",
        "joint-fast",
    ]
    .map(String::from)
    .to_vec();
    let raw = fs::read_to_string(format!("{}/screen.txt", d.out)).unwrap();
    assert_eq!(raw.lines().count(), roster().len() + 1);
    for prefix in ["arena-", "guided-", "ema-", "Direct", "Guided"] {
        let id = raw
            .lines()
            .skip(1)
            .map(|r| r.split_whitespace().collect::<Vec<_>>())
            .filter(|r| r[1] == prefix || (r[0].starts_with(prefix) && r[1] == "Guided"))
            .max_by_key(|r| 2 * r[3].parse::<usize>().unwrap() + r[4].parse::<usize>().unwrap())
            .unwrap()[0];
        if !ids.iter().any(|v| v == id) {
            ids.push(id.to_string())
        }
    }
    ids
}
pub(super) fn league(d: &Dirs, threads: usize) {
    const ROUND: usize = 64;
    let all = openings();
    let mut manifest = log(d, "openings", "round line");
    for (i, line) in all.iter().take(QUALIFY + PAIRS + ROUND).enumerate() {
        let stage = if i < QUALIFY {
            "screen"
        } else if i < QUALIFY + PAIRS {
            "ladder"
        } else {
            "league"
        };
        let seq: String = line.iter().map(|m| char::from(b'1' + m)).collect();
        writeln!(manifest, "{stage} {seq}").unwrap()
    }
    let xs = &all[QUALIFY + PAIRS..QUALIFY + PAIRS + ROUND];
    let mut f = log(d, "league", HEADER);
    let ids = finalists(d);
    let players: Vec<_> = ids.iter().map(|id| engine(d, id)).collect();
    for (i, id) in ids.iter().enumerate() {
        for (other, opp) in ids.iter().zip(&players).skip(i + 1) {
            let v = games(&players[i], xs, threads, 244005, None, |x, k, r| {
                opp.act(x, k, r, None)
            });
            write(&mut f, id, &players[i], other, &v)
        }
    }
}
// Match the sequence-weighted population in the earlier retention reports.
pub(super) fn confirm(d: &Dirs, threads: usize, stage: &str) {
    let all = knotrail_zero::arena::shuffled_openings(&C4, 4, 244006);
    assert_eq!(all.len(), 2401);
    let mut f = log(d, stage, HEADER);
    let primary = [
        "confirmed-3",
        "pooled-3",
        "frame-3",
        "joint-mirror",
        "joint-prove",
        "arena-2-10",
        "ema-6-101",
    ];
    for id in finalists(d) {
        if primary.contains(&id.as_str()) != (stage == "confirm") {
            continue;
        }
        let e = engine(d, &id);
        for key in 244007..=244009 {
            let opp = Player::rollout(100);
            let v = contest(&e, &all, threads, key, None, |x, r| opp.choose(&C4, &x, r));
            write(&mut f, &id, &e, &key.to_string(), &v)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reflection_averages_both_uncompiled_scores() {
        let d = Dirs {
            work: String::new(),
            out: "results/tournament".into(),
        };
        let mut m = crate::args::load_mind(&format!("{}/players/ema-6-101.model", d.out));
        m.policy = Policy::from_text(
            &fs::read_to_string("results/retention/models/3-confirmed.policy").unwrap(),
        )
        .unwrap();
        let base = m.clone();
        reflected(&mut m);
        let policy = m.policy.compile(&C4);
        let value = m.model.compile(&C4);
        for line in openings().iter().step_by(37) {
            let x = start(line);
            let y = reflect(x);
            let want = (base.model.raw(&C4, &x) + base.model.raw(&C4, &y)) * 0.5;
            assert!((value.raw(&x) - want).abs() < 1e-10);
            for &a in C4.moves(&x).as_slice() {
                let avg = (base.policy.raw(&C4, &x, a) + base.policy.raw(&C4, &y, 6 - a)) * 0.5;
                assert!((policy.raw(&x, C4.landing(&x, a)) - avg).abs() < 1e-10);
            }
        }
    }
    #[test]
    fn colour_order_and_thread_count() {
        let e = Engine::Classic(Player::rollout(30), false);
        let xs = openings();
        let xs = &xs[..8];
        let f = |n| {
            contest(&e, xs, n, 243099, None, |x, r| {
                Player::Random.choose(&C4, &x, r)
            })
        };
        let a = f(1);
        let b = f(3);
        assert_eq!(a.pairs, b.pairs);
        assert_eq!(a.calls, b.calls);
        assert_eq!(a.points.iter().sum::<usize>(), 16);
        let mut tally = [0; 3];
        for p in a.pairs {
            tally[2 - (p / 3) as usize] += 1;
            tally[2 - (p % 3) as usize] += 1;
        }
        assert_eq!(a.points, tally);
    }
}
pub(super) mod championship;
