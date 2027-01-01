//! The language is supplied. Directions and the compatible observations at
//! each offset are estimated solely from recorded changes of state.
use std::collections::BTreeMap;
pub type Rule = [i32; 10];
const DISPLACEMENTS: [(i32, i32); 8] = [
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
];

fn direction(a: usize, b: usize) -> (i32, i32) {
    let y = (b / 8) as i32 - (a / 8) as i32;
    let x = (b % 8) as i32 - (a % 8) as i32;
    let (mut p, mut q) = (x.abs(), y.abs());
    while q > 0 {
        (p, q) = (q, p % q);
    }
    (y / p, x / p)
}
fn reading(a: u64, b: u64, mask: u64, i: usize) -> [i32; 8] {
    let same = if a >> i & 1 == 1 { a } else { b };
    DISPLACEMENTS.map(|(dy, dx)| {
        let y = (i / 8) as i32 + dy;
        let x = (i % 8) as i32 + dx;
        let key = if !(0..8).contains(&x) || !(0..8).contains(&y) {
            0
        } else {
            let p = 1u64 << (y * 8 + x);
            if (a | b) & p == 0 {
                1
            } else {
                2 + i32::from(same & p == 0) + 2 * i32::from(mask & p != 0)
            }
        };
        1 << key
    })
}
pub struct Rules {
    entries: Vec<Rule>,
    sites: Vec<Vec<u64>>,
}
impl Rules {
    pub fn new(entries: Vec<Rule>) -> Self {
        let sites = (0..64)
            .map(|a| {
                entries
                    .iter()
                    .map(|r| {
                        (0..64)
                            .filter(|&p| a != p && direction(a, p) == (r[0], r[1]))
                            .map(|p| 1u64 << p)
                            .sum()
                    })
                    .collect()
            })
            .collect();
        Self { entries, sites }
    }
    pub fn complete(&self, a: u64, b: u64, mut known: u64, steps: usize, read: bool) -> u64 {
        for _ in 0..steps {
            let mut next = known;
            let mut rest = (a | b) & !known;
            while rest != 0 {
                let i = rest.trailing_zeros() as usize;
                rest &= rest - 1;
                let tests = reading(a, b, if read { known } else { 0 }, i);
                if !self.entries.iter().enumerate().any(|(k, r)| {
                    self.sites[i][k] & !(a | b) != 0
                        && tests.iter().zip(&r[2..]).all(|(v, w)| v & w != 0)
                }) {
                    next |= 1 << i;
                }
            }
            if next == known {
                return next;
            }
            known = next;
        }
        known
    }
}
pub fn learn(records: impl Iterator<Item = (u64, u64, u64)>, events: &[i32]) -> Vec<Rule> {
    let mut map = BTreeMap::new();
    let mut pos = 0;
    for (a, b, m) in records {
        let n = events[pos] as usize;
        pos += 1;
        for _ in 0..n {
            let i = events[pos] as usize;
            let dest = events[pos + 1] as usize;
            pos += 2;
            assert!((a | b) >> i & 1 != 0 && (a | b) >> dest & 1 == 0);
            let (y, x) = direction(i, dest);
            let row = map.entry((y, x)).or_insert([y, x, 0, 0, 0, 0, 0, 0, 0, 0]);
            for (s, v) in row[2..].iter_mut().zip(reading(a, b, m, i)) {
                *s |= v;
            }
        }
    }
    map.into_values().collect()
}
