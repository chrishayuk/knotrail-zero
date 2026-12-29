//! Reuse the DISCOVER dictionary to form new static relations. No successor
//! boards in the Direct feature evaluator. Offline labels use only C4 rules.
use super::*;
use std::io::Write;
type Bin = [u8; 3];
fn bits(mut mask: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if mask == 0 {
            return None;
        }
        let x = mask & mask.wrapping_neg();
        mask ^= x;
        Some(x)
    })
}
fn col(x: u64) -> usize {
    x.trailing_zeros() as usize % 8
}
fn geometry() -> Vec<u64> {
    let mut patterns = std::collections::BTreeSet::new();
    let bytes = include_bytes!("../../results/championship2/compact.bin");
    let end = bytes.iter().position(|b| *b == b'\n').unwrap();
    let n: usize = std::str::from_utf8(&bytes[..end])
        .unwrap()
        .split_whitespace()
        .nth(2)
        .unwrap()
        .parse()
        .unwrap();
    for chunk in bytes[end + 1..].chunks_exact(8).take(n) {
        let m = u64::from_le_bytes(chunk.try_into().unwrap());
        let w = bits(m).map(col).max().unwrap();
        let h = m.ilog2() as usize / 8;
        let reflected = bits(m)
            .map(|p| 1u64 << (p.trailing_zeros() as usize / 8 * 8 + w - col(p)))
            .sum::<u64>();
        for y in 0..6 - h {
            for x in 0..7 - w {
                for shape in [m, reflected] {
                    patterns.insert(shape << (x + 8 * y));
                }
            }
        }
    }
    patterns.into_iter().collect()
}
fn bins(geom: &[u64]) -> Vec<Bin> {
    let n = geom[0].count_ones() as u8;
    assert!(geom.iter().all(|x| x.count_ones() == n as u32));
    let mut out = vec![];
    for a in 0..n {
        for b in 0..n - a {
            for c in 1..=n - a - b {
                out.push([a, b, c]);
            }
        }
    }
    out
}
const OPS: usize = 6;
#[derive(Default, Clone)]
struct Pool {
    freq: [u8; 7],
    links: [u64; 7],
    incidents: Vec<u64>,
}
impl Pool {
    fn add(&mut self, land: u64) {
        self.incidents.push(land);
        for x in bits(land) {
            self.freq[col(x)] += 1;
            self.links[col(x)] |= land ^ x;
        }
    }
    fn read(&self, op: usize) -> [u8; 7] {
        match op {
            0 => self.freq,
            1 => self.links.map(|x| x.count_ones() as u8),
            // Remove one key, then group/reduce again. Which player, bin,
            // statistic and threshold (if any) are relevant are learned.
            2 | 3 => std::array::from_fn(|i| {
                let mut out = [0u64; 7];
                for &edge in &self.incidents {
                    if edge & (0x010101010101 << i) == 0 {
                        for x in bits(edge) {
                            out[col(x)] |= edge ^ x
                        }
                    }
                }
                if op == 2 {
                    out.into_iter().map(u64::count_ones).max().unwrap() as u8
                } else {
                    out.into_iter().fold(0, |acc, x| acc | x).count_ones() as u8
                }
            }),
            4 | 5 => std::array::from_fn(|i| {
                let adj = self.links[i];
                let mut reach = 0;
                for q in bits(adj) {
                    reach |= self.links[col(q)]
                }
                if op == 4 {
                    (reach & adj).count_ones() as u8
                } else {
                    (reach & !adj).count_ones() as u8
                }
            }),
            _ => unreachable!(),
        }
    }
}
struct Dictionary {
    geom: Vec<u64>,
    bins: Vec<Bin>,
}
impl Dictionary {
    fn new() -> Self {
        let geom = geometry();
        let bins = bins(&geom);
        Self { geom, bins }
    }
    fn observe(&self, s: State, used: Option<&[usize]>) -> Vec<Pool> {
        let mut pools = vec![Pool::default(); self.bins.len()];
        let legal = C4
            .moves(&s)
            .as_slice()
            .iter()
            .map(|&a| C4.landing(&s, a))
            .sum::<u64>();
        for &edge in &self.geom {
            let mask = edge & legal;
            if mask == 0 {
                continue;
            }
            let id = [
                (edge & s.mine).count_ones() as u8,
                (edge & s.theirs).count_ones() as u8,
                mask.count_ones() as u8,
            ];
            let k = self.bins.binary_search(&id).unwrap();
            if used.is_none_or(|list| list.contains(&k)) {
                pools[k].add(mask)
            }
        }
        pools
    }
}
fn episode(s: State, depth: u8, mut lo: i8, hi: i8) -> i8 {
    if let Some(v) = C4.outcome(&s) {
        return v as i8;
    }
    if depth == 0 {
        return 0;
    }
    let mut best = -2;
    for &a in C4.moves(&s).as_slice() {
        let y = -episode(C4.play(&s, a), depth - 1, -hi, -lo);
        best = best.max(y);
        lo = lo.max(y);
        if lo >= hi {
            break;
        }
    }
    best
}
fn describe() {
    let d = Dictionary::new();
    for [a, b, c] in d.bins {
        println!("{a} {b} {c}")
    }
}
fn evidence() {
    let d = Dictionary::new();
    let mut actor = Engine::new(Role::Direct);
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in io::stdin().lock().lines() {
        let line = row.unwrap();
        let s = parse(&line).unwrap();
        let z = actor.scores(&s, true);
        let mut order = [0u8, 1, 2, 3, 4, 5, 6];
        order.sort_by(|&a, &b| z[b as usize].partial_cmp(&z[a as usize]).unwrap());
        let n = z.iter().filter(|s| s.is_finite()).count();
        assert!(n > 0);
        out.write_all(&[n as u8]).unwrap();
        out.write_all(&order).unwrap();
        let mut y = [0u8; 7];
        for &a in C4.moves(&s).as_slice() {
            y[a as usize] = (2 - episode(C4.play(&s, a), 5, -2, 2)) as u8;
        }
        out.write_all(&y).unwrap();
        for pool in d.observe(s, None) {
            for op in 0..OPS {
                out.write_all(&pool.read(op)).unwrap()
            }
        }
    }
}
pub(super) fn run(args: &[String]) {
    match args[0].as_str() {
        "bins" => describe(),
        "evidence" => evidence(),
        _ => panic!("unknown relational experiment"),
    }
}
#[test]
fn rediscovered_layout() {
    let d = Dictionary::new();
    assert_eq!(d.geom.len(), 69);
    let f = include_str!("../../results/discover/fitted.csv")
        .lines()
        .find(|s| s.contains(",full,"))
        .unwrap()
        .split(',')
        .nth(2)
        .unwrap()
        .split('-')
        .map(|s| s.parse::<u8>().unwrap())
        .collect::<Vec<_>>();
    let k = d.bins.binary_search(&[f[2], f[3], f[4]]).unwrap();
    let mut actor = Engine::new(Role::Direct);
    for seq in ["13402631126055463", "21531466406041501506", "103"] {
        let s = parse(seq).unwrap();
        let z = actor.scores(&s, false);
        let data = d.observe(s, None)[k].read(f[0] as usize);
        let filtered: [f32; 7] = std::array::from_fn(|i| {
            if data[i] >= f[6] {
                z[i]
            } else {
                f32::NEG_INFINITY
            }
        });
        let expected = if filtered.iter().any(|x| x.is_finite()) {
            filtered
        } else {
            z
        };
        assert_eq!(expected, actor.scores(&s, true));
    }
}
