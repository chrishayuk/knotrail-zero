//! Finite-sample certificates on frozen tables. No weights leave this module.
use crate::{board, player::Player};
use std::{collections::HashMap, fs};
type Features = Vec<Vec<usize>>;
#[derive(Default)]
struct Decision {
    name: String,
    // An entire address vector has one score. If two moves share it,
    // the later column can never be the deterministic argmax.
    distinct: Vec<(usize, bool)>,
    actions: Vec<(usize, bool)>,
}
impl Decision {
    fn possible(&self) -> bool {
        self.distinct.iter().any(|&(_, ok)| ok)
    }
    fn accept(&self) -> impl Iterator<Item = usize> + '_ {
        self.distinct.iter().filter_map(|&(k, ok)| ok.then_some(k))
    }
    fn strictly_incompatible(&self, other: &Self) -> bool {
        self.accept().all(|i| other.distinct.contains(&(i, false)))
            && other.accept().all(|j| self.distinct.contains(&(j, false)))
    }
    // If only a tie can satisfy both, both chosen actions must precede
    // the competing one in their respective boards.
    fn conflict(&self, other: &Self) -> bool {
        let before = |x: &Self, i, j| {
            x.distinct.iter().position(|p| p.0 == i) < x.distinct.iter().position(|p| p.0 == j)
        };
        self.strictly_incompatible(other)
            && self.accept().all(|i| {
                other
                    .accept()
                    .all(|j| !before(self, i, j) || !before(other, j, i))
            })
    }
}
fn read(p: &mut Player, path: &str) -> (Vec<Decision>, Features, usize) {
    let mut addresses = HashMap::<Vec<u16>, usize>::new();
    let mut features = vec![];
    let mut boards = vec![];
    let mut width = 0;
    let bases = p
        .model
        .iter()
        .map(|t| {
            let w = width;
            width += t.leaf.len();
            w
        })
        .collect::<Vec<_>>();
    for row in fs::read_to_string(path).unwrap().lines() {
        let mut args = row.split_ascii_whitespace();
        let name = args.nth(1).unwrap();
        let labels = args.next().unwrap().as_bytes();
        let state = board(name);
        p.layout.observe(&state, &mut p.view);
        let mut d = Decision {
            name: name.to_owned(),
            ..Decision::default()
        };
        for (c, &label) in labels.iter().enumerate() {
            let placed = p.view.legal & (0x010101010101 << c);
            if placed == 0 {
                assert_eq!(label, b'X');
                continue;
            }
            for &k in &p.used {
                p.values[k] = p.layout.fields[k].read(&p.view, placed.trailing_zeros() as usize);
            }
            let codes = p
                .model
                .iter()
                .map(|t| t.index(|j| p.values[j]) as u16)
                .collect::<Vec<_>>();
            let id = if let Some(&i) = addresses.get(&codes) {
                i
            } else {
                let i = features.len();
                features.push(
                    bases
                        .iter()
                        .zip(&codes)
                        .map(|(&b, &c)| b + c as usize)
                        .collect(),
                );
                addresses.insert(codes, i);
                i
            };
            let ok = label == b'1';
            d.actions.push((id, ok));
            if !d.distinct.iter().any(|p| p.0 == id) {
                d.distinct.push((id, ok));
            }
        }
        boards.push(d);
    }
    (boards, features, width)
}

fn witnesses(boards: &[Decision], n: usize) -> (usize, usize, usize) {
    let mut index = vec![Vec::new(); n];
    let mut singles = 0;
    for (i, d) in boards.iter().enumerate() {
        if d.possible() {
            for &(k, ok) in &d.distinct {
                if !ok {
                    index[k].push(i);
                }
            }
        } else {
            if singles < 2 {
                println!("single {}", d.name);
            }
            singles += 1;
        }
    }
    let mut paired = vec![false; boards.len()];
    let (mut total, mut disjoint) = (0, 0);
    for (i, d) in boards.iter().enumerate() {
        let Some(k) = d.accept().min_by_key(|&k| index[k].len()) else {
            continue;
        };
        for &j in &index[k] {
            if i < j && d.conflict(&boards[j]) {
                total += 1;
                if !paired[i] && !paired[j] {
                    if disjoint < 4 {
                        println!("pair {} {}", d.name, boards[j].name);
                    }
                    disjoint += 1;
                    paired[i] = true;
                    paired[j] = true;
                }
            }
        }
    }
    (singles, total, disjoint)
}

