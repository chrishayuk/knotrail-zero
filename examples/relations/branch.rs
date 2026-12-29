//! Learned region routing. Every internal node selects a set of categories.
//! With a list only one child can keep splitting. A tree can refine both.
use crate::fit::{gradient, Data, Grad, Row};
use knotrail_zero::rng::Rng;
const LEAF: usize = 1 << 15;
impl Row {
    pub fn index(&self, feature: impl Fn(usize) -> u8) -> usize {
        if !self.tree {
            return self
                .refs
                .iter()
                .fold(0, |k, &r| 4 * k + feature(r) as usize);
        }
        if self.refs.is_empty() {
            return 0;
        }
        let mut node = 0;
        while node < LEAF {
            let test = self.refs[node * 3];
            let v = feature(test >> 3);
            let yes = (test & 7) >> v & 1;
            node = self.refs[node * 3 + 1 + yes];
        }
        node - LEAF
    }
    pub fn ids(&self) -> Vec<usize> {
        if self.tree {
            self.refs
                .as_chunks::<3>()
                .0
                .iter()
                .map(|r| r[0] >> 3)
                .collect()
        } else {
            self.refs.clone()
        }
    }
}
struct Grow<'a> {
    inputs: &'a [Vec<u8>],
    g: &'a [Grad],
    rng: Rng,
    list: bool,
    search: usize,
    row: Row,
}
impl Grow<'_> {
    fn leaf(&mut self) -> usize {
        let code = LEAF + self.row.leaf.len();
        self.row.leaf.push(0.);
        code
    }
    fn split(&mut self, ids: Vec<usize>, depth: usize) -> usize {
        if depth == 0 || ids.len() < 16 {
            return self.leaf();
        }
        let mut best = (f32::NEG_INFINITY, 0);
        let mut all = Grad::default();
        for &i in &ids {
            all.add(self.g[i]);
        }
        if all.h < 2. {
            return self.leaf();
        }
        let offset = self.rng.below(self.inputs.len());
        // Include different fields at each node, and choose arbitrary
        // nonempty binary partitions of the four observable states.
        for j in 0..self.search.min(self.inputs.len()) {
            let r = (j + offset) % self.inputs.len();
            let x = &self.inputs[r];
            let mut bins = [Grad::default(); 4];
            for &k in &ids {
                bins[x[k] as usize].add(self.g[k]);
            }
            for mask in 1..8 {
                let mut left = Grad::default();
                for (k, v) in bins[..3].iter().enumerate() {
                    if (mask >> k) & 1 == 1 {
                        left.add(*v);
                    }
                }
                let right = Grad {
                    g: all.g - left.g,
                    h: all.h - left.h,
                };
                if left.h.min(right.h) < 0.5 {
                    continue;
                }
                let gain = left.gain() + right.gain();
                if gain > best.0 {
                    best = (gain, (r << 3) | mask);
                }
            }
        }
        if best.0 <= all.gain() {
            return self.leaf();
        }
        let test = best.1;
        let x = &self.inputs[test >> 3];
        let (yes, no): (Vec<_>, Vec<_>) = ids
            .into_iter()
            .partition(|&i| ((test & 7) >> x[i]) & 1 == 1);
        let index = self.row.refs.len();
        self.row.refs.extend([test, 0, 0]);
        let stop_no = self.list && no.len() <= yes.len();
        let stop_yes = self.list && !stop_no;
        self.row.refs[index + 1] = self.split(no, if stop_no { 0 } else { depth - 1 });
        self.row.refs[index + 2] = self.split(yes, if stop_yes { 0 } else { depth - 1 });
        index / 3
    }
}
pub fn learn(
    data: &Data,
    seed: u64,
    rounds: usize,
    depth: usize,
    list: bool,
) -> (Vec<Row>, Vec<Vec<u16>>) {
    assert!(data.inputs.len() < 8192 && (depth < 15 || list));
    let mut rng = Rng::new(seed + 1);
    let mut scores = vec![0.; data.n];
    let mut g = vec![Grad::default(); data.n];
    let mut model = vec![];
    let mut codes = vec![];
    for i in 0..rounds {
        gradient(data, &scores, &mut g);
        let n = data.n.min(12288);
        let start = rng.below(data.n - n + 1);
        let mut builder = Grow {
            g: &g,
            inputs: &data.inputs,
            rng: Rng::of(seed, 1, i as u64),
            search: 192,
            list,
            row: Row {
                refs: vec![],
                leaf: vec![],
                tree: true,
            },
        };
        builder.split((start..start + n).collect(), depth);
        let mut row = builder.row;
        let mut bins = vec![Grad::default(); row.leaf.len()];
        let mut code = vec![0; data.n];
        for (k, a) in code.iter_mut().enumerate() {
            let j = row.index(|r| data.inputs[r][k]);
            bins[j].add(g[k]);
            *a = j as u16;
        }
        row.leaf = bins.into_iter().map(Grad::step).collect();
        for (s, &j) in scores.iter_mut().zip(&code) {
            *s += row.leaf[j as usize];
        }
        model.push(row);
        codes.push(code);
    }
    (model, codes)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn branch_selects_one_child() {
        let t = Row {
            tree: true,
            refs: vec![5, LEAF, 1, 9, LEAF + 1, LEAF + 2],
            leaf: vec![0.; 3],
        };
        for i in 0..4 {
            for j in 0..4 {
                assert_eq!(
                    t.index(|r| [i, j][r]),
                    if i % 2 == 1 {
                        0
                    } else if j == 0 {
                        2
                    } else {
                        1
                    }
                );
            }
        }
    }
}
