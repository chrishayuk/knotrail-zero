use crate::{
    board,
    fit::Row,
    miner::cells,
    observe::{Layout, View},
};
use knotrail_zero::{arena::cpu, game::State};
use std::{
    fs,
    io::{self, BufRead},
    path::Path,
};

const MAGIC: &str = "ZeroRelationsDiagnostic1";
pub fn record(path: &str, kind: &str, patterns: &[u64], model: &[Row]) {
    let mut bytes = format!("{MAGIC} {kind} {} {}\n", patterns.len(), model.len()).into_bytes();
    for m in patterns {
        bytes.extend(m.to_le_bytes());
    }
    for t in model {
        if t.tree {
            assert_eq!(t.refs.len(), 3 * (t.leaf.len() - 1));
            bytes.push(0);
            bytes.extend((t.leaf.len() as u16).to_le_bytes());
        } else {
            bytes.push(t.refs.len() as u8);
        }
        for &r in &t.refs {
            bytes.extend((r as u16).to_le_bytes());
        }
        for &v in &t.leaf {
            assert!(v.is_finite());
            bytes.extend(v.to_le_bytes());
        }
    }
    write(path, &bytes);
}
pub fn write(path: &str, bytes: &[u8]) {
    let dir = Path::new(path).parent().unwrap().canonicalize().unwrap();
    assert!(dir.starts_with(Path::new("work/represent2").canonicalize().unwrap()));
    if let Ok(old) = fs::read(path) {
        assert!(old == bytes, "attempt to overwrite {path}");
    } else {
        fs::write(path, bytes).unwrap();
    }
}
pub fn decode(bytes: &[u8]) -> (Layout, Vec<Row>) {
    let e = bytes.iter().position(|&c| c == b'\n').unwrap();
    let info = std::str::from_utf8(&bytes[..e])
        .unwrap()
        .split_whitespace()
        .collect::<Vec<_>>();
    assert_eq!(info[0], MAGIC);
    let mut rest = &bytes[e + 1..];
    let mut pop = |k| {
        let (a, b) = rest.split_at(k);
        rest = b;
        a
    };
    let shapes = (0..info[2].parse::<usize>().unwrap())
        .map(|_| u64::from_le_bytes(pop(8).try_into().unwrap()))
        .collect::<Vec<_>>();
    let layout = Layout::new(info[1], &shapes);
    let mut rows = vec![];
    for _ in 0..info[3].parse::<usize>().unwrap() {
        let n = pop(1)[0];
        let leaves = if n == 0 {
            u16::from_le_bytes(pop(2).try_into().unwrap()) as usize
        } else {
            1 << (2 * n)
        };
        let width = if n == 0 { 3 * (leaves - 1) } else { n as usize };
        let refs = (0..width)
            .map(|_| u16::from_le_bytes(pop(2).try_into().unwrap()) as usize)
            .collect();
        let leaf = (0..leaves)
            .map(|_| f32::from_le_bytes(pop(4).try_into().unwrap()))
            .collect();
        rows.push(Row {
            refs,
            leaf,
            tree: n == 0,
        });
    }
    assert!(rest.is_empty());
    (layout, rows)
}
pub struct Player {
    pub layout: Layout,
    pub model: Vec<Row>,
    pub view: View,
    pub used: Vec<usize>,
    pub values: Vec<u8>,
    pub mirror: Vec<u8>,
    symmetric: bool,
}
impl Player {
    pub fn open(file: &str) -> Self {
        let (layout, model) = decode(&fs::read(file).unwrap());
        let view = layout.view();
        let mut used: Vec<_> = model.iter().flat_map(Row::ids).collect();
        if layout.duel {
            for id in &mut used {
                *id %= layout.fields.len();
            }
        }
        used.sort_unstable();
        used.dedup();
        let values = vec![0; layout.fields.len()];
        let reflect = |m| {
            cells(m)
                .map(|i| 1u64 << (i / 8 * 8 + 6 - i % 8))
                .sum::<u64>()
        };
        let symmetric = layout
            .edges
            .iter()
            .all(|&(m, f)| layout.edges.contains(&(reflect(m), f)));
        Self {
            symmetric,
            layout,
            model,
            view,
            used,
            mirror: values.clone(),
            values,
        }
    }
    fn pair_scores(&mut self, s: &State, share: bool, mode: &str) -> [f32; 7] {
        self.layout.observe(s, &mut self.view);
        let n = self.layout.fields.len();
        let mut one = vec![0u8; 7 * n];
        let mut mirror = vec![0u8; 7 * n];
        let actions = cells(self.view.legal).collect::<Vec<_>>();
        for &c in &actions {
            for &id in &self.used {
                let field = self.layout.fields[id];
                one[(c % 8) * n + id] = field.read(&self.view, c);
                if share {
                    mirror[(c % 8) * n + id] = field.mirror().read(&self.view, c);
                }
            }
        }
        let raw = |x: &[u8], i: usize, j: usize| {
            self.model
                .iter()
                .map(|t| {
                    t.leaf[t.index(|r| {
                        if r < n {
                            x[i * n + r]
                        } else {
                            x[j * n + r - n]
                        }
                    })]
                })
                .sum::<f32>()
        };
        let mut scores = [f32::NEG_INFINITY; 7];
        for &a in &actions {
            let i = a % 8;
            let mut worst = f32::INFINITY;
            let mut votes = 0.;
            let mut total = 0.;
            for &b in &actions {
                let j = b % 8;
                if i == j {
                    continue;
                }
                let mut edge = raw(&one, i, j) - raw(&one, j, i);
                if share {
                    edge = 0.5 * (edge + (raw(&mirror, i, j) - raw(&mirror, j, i)));
                }
                worst = worst.min(edge);
                if edge > 0. {
                    votes += 1.;
                }
                total += edge;
            }
            scores[i] = if actions.len() == 1 {
                0.
            } else {
                match mode {
                    "worst" => worst,
                    "votes" => votes + 0.25 * total.tanh(),
                    _ => total,
                }
            };
        }
        scores
    }
    pub fn predict(&mut self, s: &State, mode: &str) -> [f32; 7] {
        if self.layout.duel {
            return self.pair_scores(s, mode != "single", mode);
        }
        self.scores(s, mode == "share")
    }
    pub fn scores(&mut self, s: &State, share: bool) -> [f32; 7] {
        // Randomised edges break the symmetry of the incidence graph itself.
        if share && !self.symmetric {
            let mirror = |m| {
                cells(m)
                    .map(|i| 1u64 << (i / 8 * 8 + 6 - i % 8))
                    .sum::<u64>()
            };
            let a = self.scores(s, false);
            let b = self.scores(
                &State {
                    mine: mirror(s.mine),
                    theirs: mirror(s.theirs),
                },
                false,
            );
            return std::array::from_fn(|j| (a[j] + b[6 - j]) * 0.5);
        }
        let mut scores = [f32::NEG_INFINITY; 7];
        self.layout.observe(s, &mut self.view);
        for c in cells(self.view.legal) {
            for &id in &self.used {
                self.values[id] = self.layout.fields[id].read(&self.view, c);
                if share {
                    self.mirror[id] = self.layout.fields[id].mirror().read(&self.view, c);
                }
            }
            let sum = |x: &[u8]| {
                self.model
                    .iter()
                    .map(|t| t.leaf[t.index(|r| x[r])])
                    .sum::<f32>()
            };
            let a = sum(&self.values);
            scores[c % 8] = if share {
                (a + sum(&self.mirror)) * 0.5
            } else {
                a
            };
        }
        scores
    }
}
pub fn choose(z: [f32; 7]) -> u8 {
    let mut best = 0;
    for j in 1..7 {
        if z[j] > z[best] {
            best = j;
        }
    }
    assert!(z[best].is_finite());
    best as u8
}

pub fn serve(mode: &str, mut predict: impl FnMut(&State) -> [f32; 7]) {
    let input = io::stdin().lock().lines().map(|s| board(&s.unwrap()));
    if mode == "cost" {
        let boards: Vec<_> = input.collect();
        for _ in 0..5 {
            let t = cpu();
            for s in &boards {
                std::hint::black_box(choose(predict(s)));
            }
            println!("{}", 1e6 * (cpu() - t) / boards.len() as f64);
        }
    } else {
        for s in input {
            let z = predict(&s);
            match mode {
                "play" => println!("{}", choose(z)),
                "scores" => println!(
                    "{} {} {} {} {} {} {}",
                    z[0], z[1], z[2], z[3], z[4], z[5], z[6]
                ),
                _ => panic!("unknown mode"),
            }
        }
    }
}
