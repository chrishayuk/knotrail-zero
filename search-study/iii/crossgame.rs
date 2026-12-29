//! Experiment driver. Training uses only existing Zero modules.
#![allow(dead_code)]
mod arena;
mod dump;
mod game;
mod mcts;
mod model;
mod par;
mod policy;
mod probes;
mod replication;
mod rng;
mod selfplay;
mod teach;
use game::{State, ENV};
use policy::{CompiledPolicy, Policy};
use rng::Rng;
use selfplay::{Past, Play, Side};
use std::collections::HashSet;
use std::fs;
fn budget() -> u32 {
    std::env::args().nth(2).map_or(64, |n| n.parse().unwrap())
}
fn directory() -> String {
    let root = "search-study/iii/records/transfer";
    if budget() == 64 {
        root.to_string()
    } else {
        format!("{root}/s{}", budget())
    }
}
fn save(name: &str, text: String) {
    let path = format!("{}/{name}", directory());
    if let Ok(old) = fs::read_to_string(&path) {
        assert_eq!(old, text)
    } else {
        fs::write(path, text).unwrap()
    }
}
fn fit(seed: u64) {
    let cfg = Play {
        games: 384,
        sims: budget(),
        warm: 12,
        wander: 0.05,
        threads: 1,
        prove: false,
        noise: None,
    };
    let raw = selfplay::self_play(
        &ENV,
        Side {
            kind: arena::Kind::Rollout,
            model: None,
            policy: None,
        },
        Past::NONE,
        &[],
        &cfg,
        seed,
        0,
    );
    let mut train = Vec::new();
    let mut valid = Vec::new();
    let mut exposures = String::new();
    for x in raw {
        if ENV.ply(&x.s) == 16 {
            exposures += &format!("{} {}\n", x.s.mine, x.s.theirs)
        }
        let n = ENV.moves(&x.s).n as usize;
        if n < 2 {
            continue;
        }
        let total: u32 = x.visits.iter().sum();
        assert_eq!(total, cfg.sims - 1);
        let lesson = teach::Lesson {
            s: x.s,
            share: x.visits[..n]
                .iter()
                .map(|&v| v as f64 / total as f64)
                .collect(),
        };
        if x.game < 320 {
            train.push(lesson)
        } else {
            valid.push(lesson)
        }
    }
    let cfg = teach::Cfg::new(1);
    let (learner, progress) =
        teach::revise(&ENV, &Policy::default(), &train, &valid, &cfg, 1, seed);
    let mut summary = String::from("seed,training,validation,terms,heldout_kl\n");
    for step in progress {
        summary += &format!(
            "{seed},{},{},{},{}\n",
            train.len(),
            valid.len(),
            step.terms,
            step.held_out
        )
    }
    println!("{}", summary);
    save(&format!("{seed}.csv"), summary);
    save(&format!("{seed}.policy"), learner.to_text());
    if std::env::args().nth(1).as_deref() == Some("refit") {
        save(&format!("{seed}.exposures"), exposures);
        for other in [421023, 421082] {
            if seed == other {
                continue;
            }
            let (revised, steps) =
                teach::revise(&ENV, &Policy::default(), &train, &valid, &cfg, 1, other);
            let mut trace =
                String::from("experience,learner,training,validation,terms,heldout_kl\n");
            for step in steps {
                trace += &format!(
                    "{seed},{other},{},{},{},{}\n",
                    train.len(),
                    valid.len(),
                    step.terms,
                    step.held_out
                )
            }
            let name = refit_name(seed, other);
            save(&format!("{name}.csv"), trace);
            save(&format!("{name}.policy"), revised.to_text());
        }
        return;
    }
    if seed >= 421081 {
        save(&format!("{seed}.exposures"), exposures);
    }
}
fn direct(p: &CompiledPolicy, s: &State) -> u8 {
    let moves = ENV.moves(s);
    if moves.n == 1 {
        return moves.m[0];
    }
    let mut best = (moves.m[0], f64::NEG_INFINITY);
    for &a in moves.as_slice() {
        let v = p.raw(s, ENV.landing(s, a));
        if v > best.1 {
            best = (a, v)
        }
    }
    best.0
}
fn starts() -> Vec<(State, String)> {
    let mut rng = Rng::new(421029);
    let mut seen = HashSet::new();
    let mut result = vec![];
    while result.len() < 128 {
        let mut line = String::new();
        let mut s = ENV.start();
        for _ in 0..8 {
            let m = ENV.moves(&s);
            if m.n == 0 {
                break;
            }
            let a = m.m[rng.below(m.n as usize)];
            line += &format!("{a:02x}");
            s = ENV.play(&s, a);
        }
        if ENV.ply(&s) == 8 && ENV.outcome(&s).is_none() && seen.insert(s) {
            result.push((s, line))
        }
    }
    result
}
fn play(p: &CompiledPolicy, mut s: State, seat: usize, opp: i32, mut rng: Rng) -> (i32, String) {
    let mut line = String::new();
    let mut side = 0;
    loop {
        if let Some(z) = ENV.outcome(&s) {
            return (1 + if seat == side { z as i32 } else { -(z as i32) }, line);
        }
        let moves = ENV.moves(&s);
        let a = if seat == side {
            direct(p, &s)
        } else if opp < 0 {
            moves.m[0]
        } else if opp == 0 {
            moves.m[rng.below(moves.n as usize)]
        } else {
            let mut t = mcts::Search::new(
                ENV,
                s,
                mcts::Leaf::Rollout,
                mcts::Config::new(opp as u32),
                Rng(rng.draw()),
            );
            t.run();
            t.best().0
        };
        line += &format!("{a:02x}");
        s = ENV.play(&s, a);
        side ^= 1;
    }
}
fn refit_name(seed: u64, other: u64) -> String {
    if seed == other {
        seed.to_string()
    } else if [421023, 421082].contains(&seed) {
        format!("refit-{seed}")
    } else {
        format!("refit-{seed}-{other}")
    }
}
fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("refit") => {
            assert_eq!(budget(), 1024);
            return fit(std::env::args().nth(3).unwrap().parse().unwrap());
        }
        Some("generalise") => {
            assert_eq!(budget(), 1024);
            let mut players = Vec::new();
            for exp in (421021..=421023).chain(421081..=421083) {
                for other in [421023, 421082] {
                    let path = format!("{}/{}.policy", directory(), refit_name(exp, other));
                    players.push(
                        Policy::from_text(&fs::read_to_string(path).unwrap())
                            .unwrap()
                            .compile(&ENV),
                    )
                }
            }
            return probes::dispatch(players);
        }
        Some("exchange") => {
            assert_eq!(budget(), 1024);
            return probes::dispatch(
                [421023, 421082]
                    .into_iter()
                    .map(|seed| {
                        let data =
                            fs::read_to_string(format!("{}/refit-{seed}.policy", directory()))
                                .unwrap();
                        Policy::from_text(&data).unwrap().compile(&ENV)
                    })
                    .collect(),
            );
        }
        Some("remove") => return probes::removal(),
        Some("cross") => return probes::crossed(),
        Some("confirm") => return replication::run(),
        Some("sample") => return probes::sample(),
        Some("ties") => return probes::games(),
        _ => {}
    }
    fs::create_dir_all(directory()).unwrap();
    if std::env::args().nth(1).unwrap() == "fit" {
        for seed in 421021..=421023 {
            fit(seed)
        }
        return;
    }
    for seed in 421021..=421023 {
        let file = fs::read_to_string(format!("{}/{seed}.policy", directory())).unwrap();
        let p = Policy::from_text(&file).unwrap().compile(&ENV);
        let mut table = String::from("pair,seat,opponent,score_twice,line\n");
        for (k, (s, opening)) in starts().into_iter().enumerate() {
            for opp in [-1, 0, 10, 30, 100] {
                for seat in [0, 1] {
                    let random = Rng::of(421030, (opp + 1) as u64, (2 * k + seat) as u64);
                    let (z, suffix) = play(&p, s, seat, opp, random);
                    table += &format!("{k},{seat},{opp},{z},{opening}{suffix}\n")
                }
            }
        }
        save(&format!("{seed}-games.csv"), table);
    }
}
