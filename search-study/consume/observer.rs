//! General relative probes. All location masks and witness compatibilities are
//! serialised from the previous miner, including which offsets to propagate.
pub fn step(start: u64, own: u64, other: u64, links: &[(u64, i32)]) -> u64 {
    let mut z = start;
    for &(gate, delta) in links {
        for color in [own, other] {
            z |= gate & color & (start & color).rotate_right(delta.rem_euclid(64) as u32);
        }
    }
    z
}
fn bits(x: &[u8]) -> u64 {
    u64::from_le_bytes(x.try_into().unwrap())
}
pub struct Historical {
    source: u64,
    rules: [Vec<(u64, i32)>; 2],
    sites: Vec<Vec<u64>>,
    offsets: Vec<(i32, i32)>,
    tests: Vec<Vec<u8>>,
}
impl Historical {
    pub fn read(data: &[u8]) -> Self {
        let source = bits(&data[..8]);
        let mut p = 8;
        let rules = std::array::from_fn(|_| {
            let len = data[p] as usize;
            p += 1;
            (0..len)
                .map(|_| {
                    let gate = bits(&data[p..p + 8]);
                    let delta = data[p + 8] as i8;
                    p += 9;
                    (gate, i32::from(delta))
                })
                .collect()
        });
        let n = data[p] as usize;
        let d = data[p + 1] as usize;
        p += 2;
        let offsets = (0..d)
            .map(|_| {
                p += 2;
                (data[p - 2] as i8 as i32, data[p - 1] as i8 as i32)
            })
            .collect();
        let tests = (0..n)
            .map(|_| {
                p += d;
                data[p - d..p].to_vec()
            })
            .collect();
        let sites = (0..64)
            .map(|_| {
                (0..n)
                    .map(|_| {
                        p += 8;
                        bits(&data[p - 8..p])
                    })
                    .collect()
            })
            .collect();
        assert_eq!(p, data.len());
        Self {
            source,
            rules,
            sites,
            offsets,
            tests,
        }
    }
    pub fn predict(&self, a: u64, b: u64) -> u64 {
        let board = a | b;
        let mut current = self.source & board;
        for i in 0..=64 {
            let next = step(current, a, b, &self.rules[usize::from(i > 0)]);
            if current == next {
                break;
            }
            current = next;
        }
        for _ in 0..=64 {
            let mut rest = board & !current;
            let mut next = current;
            while rest != 0 {
                let index = rest.trailing_zeros() as usize;
                rest &= rest - 1;
                let same = if a >> index & 1 == 1 { a } else { b };
                let mut activations = [0u8; 8];
                for (j, &(y, x)) in self.offsets.iter().enumerate() {
                    let q = offset(index, y, x);
                    let code = if q == 0 {
                        0
                    } else if q & board == 0 {
                        1
                    } else {
                        2 + usize::from(q & same == 0) + 2 * usize::from(q & current != 0)
                    };
                    activations[j] = 1 << code;
                }
                if !self.tests.iter().enumerate().any(|(j, v)| {
                    self.sites[index][j] & !board != 0
                        && v.iter().zip(activations).all(|(&b, w)| b & w != 0)
                }) {
                    next |= 1 << index;
                }
            }
            if next == current {
                return next;
            }
            current = next;
        }
        unreachable!()
    }
}
fn offset(index: usize, y: i32, x: i32) -> u64 {
    let row = (index / 8) as i32 + y;
    let col = (index % 8) as i32 + x;
    if (0..8).contains(&row) && (0..8).contains(&col) {
        1u64 << (8 * row + col)
    } else {
        0
    }
}
const DELTAS: [(i32, i32); 8] = [
    (0, 1),
    (1, 1),
    (0, 2),
    (1, 2),
    (2, 2),
    (0, 3),
    (1, 3),
    (0, 4),
];
const EXTRA: [(i32, i32); 8] = [
    (2, 3),
    (3, 3),
    (1, 4),
    (2, 4),
    (3, 4),
    (4, 4),
    (0, 5),
    (1, 5),
];
fn at(i: usize, p: (i32, i32), k: usize) -> u64 {
    let (mut y, mut x) = p;
    if k & 1 != 0 {
        std::mem::swap(&mut y, &mut x);
    }
    offset(
        i,
        if k & 2 == 0 { y } else { -y },
        if k & 4 == 0 { x } else { -x },
    )
}
// Store eight orientation bits for each predicate. A conjunction uses
// the same orientation on both operands.
pub fn probe(index: usize, a: u64, b: u64, mark: u64, ordinary: bool) -> [i32; 12] {
    let mut active = [0u8; 48];
    for j in 0..8 {
        for k in 0..8 {
            let p = at(index, DELTAS[j], k);
            let cat = if p == 0 {
                0
            } else if p & (a | b) == 0 {
                1
            } else if p & a != 0 {
                2
            } else {
                3
            };
            active[j * 6 + cat] |= 1 << k;
            let q = if ordinary {
                at(index, EXTRA[j], k)
            } else {
                p & mark
            };
            if q & (a | b) != 0 {
                active[j * 6 + 4 + usize::from(q & b != 0)] |= 1 << k;
            }
        }
    }
    std::array::from_fn(|j| i32::from_le_bytes(active[4 * j..4 * j + 4].try_into().unwrap()))
}
#[inline]
pub fn count(row: &[i32], i: usize, j: usize) -> i32 {
    let col = |p: usize| row[p / 4].to_le_bytes()[p % 4];
    (col(i) & col(j)).count_ones() as i32
}
