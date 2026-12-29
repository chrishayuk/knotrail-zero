//! Absence mining over two anonymous planes. No game or outcome implementation.
use std::io::{self, BufRead};

struct Corpus {
    width: usize,
    height: usize,
    planes: Vec<Vec<u64>>,
    words: usize,
    threshold: u32,
}

impl Corpus {
    fn new(width: usize, height: usize, boards: &[[u64; 2]]) -> Self {
        assert!((1..=8).contains(&width) && (1..=8).contains(&height));
        assert!(!boards.is_empty());
        let words = boards.len().div_ceil(32);
        let mut planes = vec![vec![0; words]; 8 * height];
        for (i, pair) in boards.iter().enumerate() {
            assert_eq!(pair[0] & pair[1], 0);
            for (side, &mask) in pair.iter().enumerate() {
                let j = i * 2 + side;
                let mut rest = mask;
                while rest != 0 {
                    let p = rest.trailing_zeros() as usize;
                    assert!(p % 8 < width && p / 8 < height);
                    planes[p][j / 64] |= 1 << (j % 64);
                    rest &= rest - 1;
                }
            }
        }
        Self {
            width,
            height,
            planes,
            words,
            threshold: 32.max(boards.len().div_ceil(10) as u32),
        }
    }

    // A word contains the same 64 observations for each position. Reject as
    // soon as any placement is complete. Count both orientations, including
    // symmetric ones, to preserve the old support scale.
    fn support(&self, offsets: &[usize], width: usize, height: usize) -> Option<u32> {
        let n = offsets.len();
        let mut hits = [0u32; 6];
        let mut refs: [&[u64]; 6] = [&[]; 6];
        for y in 0..=self.height - height {
            for x in 0..=self.width - width {
                for reverse in [false, true] {
                    for (j, &p) in offsets.iter().enumerate() {
                        let col = if reverse { width - 1 - p % 8 } else { p % 8 };
                        refs[j] = &self.planes[(y + p / 8) * 8 + x + col];
                    }
                    let mut prefix = [!0u64; 7];
                    // Every observation word is read from all n columns together.
                    #[allow(clippy::needless_range_loop)]
                    for word in 0..self.words {
                        for j in 0..n {
                            prefix[j + 1] = prefix[j] & refs[j][word];
                        }
                        if prefix[n] != 0 {
                            return None;
                        }
                        let mut suffix = !0u64;
                        for j in (0..n).rev() {
                            hits[j] += (prefix[j] & suffix).count_ones();
                            suffix &= refs[j][word];
                        }
                    }
                }
            }
        }
        hits[..n].iter().min().copied()
    }

    fn enumerate(
        &self,
        points: &mut [usize; 6],
        used: usize,
        start: usize,
        visit: &mut impl FnMut(u64, Option<u32>),
    ) {
        if used >= 2 && points[..used].iter().any(|p| p % 8 == 0) {
            let shape = &points[..used];
            let w = 1 + shape.iter().map(|p| p % 8).max().unwrap();
            let h = 1 + shape[used - 1] / 8;
            let mask = shape.iter().fold(0u64, |m, &p| m | 1 << p);
            let mirror = shape
                .iter()
                .fold(0u64, |m, &p| m | 1 << (p / 8 * 8 + w - 1 - p % 8));
            if mask <= mirror {
                visit(mask, self.support(shape, w, h));
            }
        }
        if used == 6 {
            return;
        }
        let end = if used == 0 {
            self.width
        } else {
            self.width * self.height
        };
        for i in start..end {
            points[used] = i / self.width * 8 + i % self.width;
            self.enumerate(points, used + 1, i + 1, visit);
        }
    }
}

fn main() {
    let mut args = std::env::args().skip(1).map(|v| v.parse().unwrap());
    let rows: Vec<[u64; 2]> = io::stdin()
        .lock()
        .lines()
        .map(|line| {
            line.unwrap()
                .split_ascii_whitespace()
                .map(|s| u64::from_str_radix(s, 16).unwrap())
                .collect::<Vec<_>>()
                .try_into()
                .unwrap()
        })
        .collect();
    let corpus = Corpus::new(args.next().unwrap(), args.next().unwrap(), &rows);
    assert_eq!(args.next(), None);
    let mut total = 0;
    let mut absent = 0;
    corpus.enumerate(&mut [0; 6], 0, 0, &mut |mask, count| {
        total += 1;
        if let Some(n) = count {
            absent += 1;
            if n >= corpus.threshold {
                println!("{mask:x} {n}");
            }
        }
    });
    println!("total {total} {absent}");
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn matches_enumeration_on_rectangle() {
        let c = Corpus::new(3, 2, &[[1, 2]; 32]);
        let mut orbits = std::collections::HashSet::new();
        c.enumerate(&mut [0; 6], 0, 0, &mut |m, _| assert!(orbits.insert(m)));
        let mut expected = std::collections::HashSet::new();
        for m in 1u32..64 {
            if m.count_ones() < 2 {
                continue;
            }
            let bits = (0..6).filter(|i| m & (1 << i) != 0).collect::<Vec<_>>();
            let x = bits.iter().map(|i| i % 3).min().unwrap();
            let y = bits.iter().map(|i| i / 3).min().unwrap();
            let end = bits.iter().map(|i| i % 3).max().unwrap();
            let pattern = |flip| {
                bits.iter()
                    .map(|i| 1u64 << ((i / 3 - y) * 8 + if flip { end - i % 3 } else { i % 3 - x }))
                    .sum::<u64>()
            };
            expected.insert(pattern(false).min(pattern(true)));
        }
        assert_eq!(orbits, expected);
    }
    #[test]
    fn both_planes_count_and_a_single_counterexample_vetoes() {
        let mut obs = vec![[1, 2]; 16];
        assert_eq!(Corpus::new(2, 1, &obs).support(&[0, 1], 2, 1), Some(32));
        obs.push([0, 3]);
        assert_eq!(Corpus::new(2, 1, &obs).support(&[0, 1], 2, 1), None);
    }
}
