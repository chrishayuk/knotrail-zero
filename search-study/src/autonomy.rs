//! Isolated autonomous evidence collection. No external score inputs.
use super::*;
use rng::Rng;
use std::collections::HashSet;
use std::fs;

fn key(s: State) -> State {
    let flip = |x: u64| (0..7).map(|i| ((x >> i) & 0x010101010101) << (6 - i)).sum();
    s.min(State {
        mine: flip(s.mine),
        theirs: flip(s.theirs),
    })
}
fn excluded() -> HashSet<State> {
    fs::read_to_string("work/iii/blocked.txt")
        .unwrap()
        .lines()
        .map(|line| {
            let mut s = State::default();
            for (i, col) in line.split('/').enumerate() {
                for (j, c) in col.bytes().enumerate() {
                    if c == b'A' {
                        s.mine |= 1 << (i + 8 * j)
                    } else {
                        s.theirs |= 1 << (i + 8 * j)
                    }
                }
            }
            if (s.mine | s.theirs).count_ones() % 2 == 1 {
                s = s.turned()
            }
            key(s)
        })
        .collect()
}

fn sample(n: usize) {
    let mut used = excluded();
    let mut actor = Engine::new(Role::Direct);
    for (i, name) in [
        "a", "b", "c", "validate", "fresh", "shift", "clock", "verify", "final",
    ]
    .iter()
    .enumerate()
    {
        let raw = fs::read_to_string(format!("work/iii/{name}.txt")).unwrap();
        let lines: Vec<_> = raw.lines().collect();
        let mut done = 0;
        for attempt in 0..n * 10 {
            if done == n {
                break;
            }
            let mut rng = Rng::of(291227, i as u64, attempt as u64);
            let mut line = lines[attempt % lines.len()].to_owned();
            let mut s = parse(&line).unwrap();
            let shift = *name == "shift";
            let target = if shift {
                10 + rng.below(21)
            } else {
                8 + rng.below(21)
            };
            while line.len() < target && C4.outcome(&s).is_none() {
                let mv = C4.moves(&s);
                let a = if line.len() < if shift { 10 } else { 8 }
                    || rng.below(if shift { 2 } else { 6 }) == 0
                {
                    mv.m[rng.below(mv.n as usize)]
                } else {
                    actor.decide(s, 0, || false).action
                };
                s = C4.play(&s, a);
                line.push(char::from(b'0' + a));
                if line.len() == 8 && excluded_at_eight(&s, &used) {
                    break;
                }
            }
            if line.len() == target && C4.outcome(&s).is_none() && used.insert(key(s)) {
                println!("{name} {line}");
                done += 1;
            }
        }
        assert_eq!(done, n);
    }
}
fn excluded_at_eight(s: &State, used: &HashSet<State>) -> bool {
    used.contains(&key(*s))
}

fn outcome(s: State, a: u8, seed: u64, actor: &mut Engine) -> i32 {
    let mut x = C4.play(&s, a);
    let mut random = Rng::new(seed);
    let mut sign = -1;
    loop {
        if let Some(y) = C4.outcome(&x) {
            return sign * y as i32;
        }
        let mv = C4.moves(&x);
        let b = if seed != 0 && random.below(10) == 0 {
            mv.m[random.below(mv.n as usize)]
        } else {
            actor.decide(x, 0, || false).action
        };
        x = C4.play(&x, b);
        sign = -sign;
    }
}
type Edge = (u8, u32, f64);
fn rank(t: &tree::Search, z: &[f32; 7]) -> Vec<Edge> {
    let mut m = t.moves();
    m.retain(|(a, ..)| z[*a as usize].is_finite());
    m.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| b.2.total_cmp(&a.2)));
    m
}
fn pick(m: &[Edge], d: u8) -> u8 {
    if m[0].1 == 0 {
        d
    } else {
        m[0].0
    }
}
fn prefix(t: &mut tree::Search, z: &zero_iii::Decision, ply: usize) -> ([f64; 18], u8, bool) {
    let mut picks = Vec::new();
    let mut last = [0; 7];
    for n in [10, 30, 100] {
        while t.sims < n {
            t.simulate()
        }
        let r = rank(t, &z.scores);
        picks.push(pick(&r, z.action));
        if n == 30 {
            for (a, k, _) in r {
                last[a as usize] = k
            }
        }
    }
    let r = rank(t, &z.scores);
    let (a, n, q) = r[0];
    let (_, m, u) = r.get(1).copied().unwrap_or((0, 0, -1.));
    let direct = z.action;
    let unstable = picks[0] != picks[1] || picks[1] != picks[2];
    let d = r.iter().find(|x| x.0 == direct).unwrap();
    let mut zz: Vec<_> = r.iter().map(|x| z.scores[x.0 as usize] as f64).collect();
    zz.sort_by(|a, b| b.total_cmp(a));
    let bestq = r
        .iter()
        .filter(|x| x.1 > 0)
        .map(|x| x.2)
        .fold(-1., f64::max);
    let margin = zz[0] - zz.get(1).copied().unwrap_or(-10.);
    (
        [
            ply as f64,
            r.len() as f64,
            n as f64,
            (n - m) as f64,
            q,
            q - u,
            bestq - q,
            (n - last[a as usize]) as f64,
            d.1 as f64,
            d.2 - q,
            zz[0],
            margin,
            zz[0] - z.scores[a as usize] as f64,
            unstable as u8 as f64,
            (picks[1] != picks[2]) as u8 as f64,
            (direct != picks[2]) as u8 as f64,
            q.abs(),
            (q - u).abs(),
        ],
        picks[2],
        unstable,
    )
}
fn traces(mode: u8, repeats: usize) {
    MODE.set(mode);
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let mut actor = Engine::new(Role::Direct);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let s = parse(&line).unwrap();
        let z = actor.decide(s, 0, || false);
        let mut t = tree::Search::new(
            C4,
            s,
            tree::Leaf::Ordered(&v, &p),
            tree::Config::new(1000),
            Rng::new(0),
        );
        let (f, now, _) = prefix(&mut t, &z, line.len());
        let mut acts = vec![z.action, now];
        for n in [198, 199, 1000] {
            while t.sims < n {
                t.simulate()
            }
            acts.push(pick(&rank(&t, &z.scores), z.action));
        }
        let mut values = [None; 7];
        print!("{line}");
        for a in &acts {
            print!(" {a}")
        }
        for a in acts {
            let value = values[a as usize].get_or_insert_with(|| {
                (0..repeats)
                    .map(|rep| {
                        let seed = if rep == 0 {
                            0
                        } else {
                            Rng::of(420011, s.mine ^ s.theirs, rep as u64).draw()
                        };
                        outcome(s, a, seed, &mut actor)
                    })
                    .sum::<i32>()
            });
            print!(" {value}");
        }
        for x in f {
            print!(" {x:.8}")
        }
        println!();
    }
}
#[path = "pool.rs"]
mod pool;
pub(super) fn run(args: &[String]) {
    match args[0].as_str() {
        "pool" => pool::experiment(),
        "sample" => sample(args[1].parse().unwrap()),
        "traces" => traces(args[1].parse().unwrap(), args[2].parse().unwrap()),
        _ => panic!("unknown study"),
    }
}
