//! Evaluate the shared address program without re-expanding sparse leaves.
use crate::{
    miner::cells,
    observe::{Layout, View},
};
use knotrail_zero::game::State;
use std::{fs, io::Read};

enum Values {
    Dense(Vec<f32>),
    Sparse {
        bits: Vec<u64>,
        rank: Vec<usize>,
        nonzeros: Vec<f32>,
    },
    Quantized(f32, Vec<i8>),
}
impl Values {
    fn get(&self, k: usize) -> f32 {
        match self {
            Self::Dense(w) => w[k],
            Self::Sparse {
                bits,
                rank,
                nonzeros,
            } => {
                let i = k >> 6;
                let bit = 1u64 << (k & 63);
                if bits[i] & bit == 0 {
                    0.
                } else {
                    nonzeros[rank[i] + (bits[i] & (bit - 1)).count_ones() as usize]
                }
            }
            Self::Quantized(scale, w) => *scale * w[k] as f32,
        }
    }
}
struct Row {
    keys: Vec<(usize, u8)>,
    out: Values,
}
struct Memory<'a>(&'a [u8]);
impl Memory<'_> {
    fn next<const N: usize>(&mut self) -> [u8; N] {
        let mut r = [0; N];
        self.0.read_exact(&mut r).unwrap();
        r
    }
    fn id(&mut self) -> usize {
        u16::from_le_bytes(self.next()) as usize
    }
    fn f32(&mut self) -> f32 {
        f32::from_le_bytes(self.next())
    }
    fn values(&mut self, n: usize) -> Values {
        match self.next::<1>()[0] {
            b'D' => Values::Dense((0..n).map(|_| self.f32()).collect()),
            b'Q' => Values::Quantized(
                self.f32(),
                (0..n).map(|_| self.next::<1>()[0] as i8).collect(),
            ),
            b'S' => {
                let mut rank = vec![];
                let mut bits = vec![];
                let mut count = 0;
                for k in (0..n).step_by(64) {
                    let mut v = [0; 8];
                    self.0
                        .read_exact(&mut v[..(n - k).min(64).div_ceil(8)])
                        .unwrap();
                    let x = u64::from_le_bytes(v);
                    bits.push(x);
                    rank.push(count);
                    count += x.count_ones() as usize;
                }
                Values::Sparse {
                    bits,
                    rank,
                    nonzeros: (0..count).map(|_| self.f32()).collect(),
                }
            }
            _ => panic!("bad encoding"),
        }
    }
}

pub struct Packed {
    layout: Layout,
    view: View,
    raw: Vec<usize>,
    program: Vec<(usize, usize, u8)>,
    rows: Vec<Row>,
    values: Vec<usize>,
}
impl Packed {
    pub fn open(file: &str) -> Self {
        let bytes = fs::read(file).unwrap();
        let e = bytes.iter().position(|&x| x == b'\n').unwrap();
        let head = std::str::from_utf8(&bytes[..e])
            .unwrap()
            .split_whitespace()
            .collect::<Vec<_>>();
        assert_eq!(head[0], "RelationsPacked1");
        assert!(!matches!(head[1], "shuffled" | "noise") && !head[1].starts_with("duel-"));
        let n = |i: usize| head[i].parse::<usize>().unwrap();
        let mut reader = Memory(&bytes[e + 1..]);
        let patterns = (0..n(2))
            .map(|_| u64::from_le_bytes(reader.next()))
            .collect::<Vec<_>>();
        let layout = Layout::new(head[1], &patterns);
        let view = layout.view();
        let raw = (0..n(4)).map(|_| reader.id()).collect();
        let mut width = vec![2u8; n(4)];
        let mut program = vec![];
        for _ in 0..n(5) {
            let a = reader.id();
            let b = reader.id();
            program.push((a, b, width[b]));
            width.push(width[a] + width[b]);
        }
        let mut rows = vec![];
        for _ in 0..n(3) {
            let count = reader.next::<1>()[0];
            let mut bits = 0;
            let keys = (0..count)
                .map(|_| {
                    let r = reader.id();
                    bits += width[r];
                    (r, width[r])
                })
                .collect();
            assert!((2..=12).contains(&bits));
            rows.push(Row {
                keys,
                out: reader.values(1 << bits),
            });
        }
        assert!(reader.0.is_empty());
        Self {
            layout,
            view,
            raw,
            program,
            rows,
            values: vec![0; width.len()],
        }
    }
    fn score(&mut self, c: usize, reverse: bool) -> f32 {
        for (i, &r) in self.raw.iter().enumerate() {
            let f = self.layout.fields[r];
            self.values[i] = if reverse { f.mirror() } else { f }.read(&self.view, c) as usize;
        }
        for (i, &(a, b, shift)) in self.program.iter().enumerate() {
            self.values[self.raw.len() + i] = (self.values[a] << shift) | self.values[b];
        }
        self.rows
            .iter()
            .map(|row| {
                let k = row
                    .keys
                    .iter()
                    .fold(0, |v, &(r, shift)| (v << shift) | self.values[r]);
                row.out.get(k)
            })
            .sum()
    }
    pub fn scores(&mut self, s: &State, share: bool) -> [f32; 7] {
        self.layout.observe(s, &mut self.view);
        let mut z = [f32::NEG_INFINITY; 7];
        for c in cells(self.view.legal) {
            let a = self.score(c, false);
            z[c % 8] = if share {
                (a + self.score(c, true)) * 0.5
            } else {
                a
            };
        }
        z
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sparse_boundaries() {
        let mut bytes = vec![b'S'; 1];
        for x in [1u64 << 63, 1, 0, 1u64 << 63] {
            bytes.extend(x.to_le_bytes());
        }
        for x in [-1.0f32, 0.5, -0.25] {
            bytes.extend(x.to_le_bytes());
        }
        let w = Memory(&bytes).values(256);
        for i in 0..256 {
            assert_eq!(
                w.get(i),
                match i {
                    63 => -1.,
                    64 => 0.5,
                    255 => -0.25,
                    _ => 0.,
                }
            );
        }
    }
}
