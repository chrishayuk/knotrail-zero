//! Compact, search-free consumer interpreter and separate opponent.
#![allow(dead_code)]
mod dump;
mod game;
mod mcts;
mod model;
mod observer;
mod pairs;
mod policy;
mod relations;
mod rng;
use game::{State, ENV};
use policy::{CompiledPolicy, Policy};
use rng::Rng;
use std::collections::HashMap;
use std::fs;
const SCALE: f64 = 1_000_000.;
#[derive(Clone)]
struct Player {
    kind: usize,
    terms: Vec<[i32; 6]>,
}
struct Run {
    parent: CompiledPolicy,
    learned: Vec<Vec<(usize, usize)>>,
    historical: observer::Historical,
    variants: Vec<Player>,
    extra: Vec<Option<relations::Rules>>,
}
impl Run {
    fn marks(&self, s: State, kind: usize) -> u64 {
        if kind >= 60 {
            let idx = (kind - 60).min(3);
            let start = match kind {
                60 | 67 => 0,
                61 => pairs::apply(s.mine, s.theirs, 0, &self.learned[0]),
                62 => self.marks(s, 2),
                66 => self.marks(s, 7),
                _ => self.marks(s, 3),
            };
            if let Some(r) = &self.extra[idx] {
                return r.complete(
                    s.mine,
                    s.theirs,
                    start,
                    if kind == 64 { 1 } else { 64 },
                    kind != 65,
                );
            }
            return start;
        }
        if kind == 0 || kind == 1 || kind == 8 || kind == 11 {
            return 0;
        }
        if kind == 4 {
            return self.historical.predict(s.mine, s.theirs);
        }
        let mut known = 0;
        for i in 0..8 {
            if (i == 5 && kind == 7)
                || (kind == 40 + i)
                || ((30..=38).contains(&kind) && i >= kind - 30)
            {
                continue;
            }
            let j = if kind == 2 || kind == 9 { i.min(1) } else { i };
            known = pairs::apply(s.mine, s.theirs, known, &self.learned[j]);
        }
        known
    }
    fn scores(&self, s: State, variant: &Player) -> (u64, Vec<i32>) {
        let mask = self.marks(s, variant.kind);
        let legal = ENV.moves(&s);
        let mut scores = vec![];
        for &p in legal.as_slice() {
            assert!(p < 64);
            let mut z = (SCALE * self.parent.raw(&s, 1 << p)).round() as i32;
            if !variant.terms.is_empty() {
                let row = observer::probe(p as usize, s.mine, s.theirs, mask, variant.kind == 1);
                let mut f = [0i32; 256];
                for &[id, a, b, g, _, w] in &variant.terms {
                    let fired = match g {
                        -1 => true,
                        t if t < 0 => {
                            let j = (-2 - t) as usize;
                            observer::count(&row, j, j) > 0
                        }
                        t => variant.kind != 10 && f[t as usize] > 0,
                    };
                    let v = if fired {
                        observer::count(&row, a as usize, b as usize)
                    } else {
                        0
                    };
                    f[id as usize] = v;
                    z += v * w;
                }
            }
            scores.push(z);
        }
        (mask, scores)
    }
    fn best(&self, s: State, variant: &Player) -> u8 {
        let mv = ENV.moves(&s);
        if mv.as_slice().len() == 1 {
            return mv.as_slice()[0];
        }
        let (_, scores) = self.scores(s, variant);
        let i = (0..scores.len())
            .max_by_key(|&i| (scores[i], std::cmp::Reverse(i)))
            .unwrap();
        mv.as_slice()[i]
    }
    fn open(k: usize, base: &str) -> Self {
        let path = format!("work/consume/{base}-{k}.txt");
        let mut lines = fs::read_to_string(path)
            .unwrap()
            .lines()
            .map(|s| {
                s.split_whitespace()
                    .map(|x| x.parse::<i32>().unwrap())
                    .collect::<Vec<_>>()
            })
            .collect::<Vec<_>>()
            .into_iter();
        let learned = (0..8)
            .map(|_| {
                let v = lines.next().unwrap();
                pairs::orbit(v[0] as usize, v[1] as usize)
            })
            .collect();
        let mut variants = vec![];
        while let Some(h) = lines.next() {
            let mut terms = Vec::<[i32; 6]>::new();
            for j in 0..h[1] as usize {
                let term: [i32; 6] = lines.next().unwrap().try_into().unwrap();
                if term[3] >= 0 {
                    assert!(term[3] < j as i32);
                    assert_eq!(term[4], terms[term[3] as usize][0]);
                }
                terms.push(term);
            }
            for (i, q) in terms.iter_mut().enumerate() {
                q[0] = i as i32;
            }
            variants.push(Player {
                kind: h[0] as usize,
                terms,
            });
        }
        let parent = entry(k % 3);
        let historical = observer::Historical::read(&fs::read("work/consume/legacy.bin").unwrap());
        let mut extra = vec![];
        if variants.iter().any(|p| p.kind >= 60) {
            let source = fs::read_to_string(format!("work/consume/catalog-{k}.txt")).unwrap();
            let mut numbers = source.split_whitespace().map(|t| t.parse::<i32>().unwrap());
            for _ in 0..4 {
                let n = numbers.next().unwrap();
                extra.push((n > 0).then(|| {
                    relations::Rules::new(
                        (0..n)
                            .map(|_| std::array::from_fn(|_| numbers.next().unwrap()))
                            .collect(),
                    )
                }));
            }
            assert_eq!(numbers.next(), None);
        }
        Self {
            extra,
            parent,
            learned,
            historical,
            variants,
        }
    }
}
fn uct(s: State, seed: u64, t: u64, n: u32) -> u8 {
    let mut search = mcts::Search::new(
        ENV,
        s,
        mcts::Leaf::Rollout,
        mcts::Config::new(n),
        Rng::of(677403, seed, t),
    );
    search.run();
    search.best().0
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let k = args[2].parse().unwrap();
    let run = Run::open(k, &args[3]);
    for line in std::io::stdin().lines() {
        let v: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let s = State {
            mine: v[0],
            theirs: v[1],
        };
        match args[1].as_str() {
            "match" => {
                let mut memo = HashMap::new();
                for player in &run.variants {
                    let mut b = s;
                    let mut t = 0;
                    let mut moves = String::new();
                    while ENV.outcome(&b).is_none() {
                        let m = if t % 2 == v[2] {
                            run.best(b, player)
                        } else {
                            *memo
                                .entry((t, b.mine, b.theirs))
                                .or_insert_with(|| uct(b, v[3], t, v[4] as u32))
                        };
                        moves.push_str(&format!("{m:02x}"));
                        b = ENV.play(&b, m);
                        t += 1;
                        assert!(t < 128);
                    }
                    print!("{moves} ");
                }
                println!()
            }
            "details" => {
                for player in &run.variants {
                    let (m, z) = run.scores(s, player);
                    print!("{m} ");
                    for c in z {
                        print!("{c} ");
                    }
                }
                println!()
            }
            "cost" => {
                for p in &run.variants {
                    let t = std::time::Instant::now();
                    for _ in 0..v[2] {
                        std::hint::black_box(run.best(std::hint::black_box(s), p));
                    }
                    print!("{} ", t.elapsed().as_nanos());
                }
                println!()
            }
            _ => {
                for p in &run.variants {
                    print!("{} ", run.best(s, p));
                }
                println!()
            }
        }
    }
}
