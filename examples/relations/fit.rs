//! Ranking over sets of valid answers. Equal total weight for each board.
use super::{board, miner::cells, observe::Layout};
use knotrail_zero::rng::Rng;
use std::fs;
pub struct Row {
    pub tree: bool,
    pub refs: Vec<usize>,
    pub leaf: Vec<f32>,
}
pub struct Data {
    pub inputs: Vec<Vec<u8>>,
    pub n: usize,
    pub pairs: Vec<(usize, usize, f32)>,
    pub examples: usize,
}
impl Data {
    pub fn new(path: &str, layout: &Layout, seed: u64) -> Self {
        let text = fs::read_to_string(path).unwrap();
        let mut order = text.lines().collect::<Vec<_>>();
        let mut rng = Rng::new(seed);
        let examples = order.len();
        for i in (1..examples).rev() {
            order.swap(i, rng.below(i + 1));
        }
        let mut b = layout.view();
        let mut inputs = vec![Vec::new(); layout.fields.len()];
        for x in &mut inputs {
            x.reserve(examples * 7);
        }
        let mut pairs = vec![];
        let mut n = 0;
        for row in order {
            let mut f = row.split_ascii_whitespace();
            let s = board(f.nth(1).unwrap());
            let mask = f.next().unwrap().as_bytes();
            layout.observe(&s, &mut b);
            let mut a = vec![];
            let mut z = vec![];
            for c in cells(b.legal) {
                match mask[c % 8] {
                    b'1' => a.push(n),
                    b'0' => z.push(n),
                    _ => panic!(),
                }
                for (x, field) in inputs.iter_mut().zip(&layout.fields) {
                    x.push(field.read(&b, c));
                }
                n += 1;
            }
            assert!(!a.is_empty() && !z.is_empty());
            let w = 1. / (a.len() * z.len()) as f32;
            for i in a {
                for &j in &z {
                    pairs.push((i, j, w));
                }
            }
        }
        if layout.duel {
            // One ordered pair and its reverse. Both are encoded from the
            // same board; a fit never sees a played successor.
            let mut joint = vec![];
            for reverse in [false, true] {
                for field in &inputs {
                    let mut values = Vec::with_capacity(2 * pairs.len());
                    for &(a, b, _) in &pairs {
                        let (i, j) = if reverse { (b, a) } else { (a, b) };
                        values.extend([field[i], field[j]]);
                    }
                    joint.push(values);
                }
            }
            inputs = joint;
            n = 2 * pairs.len();
            for (k, (i, j, _)) in pairs.iter_mut().enumerate() {
                *i = 2 * k;
                *j = 2 * k + 1;
            }
        }
        Self {
            inputs,
            n,
            pairs,
            examples,
        }
    }
}
#[derive(Clone, Copy, Default)]
pub struct Grad {
    pub g: f32,
    pub h: f32,
}
impl Grad {
    pub fn add(&mut self, b: Self) {
        self.g += b.g;
        self.h += b.h;
    }
    pub fn gain(self) -> f32 {
        self.g * self.g / (self.h + 1.)
    }
    pub fn step(self) -> f32 {
        0.3 * self.g / (self.h + 8.)
    }
}
pub fn gradient(data: &Data, scores: &[f32], g: &mut [Grad]) {
    g.fill(Grad::default());
    for &(i, j, w) in &data.pairs {
        let delta = 1. - scores[i] + scores[j];
        if delta > 0. {
            g[i].g += w * delta;
            g[j].g -= w * delta;
            g[i].h += w;
            g[j].h += w;
        }
    }
}
fn select(data: &Data, g: &[Grad], arity: usize, random: bool, rng: &mut Rng) -> Vec<usize> {
    let mut refs = vec![];
    let n = data.n.min(6144);
    let start = rng.below(data.n - n + 1);
    let sample = &g[start..start + n];
    let mut prefix = vec![0; n];
    let mut bins = vec![Grad::default(); 1 << (arity * 2)];
    for level in 0..arity {
        let mut best = (f32::NEG_INFINITY, 0);
        for (id, x) in data.inputs.iter().enumerate() {
            if refs.contains(&id) {
                continue;
            }
            let val = if random {
                rng.unit() as f32
            } else {
                let part = &mut bins[..4 << (2 * level)];
                part.fill(Grad::default());
                for ((&v, &i), &grad) in x[start..start + n].iter().zip(&prefix).zip(sample) {
                    part[i + v as usize].add(grad);
                }
                part.iter().map(|v| v.gain()).sum()
            };
            if val > best.0 {
                best = (val, id);
            }
        }
        refs.push(best.1);
        for (p, &z) in prefix
            .iter_mut()
            .zip(&data.inputs[best.1][start..start + n])
        {
            *p = (*p + z as usize) * 4;
        }
    }
    refs
}