fn optimise(
    boards: &[Decision],
    x: &Features,
    width: usize,
    epochs: usize,
) -> (usize, usize, usize) {
    let mut w = vec![0i64; width];
    let score = |a: usize, w: &[i64]| x[a].iter().map(|&f| w[f]).sum::<i64>();
    let mut best = (0, 0, 0);
    for epoch in 1..=epochs {
        let mut errors = 0;
        for d in boards {
            if !d.possible() {
                continue;
            }
            let mut chosen = (i64::MIN, 0);
            let mut rival = (i64::MIN, 0);
            for &(k, ok) in &d.distinct {
                let r = if ok { &mut chosen } else { &mut rival };
                let y = score(k, &w);
                if y > r.0 {
                    *r = (y, k);
                }
            }
            if chosen.0 <= rival.0 {
                errors += 1;
                for &f in &x[chosen.1] {
                    w[f] += 1;
                }
                for &f in &x[rival.1] {
                    w[f] -= 1;
                }
            }
        }
        if !epoch.is_power_of_two() && epoch != epochs && errors > 0 {
            continue;
        }
        // Verify the same integer coefficients on every original action.
        let mut correct = 0;
        let mut strict = 0;
        for d in boards {
            let mut top = i64::MIN;
            let mut good = false;
            let mut rival = i64::MIN;
            for &(k, ok) in &d.actions {
                let s = score(k, &w);
                if s > top {
                    top = s;
                    good = ok;
                }
                if !ok {
                    rival = rival.max(s);
                }
            }
            correct += usize::from(good);
            strict += usize::from(top > rival);
        }
        if correct > best.0 || (correct == best.0 && strict > best.1) {
            best = (correct, strict, epoch);
        }
        if errors == 0 {
            break;
        }
    }
    best
}
pub fn run(file: &str, path: &str, epochs: usize) {
    let mut p = Player::open(file);
    let (boards, x, width) = read(&mut p, path);
    let count = boards.iter().map(|d| d.actions.len()).sum::<usize>();
    let (singles, total, disjoint) = witnesses(&boards, x.len());
    let (achieved, strict, epoch) = optimise(&boards, &x, width, epochs);
    let upper = boards.len() - singles - disjoint;
    assert!(achieved <= upper);
    println!(
        "{},{count},{},{singles},{total},{disjoint},{upper},{achieved},{strict},{epoch}",
        boards.len(),
        x.len()
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    fn d(codes: &[(usize, bool)]) -> Decision {
        Decision {
            distinct: codes.to_vec(),
            ..Decision::default()
        }
    }
    #[test]
    fn tie_can_make_a_pair_compatible() {
        let a = d(&[(0, true), (1, false)]);
        assert!(a.conflict(&d(&[(0, false), (1, true)])));
        assert!(!a.conflict(&d(&[(1, true), (0, false)])));
        assert!(!a.conflict(&d(&[(0, false), (1, true), (2, true)])));
    }
    #[test]
    fn all_pairs_match_brute_force() {
        let mut ds = vec![];
        for i in 0..27 {
            let mut rows = vec![];
            for k in 0..3 {
                let label = (i / 3usize.pow(k)) % 3;
                if label > 0 {
                    rows.push((k as usize, label == 2));
                }
            }
            let a = d(&rows);
            if a.possible() {
                ds.push(a);
                rows.reverse();
                ds.push(d(&rows));
            }
        }
        for a in &ds {
            for b in &ds {
                let ok = (0..27).any(|z| {
                    [a, b].iter().all(|d| {
                        d.distinct
                            .iter()
                            .rev()
                            .max_by_key(|&&(k, _)| (z / 3usize.pow(k as u32)) % 3)
                            .unwrap()
                            .1
                    })
                });
                assert_ne!(a.conflict(b), ok);
            }
        }
    }
}
