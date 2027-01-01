// Held apart from acquisition. Compile equal activations and score prefixes once.
// There is no way for the graph learner to read this binary's assessments.
#![allow(dead_code)]
mod dump;
mod game;
mod mcts;
mod model;
mod observer;
mod policy;
mod relations;
mod rng;
use game::{State, ENV};
use policy::{CompiledPolicy, Policy};
use rng::Rng;
use std::{collections::HashMap, fs};
struct Panel {
    base: CompiledPolicy,
    rules: relations::Rules,
    atoms: Vec<(usize, usize, usize)>,
    sums: Vec<(usize, usize, i32)>,
    outputs: Vec<usize>,
}
impl Panel {
    fn load(file: &str) -> Self {
        let text = fs::read_to_string(file).unwrap();
        let mut v = text.split_whitespace().map(|s| s.parse::<i32>().unwrap());
        let k = v.next().unwrap();
        let base = Policy::from_text(
            &fs::read_to_string(format!("search-study/iv/results/{}/4-1.policy", 671104 + k))
                .unwrap(),
        )
        .unwrap()
        .compile(&ENV);
        let rules = relations::Rules::new(
            (0..8)
                .map(|_| std::array::from_fn(|_| v.next().unwrap()))
                .collect(),
        );
        let mut atoms = vec![];
        let mut sums = vec![];
        let mut outputs = vec![];
        let mut known = HashMap::new();
        let mut seen = HashMap::new();
        while let Some(n) = v.next() {
            let mut ids = vec![];
            let mut acc = 0;
            for _ in 0..n {
                let [a, b, g, w]: [i32; 4] = std::array::from_fn(|_| v.next().unwrap());
                let pred = if g < 0 {
                    assert_eq!(g, -1);
                    0
                } else {
                    ids[g as usize]
                };
                let key = (a as usize, b as usize, pred);
                let act = *known.entry(key).or_insert_with(|| {
                    atoms.push(key);
                    atoms.len()
                });
                ids.push(act);
                let sum = (acc, act, w);
                acc = *seen.entry(sum).or_insert_with(|| {
                    sums.push(sum);
                    sums.len()
                });
            }
            outputs.push(acc)
        }
        Self {
            base,
            rules,
            atoms,
            sums,
            outputs,
        }
    }
    fn marked(&self, s: State) -> u64 {
        self.rules.complete(s.mine, s.theirs, 0, 64, true)
    }
    fn scores(&self, s: State, mask: u64, m: u8, buf: &mut Vec<i32>) {
        let row = observer::probe(m.into(), s.mine, s.theirs, mask, false);
        let mut active = vec![1];
        for &(a, b, g) in &self.atoms {
            active.push(if active[g] == 0 {
                0
            } else {
                observer::count(&row, a, b)
            })
        }
        let mut totals = vec![(self.base.raw(&s, 1 << m) * 1e6).round() as i32];
        for &(last, i, w) in &self.sums {
            totals.push(totals[last] + w * active[i])
        }
        buf.extend(self.outputs.iter().map(|&i| totals[i]))
    }
    fn choices(&self, s: State) -> Vec<u8> {
        let n = self.outputs.len();
        let ms = ENV.moves(&s);
        if ms.as_slice().len() == 1 {
            return vec![ms.as_slice()[0]; n];
        }
        let mask = self.marked(s);
        let mut scratch = vec![];
        let mut best = vec![i32::MIN; n];
        let mut answer = vec![64; n];
        for &m in ms.as_slice() {
            scratch.clear();
            self.scores(s, mask, m, &mut scratch);
            for i in 0..n {
                if scratch[i] > best[i] {
                    best[i] = scratch[i];
                    answer[i] = m
                }
            }
        }
        answer
    }
    fn force(&self, s: State, memo: &mut HashMap<State, Vec<i8>>) -> Vec<i8> {
        if let Some(z) = memo.get(&s) {
            return z.clone();
        }
        let n = self.outputs.len();
        if let Some(z) = ENV.outcome(&s) {
            return vec![z as i8; n];
        }
        let choices = self.choices(s);
        let mut result = vec![-2; n];
        for &m in ENV.moves(&s).as_slice() {
            if !choices.contains(&m) {
                continue;
            }
            let t = ENV.play(&s, m);
            if let Some(z) = ENV.outcome(&t) {
                for j in 0..n {
                    if choices[j] == m {
                        result[j] = -z as i8
                    }
                }
            } else {
                let mut worst = vec![1; n];
                for &u in ENV.moves(&t).as_slice() {
                    let later = self.force(ENV.play(&t, u), memo);
                    for j in 0..n {
                        worst[j] = worst[j].min(later[j])
                    }
                }
                for j in 0..n {
                    if choices[j] == m {
                        result[j] = worst[j]
                    }
                }
            }
        }
        assert!(result.iter().all(|&s| s >= -1));
        memo.insert(s, result.clone());
        result
    }
}
fn solved(s: State) -> i8 {
    if let Some(w) = ENV.outcome(&s) {
        return w as i8;
    }
    ENV.moves(&s)
        .as_slice()
        .iter()
        .map(|&m| -solved(ENV.play(&s, m)))
        .max()
        .unwrap()
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let panel = Panel::load(&args[2]);
    let mut calls = 0usize;
    let mut differs = [0usize; 1056];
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
            "prove" => {
                assert_eq!((s.mine | s.theirs).count_ones(), 58);
                let exact = ENV
                    .moves(&s)
                    .as_slice()
                    .iter()
                    .map(|&m| format!("{} {}", m, -solved(ENV.play(&s, m))))
                    .collect::<Vec<_>>();
                let force = panel.force(s, &mut HashMap::new());
                print!("{} |", exact.join(" "));
                for (m, z) in panel.choices(s).iter().zip(force) {
                    print!(" {m} {z}")
                }
                println!()
            }
            "match" => {
                let mut opponent = HashMap::new();
                let mut own = HashMap::new();
                for i in 0..panel.outputs.len() {
                    let mut b = s;
                    let mut t = 0;
                    while ENV.outcome(&b).is_none() {
                        let m = if t % 2 == v[2] {
                            own.entry(b).or_insert_with(|| panel.choices(b))[i]
                        } else {
                            *opponent.entry((t, b)).or_insert_with(|| {
                                calls += 1;
                                let mut search = mcts::Search::new(
                                    ENV,
                                    b,
                                    mcts::Leaf::Rollout,
                                    mcts::Config::new(100),
                                    Rng::of(677403, v[3], t),
                                );
                                search.run();
                                search.best().0
                            })
                        };
                        print!("{m:02x}");
                        b = ENV.play(&b, m);
                        t += 1;
                        assert!(t <= 121)
                    }
                    print!(" ")
                }
                println!()
            }
            "varies" => {
                let mask = panel.marked(s);
                let features = ENV
                    .moves(&s)
                    .as_slice()
                    .iter()
                    .map(|&m| observer::probe(m.into(), s.mine, s.theirs, mask, false))
                    .collect::<Vec<_>>();
                let mut j = 0;
                for l in 0..48 {
                    for r in std::iter::once(l).chain((l / 6 + 1) * 6..48) {
                        let head = observer::count(&features[0], l, r);
                        differs[j] += usize::from(
                            features[1..]
                                .iter()
                                .any(|x| observer::count(x, l, r) != head),
                        );
                        j += 1;
                    }
                }
                assert_eq!(j, 1056)
            }
            "scores" => {
                let mask = panel.marked(s);
                let mut scores = vec![];
                print!("{mask}");
                for &m in ENV.moves(&s).as_slice() {
                    panel.scores(s, mask, m, &mut scores)
                }
                for z in scores {
                    print!(" {z}")
                }
                println!()
            }
            _ => panic!(),
        }
    }
    if args[1] == "varies" {
        for v in differs {
            print!("{v} ")
        }
        println!()
    }
    eprintln!("opponent_calls {calls}")
}
