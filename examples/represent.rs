//! Privileged teacher sandbox. No competitive model loader or exporter.
use knotrail_zero::{
    game::{State, C4},
    policy::cell_of,
    rng::Rng,
};
use std::{
    fs,
    io::{self, BufRead},
};
const CELLS: usize = 13 * 11;
const OBS: usize = 2 * CELLS;
const SIZE: usize = 256;
const DIR: &str = "work/represent";
type Inputs = [u8; OBS + SIZE];

fn board(s: &str) -> State {
    s.bytes().fold(C4.start(), |b, c| C4.play(&b, c - b'0'))
}
fn xy(i: usize) -> (i32, i32) {
    ((i % 13) as i32 - 6, ((i % CELLS) / 13) as i32 - 5)
}
fn distance(i: usize, j: usize) -> i32 {
    let (x, y) = xy(i);
    let (u, v) = xy(j);
    (x - u).abs().max((y - v).abs())
}
fn observe(s: &State, c: u8, features: &mut Inputs) {
    let (x, y) = cell_of(&C4, C4.landing(s, c));
    for i in 0..CELLS {
        let (dx, dy) = xy(i);
        let at = C4.content(s, x + dx, y + dy);
        features[i] = at.trailing_zeros() as u8;
        features[CELLS + i] =
            u8::from(at == 1 && (y + dy == 0 || C4.content(s, x + dx, y + dy - 1) != 1));
    }
}
fn symbol(x: f32) -> u8 {
    if x < -0.025 {
        0
    } else if x < 0. {
        1
    } else if x <= 0.025 {
        2
    } else {
        3
    }
}

struct Table {
    refs: [usize; 4],
    value: [f32; 256],
}

struct Examples {
    // Feature-major order for scanning candidate inputs on a contiguous sample.
    x: Vec<Vec<u8>>,
    column: Vec<u8>,
    pairs: Vec<(usize, usize, f32)>,
}
impl Examples {
    fn new(limit: usize) -> Self {
        let data = fs::read_to_string(format!("{DIR}/examples.txt")).unwrap();
        let mut rows: Vec<_> = data
            .lines()
            .filter(|r| r.split_once(' ').unwrap().0.parse::<usize>().unwrap() < limit)
            .collect();
        let mut rng = Rng::new(306001);
        for i in (1..rows.len()).rev() {
            rows.swap(i, rng.below(i + 1));
        }
        let mut x = vec![Vec::new(); OBS];
        let mut pairs = Vec::new();
        let mut column = Vec::new();
        let mut feat = [0; OBS + SIZE];
        for line in rows {
            let mut f = line.split_whitespace();
            let s = board(f.nth(1).unwrap());
            let mask = f.next().unwrap().as_bytes();
            let mut a = vec![];
            let mut b = vec![];
            for &c in C4.moves(&s).as_slice() {
                match mask[c as usize] {
                    b'1' => a.push(column.len()),
                    b'0' => b.push(column.len()),
                    _ => panic!(),
                }
                observe(&s, c, &mut feat);
                column.push(c);
                for (v, &z) in x.iter_mut().zip(&feat) {
                    v.push(z);
                }
            }
            assert!(!a.is_empty() && !b.is_empty());
            let w = 1. / (a.len() * b.len()) as f32;
            for i in a {
                for &j in &b {
                    pairs.push((i, j, w));
                }
            }
        }
        Self { x, column, pairs }
    }
}

#[derive(Clone, Copy, Default)]
struct Grad {
    g: f32,
    h: f32,
}
impl Grad {
    fn add(&mut self, other: Self) {
        self.g += other.g;
        self.h += other.h;
    }
    fn gain(self) -> f32 {
        self.g * self.g / (self.h + 1.)
    }
    fn step(self) -> f32 {
        0.3 * self.g / (self.h + 8.)
    }
}

fn select(data: &Examples, g: &[Grad], arm: &str, rng: &mut Rng) -> [usize; 4] {
    let mut refs = [0; 4];
    let n = g.len().min(if arm == "columns" { 32768 } else { 6144 });
    let start = rng.below(g.len() - n + 1);
    let g = &g[start..start + n];
    let mut prefix = vec![0u8; n];
    for level in 0..4 {
        let mut best = f32::NEG_INFINITY;
        for (id, x) in data.x.iter().enumerate() {
            if refs[..level].contains(&id)
                || (arm == "local" && distance(id, CELLS / 2) > 3)
                || (arm == "separated" && level == 1 && distance(id, refs[0]) < 4)
            {
                continue;
            }
            let mut bins = [Grad::default(); 256];
            for ((&base, &z), &grad) in prefix.iter().zip(&x[start..start + n]).zip(g) {
                bins[(base * 4 + z) as usize].add(grad);
            }
            let k = if arm == "additive" {
                4
            } else {
                4 << (2 * level)
            };
            let score = bins[..k].iter().map(|b| b.gain()).sum::<f32>();
            if score > best {
                best = score;
                refs[level] = id;
            }
        }
        assert!(best.is_finite());
        if level < 3 && arm != "additive" {
            for (p, z) in prefix
                .iter_mut()
                .zip(&data.x[refs[level]][start..start + n])
            {
                *p = *p * 4 + z;
            }
        }
    }
    refs
}

