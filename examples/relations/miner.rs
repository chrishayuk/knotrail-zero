//! Infer missing same-symbol combinations from observations only.
//! The only spatial assumptions here are translation and left/right symmetry.
use knotrail_zero::{game::State, rng::Rng};
use std::cmp::Reverse;

pub fn cells(mut mask: u64) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        if mask == 0 {
            return None;
        }
        let id = mask.trailing_zeros();
        mask &= mask - 1;
        Some(id as usize)
    })
}
pub fn flip(m: u64) -> u64 {
    let width = cells(m).map(|i| i % 8).max().unwrap();
    cells(m).map(|i| 1 << (i / 8 * 8 + width - i % 8)).sum()
}
pub fn placements(m: u64) -> impl Iterator<Item = u64> {
    let w = cells(m).map(|i| i % 8).max().unwrap();
    let h = cells(m).last().unwrap() / 8;
    (0..6 - h).flat_map(move |y| (0..7 - w).map(move |x| m << (8 * y + x)))
}
fn subsets(prefix: u64, start: usize, k: usize, visit: &mut impl FnMut(u64)) {
    if k == 0 {
        if prefix & 127 != 0 && prefix & 0x010101010101 != 0 && prefix <= flip(prefix) {
            visit(prefix);
        }
    } else {
        for i in start..=42 - k {
            subsets(prefix | (1 << (i + i / 7)), i + 1, k - 1, visit);
        }
    }
}
struct Corpus {
    occ: Vec<Vec<u64>>,
    words: usize,
}
impl Corpus {
    fn new(data: &[State], shuffle: bool) -> Self {
        let words = (2 * data.len()).div_ceil(64);
        let mut occ = vec![vec![0; words]; 48];
        let mut rng = Rng::new(307012);
        for (i, s) in data.iter().enumerate() {
            let mut mine = s.mine;
            let all = s.mine | s.theirs;
            if shuffle {
                let mut a = cells(all).collect::<Vec<_>>();
                for j in (1..a.len()).rev() {
                    a.swap(j, rng.below(j + 1));
                }
                mine = a[..mine.count_ones() as usize].iter().map(|j| 1 << j).sum();
            }
            for c in cells(all) {
                let j = 2 * i + usize::from(mine & (1 << c) == 0);
                occ[c][j / 64] |= 1 << (j % 64);
            }
        }
        Self { occ, words }
    }
    fn support(&self, m: u64) -> Option<[u32; 6]> {
        let mut counts = [0u32; 6];
        let mut ids = [0; 6];
        let n = m.count_ones() as usize;
        let width = cells(m).map(|i| i % 8).max().unwrap();
        for base in placements(m) {
            for (t, v) in cells(base).enumerate() {
                ids[t] = v;
            }
            let x = cells(base).map(|i| i % 8).min().unwrap();
            for sign in 0..2 {
                let mut cols = [&[][..]; 6];
                for t in 0..n {
                    let i = ids[t];
                    let j = if sign == 0 {
                        i
                    } else {
                        i / 8 * 8 + 2 * x + width - i % 8
                    };
                    cols[t] = &self.occ[j];
                }
                let mut pref = [!0; 7];
                // Each word spans all n input columns.
                #[allow(clippy::needless_range_loop)]
                for j in 0..self.words {
                    for t in 0..n {
                        pref[t + 1] = pref[t] & cols[t][j];
                    }
                    if pref[n] != 0 {
                        return None;
                    }
                    let mut suffix = !0;
                    for t in (0..n).rev() {
                        counts[t] += (suffix & pref[t]).count_ones();
                        suffix &= cols[t][j];
                    }
                }
            }
        }
        Some(counts)
    }
}

pub fn mine(states: &[State], shuffle: bool) {
    let obs = Corpus::new(states, shuffle);
    println!("arity,orbits,absent,rank,minimum,shape,deletions");
    for k in 2..=6 {
        let mut missing = vec![];
        let mut total = 0;
        subsets(0, 0, k, &mut |m| {
            total += 1;
            if let Some(counts) = obs.support(m) {
                let low = *counts[..k].iter().min().unwrap();
                missing.push((Reverse(low), m, counts));
            }
        });
        missing.sort_unstable();
        println!("{k},{total},{},0,0,0,-", missing.len());
        for (idx, (Reverse(low), m, counts)) in missing.iter().take(64).enumerate() {
            let support = counts[..k]
                .iter()
                .map(u32::to_string)
                .collect::<Vec<_>>()
                .join("/");
            println!(
                "{k},{total},{},{},{low},{m:x},{support}",
                missing.len(),
                idx + 1
            );
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn orbits() {
        for k in 2..=5 {
            let mut total = 0;
            subsets(0, 0, k, &mut |m| {
                assert_eq!(flip(flip(m)), m);
                total += placements(m).count() * if flip(m) == m { 1 } else { 2 };
            });
            assert_eq!(total, (0..k).fold(1, |v, i| v * (42 - i) / (i + 1)));
        }
    }
}
