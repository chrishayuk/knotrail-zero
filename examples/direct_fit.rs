//! Offline policy distillation. Inputs are frozen Direct and Zero's own self-play.
use knotrail_zero::{
    game::{State, C4},
    mind::Mind,
    rng::Rng,
    teach::{self, Cfg, Lesson},
};
use std::{collections::HashSet, fs};

struct Case {
    game: usize,
    s: State,
    back: State,
    low: Vec<f64>,
    high: Vec<f64>,
    best: u8,
    played: usize,
    z: f64,
    alternatives: Vec<(usize, f64)>,
}
fn state(line: &str, mirror: bool) -> State {
    line.bytes().fold(C4.start(), |s, b| {
        let c = b - b'0';
        C4.play(&s, if mirror { 6 - c } else { c })
    })
}
fn parse(line: &str) -> Case {
    let mut words = line.split_whitespace();
    let game = words.next().unwrap().parse().unwrap();
    let prefix = words.next().unwrap();
    let (s, back) = (state(prefix, false), state(prefix, true));
    let moves = C4.moves(&s);
    let cols = moves.as_slice();
    let index = |c: u8| cols.iter().position(|&a| a == c).unwrap();
    let mut read = |total: f64| {
        let best = words.next().unwrap().parse::<u8>().unwrap();
        let mut counts: Vec<f64> = (0..cols.len())
            .map(|_| words.next().unwrap().parse().unwrap())
            .collect();
        assert_eq!(counts.iter().sum::<f64>(), total);
        assert!(counts.iter().all(|v| *v <= counts[index(best)]));
        for n in &mut counts {
            *n /= total;
        }
        (best, counts)
    };
    let (_, low) = read(99.);
    let (best, high) = read(511.);
    let alternatives = (0..cols.len().min(2))
        .map(|_| {
            let future = words.next().unwrap();
            let mut next = s;
            for c in future.bytes() {
                assert!(C4.outcome(&next).is_none());
                assert!(C4.moves(&next).as_slice().contains(&(c - b'0')));
                next = C4.play(&next, c - b'0');
            }
            let q = words.next().unwrap().parse::<f64>().unwrap();
            assert!(q.abs() <= 1.);
            if let Some(z) = C4.outcome(&next) {
                assert_eq!(
                    q,
                    if future.len().is_multiple_of(2) {
                        z
                    } else {
                        -z
                    }
                );
            } else {
                assert_eq!(future.len(), 4);
            }
            (index(future.as_bytes()[0] - b'0'), q)
        })
        .collect();
    let played = index(words.next().unwrap().parse().unwrap());
    let z = words.next().unwrap().parse().unwrap();
    assert!(words.next().is_none());
    Case {
        game,
        s,
        back,
        low,
        high,
        best,
        played,
        z,
        alternatives,
    }
}
fn delta(c: &Case) -> f64 {
    if let [(_, a), (_, b)] = c.alternatives.as_slice() {
        a - b
    } else {
        0.
    }
}
fn target(c: &Case, arm: &str, noise: f64) -> Vec<f64> {
    if arm == "short" {
        return c.low.clone();
    }
    let mut y = c.high.clone();
    if arm == "final" {
        y[c.played] *= c.z.exp();
        let sum = y.iter().sum::<f64>();
        for p in &mut y {
            *p /= sum;
        }
    } else if arm != "visits" && c.alternatives.len() == 2 {
        let (a, b) = (c.alternatives[0].0, c.alternatives[1].0);
        let d = if arm == "shuffle" { noise } else { delta(c) };
        let total = y[a] + y[b];
        let x = y[a] * d.exp();
        y[a] = total * x / (x + y[b]);
        y[b] = total - y[a];
    }
    assert!((y.iter().sum::<f64>() - 1.).abs() < 1e-9);
    y
}
fn shuffle<T>(items: &mut [T], seed: u64) {
    let mut rng = Rng::new(seed);
    for i in (1..items.len()).rev() {
        items.swap(i, rng.below(i + 1));
    }
}
fn main() {
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let rows = |id| fs::read_to_string(format!("work/zero-iii/path-{id}.txt")).unwrap();
    let mut seen = HashSet::new();
    for id in 301001..=301003 {
        for row in rows(id).lines() {
            let mut f = row.split_whitespace();
            if f.next().unwrap() == "1024" {
                break;
            }
            let prefix = f.next().unwrap();
            seen.insert(state(prefix, false).min(state(prefix, true)));
        }
    }
    let mut test = vec![];
    let mut train = vec![];
    for sample in rows(seed).lines().map(parse) {
        if sample.game < 1024 {
            train.push(sample);
        } else if seen.insert(sample.s.min(sample.back)) {
            test.push(sample);
        }
    }
    let teacher: Vec<_> = test.iter().map(|c| c.best).collect();
    let parent = Mind::from_text(include_str!("../results/championship/direct.model")).unwrap();
    let save = |name: &str, m: &Mind| {
        let pol = m.policy.compile(&C4);
        let choices: Vec<_> = test
            .iter()
            .map(|c| {
                let moves = C4.moves(&c.s);
                let raw: Vec<_> = moves
                    .as_slice()
                    .iter()
                    .map(|&a| pol.raw(&c.s, C4.landing(&c.s, a)))
                    .collect();
                moves.as_slice()[teach::first(&raw)]
            })
            .collect();
        let hits = choices.iter().zip(&teacher).filter(|(a, b)| a == b).count();
        let seq = |cs: &[u8]| cs.iter().map(|x| char::from(b'0' + x)).collect::<String>();
        println!(
            "{seed} {name} {} {hits} {} {} {}",
            pol.terms(),
            test.len(),
            seq(&teacher),
            seq(&choices)
        );
        if name != "parent" {
            fs::write(format!("work/zero-iii/{name}-{seed}.model"), m.to_text()).unwrap();
        }
    };
    save("parent", &parent);
    let mut noise: Vec<_> = train.iter().map(delta).collect();
    shuffle(&mut noise, seed + 1);
    for arm in [
        "short", "visits", "final", "shuffle", "linked", "local", "wide",
    ] {
        let mut lessons = Vec::new();
        for (c, &d) in train.iter().zip(&noise) {
            let mut y = target(c, arm, d);
            lessons.push(Lesson {
                s: c.s,
                share: y.clone(),
            });
            y.reverse();
            lessons.push(Lesson {
                s: c.back,
                share: y,
            });
        }
        let cfg = Cfg {
            reach: if arm == "wide" { 6 } else { 3 },
            grow: 32,
            passes: 2,
            batch: 128,
            rate: 0.009,
            scored: 3072,
            ..Cfg::new(2)
        };
        let mut m = parent.clone();
        for step in 0..4 {
            let stream = seed + step;
            shuffle(&mut lessons, stream);
            if matches!(arm, "local" | "wide") && step > 0 {
                teach::grow_fixed(
                    &C4,
                    &mut m.policy,
                    &lessons,
                    &cfg,
                    100 + step as u32,
                    stream,
                );
            } else {
                teach::fit(&C4, &mut m.policy, &lessons, &cfg, stream);
            }
        }
        save(arm, &m);
        // Reflected references can repeat a template. Preserve every ordered
        // slot and treat newly appended slots as initially zero.
        let mut half = m.clone();
        for (i, t) in half.policy.terms.iter_mut().enumerate() {
            let initial = parent.policy.terms.get(i).map_or(0., |old| {
                assert_eq!(old.template, t.template);
                old.weight
            });
            t.weight = 0.5 * (initial + t.weight);
        }
        save(&format!("{arm}-half"), &half);
    }
}