fn code(a: [u8; 4]) -> usize {
    a.into_iter().fold(0, |n, c| 4 * n + c as usize)
}
fn train(arm: &str, limit: usize) {
    assert!(matches!(
        arm,
        "additive" | "local" | "whole" | "separated" | "recursive" | "columns"
    ));
    let mut data = Examples::new(limit);
    let mut rng = Rng::new(306002);
    let n = data.column.len();
    let mut scores = vec![0f32; n];
    let mut g = vec![Grad::default(); n];
    let mut index = vec![0u8; n];
    let mut bytes = vec![];
    for round in 0..SIZE {
        g.fill(Grad::default());
        for &(a, b, w) in &data.pairs {
            let delta = 1. - scores[a] + scores[b];
            if delta > 0. {
                g[a].g += delta * w;
                g[b].g -= delta * w;
                g[a].h += w;
                g[b].h += w;
            }
        }
        if arm == "columns" {
            for (k, &c) in data.column.iter().enumerate() {
                if c as usize != round % 7 {
                    g[k] = Grad::default();
                }
            }
        }
        let refs = select(&data, &g, arm, &mut rng);
        let mut bins = [Grad::default(); 256];
        for (i, v) in index.iter_mut().enumerate() {
            let states = refs.map(|r| data.x[r][i]);
            let j = code(states);
            *v = j as u8;
            if arm == "additive" {
                for (t, c) in states.iter().enumerate() {
                    bins[4 * t + (*c as usize)].add(g[i]);
                }
            } else {
                bins[j].add(g[i]);
            }
        }
        let mut value = bins.map(Grad::step);
        if arm == "additive" {
            value = std::array::from_fn(|j| {
                (0..4)
                    .map(|t| value[4 * t + ((j >> (6 - 2 * t)) & 3)])
                    .sum::<f32>()
                    / 4.
            });
        }
        for (i, s) in scores.iter_mut().enumerate() {
            if arm != "columns" || data.column[i] as usize == round % 7 {
                *s += value[index[i] as usize];
            }
        }
        if arm == "recursive" {
            data.x
                .push(index.iter().map(|v| symbol(value[*v as usize])).collect());
        }
        for r in refs {
            bytes.extend_from_slice(&(r as u16).to_le_bytes());
        }
        for v in value {
            assert!(v.is_finite());
            bytes.extend_from_slice(&v.to_le_bytes());
        }
        if round % 64 == 63 {
            println!("{arm} {limit} {} tables", round + 1);
        }
    }
    let p = format!("{DIR}/{arm}-{limit}.tables");
    if let Ok(old) = fs::read(&p) {
        assert!(old == bytes);
    } else {
        fs::write(p, bytes).unwrap();
    }
}

fn load(arm: &str, limit: usize) -> Vec<Table> {
    let bytes = fs::read(format!("{DIR}/{arm}-{limit}.tables")).unwrap();
    assert_eq!(bytes.len(), 1032 * SIZE);
    bytes
        .as_chunks::<1032>()
        .0
        .iter()
        .enumerate()
        .map(|(i, row)| {
            let refs = std::array::from_fn(|k| {
                u16::from_le_bytes(row[k * 2..k * 2 + 2].try_into().unwrap()) as usize
            });
            assert!(refs
                .iter()
                .all(|&id| id < OBS + if arm == "recursive" { i } else { 0 }));
            let value = std::array::from_fn(|k| {
                f32::from_le_bytes(row[8 + k * 4..12 + k * 4].try_into().unwrap())
            });
            Table { refs, value }
        })
        .collect()
}
fn choose(tables: &[Table], columns: bool, s: &State) -> u8 {
    let mut z = [0; OBS + SIZE];
    let mut best = (f32::NEG_INFINITY, 7);
    for &c in C4.moves(s).as_slice() {
        observe(s, c, &mut z);
        let mut score = 0.;
        for (i, t) in tables.iter().enumerate() {
            if columns && i % 7 != c as usize {
                continue;
            }
            let value = t.value[code(t.refs.map(|r| z[r]))];
            score += value;
            z[OBS + i] = symbol(value);
        }
        if score > best.0 {
            best = (score, c);
        }
    }
    best.1
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let arm = &args[2];
    let limit = args[3].parse().unwrap();
    if args[1] == "fit" {
        train(arm, limit);
        return;
    }
    let all = load(arm, limit);
    let tables = &all[..args[4].parse::<usize>().unwrap()];
    let predict = |s: &State| choose(tables, arm == "columns", s);
    if args[1] == "cost" {
        let states: Vec<_> = io::stdin()
            .lock()
            .lines()
            .map(|s| board(&s.unwrap()))
            .collect();
        let cpu = knotrail_zero::arena::cpu;
        for _ in 0..5 {
            let t = cpu();
            for s in &states {
                std::hint::black_box(predict(s));
            }
            println!("{}", 1e6 * (cpu() - t) / states.len() as f64);
        }
    } else {
        assert_eq!(args[1], "play");
        for s in io::stdin().lock().lines() {
            println!("{}", predict(&board(&s.unwrap())));
        }
    }
}