pub fn learn(
    data: &Data,
    seed: u64,
    rounds: usize,
    arity: usize,
    random: bool,
) -> (Vec<Row>, Vec<Vec<u16>>) {
    assert!((1..=6).contains(&arity));
    let mut rng = Rng::new(seed + 1);
    let mut model = vec![];
    let mut codes = vec![];
    let mut scores = vec![0.; data.n];
    let mut grad = vec![Grad::default(); data.n];
    for _ in 0..rounds {
        gradient(data, &scores, &mut grad);
        let refs = select(data, &grad, arity, random, &mut rng);
        let mut bins = vec![Grad::default(); 1 << (arity * 2)];
        let mut indices = vec![0u16; data.n];
        for &r in &refs {
            for (k, &v) in indices.iter_mut().zip(&data.inputs[r]) {
                *k = 4 * *k + v as u16;
            }
        }
        for (&k, &g) in indices.iter().zip(&grad) {
            bins[k as usize].add(g);
        }
        let leaf = bins.into_iter().map(Grad::step).collect::<Vec<_>>();
        for (s, &k) in scores.iter_mut().zip(&indices) {
            *s += leaf[k as usize];
        }
        model.push(Row {
            refs,
            leaf,
            tree: false,
        });
        codes.push(indices);
    }
    (model, codes)
}

// Block majorisation for any fixed partition of action rows. Since
// (d_a-d_b)^2 <= 2(d_a^2+d_b^2), each block step lowers this objective.
pub fn refit(data: &Data, model: &mut [Row], codes: &[Vec<u16>], sweeps: usize, penalty: f64) {
    let n = data.n;
    let norm = data.examples as f64;
    let penalty = penalty * norm;
    let mut scores = vec![0f64; n];
    let mut degree = vec![0.; n];
    for &(i, j, w) in &data.pairs {
        degree[i] += 2. * w as f64;
        degree[j] += 2. * w as f64;
    }
    let mut denom = Vec::new();
    let mut weights = Vec::new();
    for (t, z) in model.iter().zip(codes) {
        let mut h = vec![penalty; t.leaf.len()];
        for (i, &k) in z.iter().enumerate() {
            h[k as usize] += degree[i];
            scores[i] += t.leaf[k as usize] as f64;
        }
        weights.push(t.leaf.iter().map(|&v| v as f64).collect::<Vec<_>>());
        denom.push(h);
    }
    let mut last = f64::INFINITY;
    for sweep in 0..=sweeps {
        let loss = data
            .pairs
            .iter()
            .map(|&(i, j, w)| w as f64 * (1. - scores[i] + scores[j]).max(0.).powi(2))
            .sum::<f64>();
        let cost =
            (loss + penalty * weights.iter().flatten().map(|v| v * v).sum::<f64>()) / (2. * norm);
        assert!(cost <= last + 1e-12);
        println!("{sweep},{},{cost}", loss / (2. * norm));
        last = cost;
        if sweep == sweeps {
            break;
        }
        for ((values, index), h) in weights.iter_mut().zip(codes).zip(&denom) {
            let mut delta = values.iter().map(|x| -penalty * x).collect::<Vec<_>>();
            for &(i, j, w) in &data.pairs {
                let d = w as f64 * (1. - scores[i] + scores[j]).max(0.);
                delta[index[i] as usize] += d;
                delta[index[j] as usize] -= d;
            }
            for ((d, v), &den) in delta.iter_mut().zip(values).zip(h) {
                *d /= den;
                *v += *d;
            }
            for (s, &k) in scores.iter_mut().zip(index) {
                *s += delta[k as usize];
            }
        }
    }
    for (t, w) in model.iter_mut().zip(weights) {
        t.leaf = w.into_iter().map(|v| v as f32).collect();
    }
}
