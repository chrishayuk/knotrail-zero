// Every legal-centred predicate is translated to a map of all 64 possible anchors.
// Index 0 is the first term from the first frozen history.
const NMAP: usize = 254;
#[derive(Clone, Copy)]
struct Probe {
    shift: i32,
    inside: u64,
}
impl Probe {
    fn new(y: i8, x: i8) -> Self {
        let inside = (0..64).fold(0u64, |mask, a| mask | ((offset(a, y, x) != 0) as u64) << a);
        Self {
            shift: y as i32 * 8 + x as i32,
            inside,
        }
    }
    fn read(self, x: u64) -> u64 {
        (if self.shift < 0 {
            x.wrapping_shl((-self.shift) as u32)
        } else {
            x.wrapping_shr(self.shift as u32)
        }) & self.inside
    }
}
struct Field {
    basic: Vec<Vec<(Probe, u8)>>,
    extra: Vec<Term>,
    transforms: [[Probe; 8]; 8],
}
impl Field {
    fn new(i: usize) -> Self {
        let p = Policy::from_text(
            &fs::read_to_string(format!("search-study/iv/results/{}/4-1.policy", 671104 + i))
                .unwrap(),
        )
        .unwrap();
        let basic = p
            .terms
            .iter()
            .map(|a| {
                assert_ne!(a.weight, 0.);
                a.template
                    .preds
                    .iter()
                    .map(|q| (Probe::new(q.dy, q.dx), q.mask))
                    .collect()
            })
            .collect();
        let transforms = std::array::from_fn(|i| {
            PROBES.map(|(dy, dx)| {
                let (y, x) = if i & 1 == 0 { (dy, dx) } else { (dx, dy) };
                Probe::new(
                    if i & 4 == 0 { -y } else { y },
                    if i & 2 == 0 { -x } else { x },
                )
            })
        });
        Self {
            basic,
            extra: policy_terms(i),
            transforms,
        }
    }
    fn fill(&self, s: State, mark: u64, result: &mut Vec<u64>) {
        let blank = !(s.mine | s.theirs);
        for terms in &self.basic {
            let mut v = !0u64;
            for &(p, m) in terms {
                let mut x = 0;
                for (flag, cells) in [(1, blank), (2, s.mine), (4, s.theirs)] {
                    if flag & m != 0 {
                        x |= cells
                    }
                }
                v &= p.read(x) | if m & 8 != 0 { !p.inside } else { 0 };
            }
            result.push(v);
        }
        let n = (!blank).count_ones();
        let gates = [true, n <= 32, n > 32, n <= 48, n > 48];
        let cells = [0, blank, s.mine, s.theirs, s.mine & mark, s.theirs & mark];
        for t in &self.extra {
            let mut active = 0;
            if gates[t.gate] && t.w != 0. {
                for v in &self.transforms {
                    let test = |i: usize, c: i8| {
                        if c == 0 {
                            !v[i].inside
                        } else {
                            v[i].read(cells[c as usize])
                        }
                    };
                    let first = test(t.i, t.c);
                    active |= if t.j < 0 {
                        first
                    } else {
                        first & test(t.j as usize, t.d)
                    };
                }
            }
            result.push(active);
        }
    }
}
pub fn maps() {
    use std::io::Write;
    let fields = [Field::new(0), Field::new(1), Field::new(2)];
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    for row in std::io::stdin().lines() {
        let line = row.unwrap();
        let mut it = line.split_whitespace().map(|v| v.parse().unwrap());
        let s = State {
            mine: it.next().unwrap(),
            theirs: it.next().unwrap(),
        };
        let mut result = Vec::with_capacity(NMAP);
        let mark = witness(s, 0, 64);
        for f in &fields {
            f.fill(s, mark, &mut result);
        }
        assert_eq!(result.len(), NMAP);
        for v in result {
            out.write_all(&v.to_le_bytes()).unwrap();
        }
    }
}
// One 8-byte instruction, followed by an f64 coefficient in the saved model.
// Directions are sorted by increasing linear address. The first four
// directions therefore visit high-numbered set bits before lower ones.
const RAYS: [(i8, i8); 8] = [
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
];
struct Atlas {
    ray: [[u64; 8]; 64],
    shifted: [[u64; 225]; 64],
}
impl Atlas {
    fn new() -> Self {
        Self {
            ray: std::array::from_fn(|i| {
                RAYS.map(|(y, x)| (1..8).fold(0, |acc, n| acc | offset(i as u8, y * n, x * n)))
            }),
            shifted: std::array::from_fn(|i| {
                std::array::from_fn(|v| offset(i as u8, (v / 15) as i8 - 7, (v % 15) as i8 - 7))
            }),
        }
    }
    fn response(&self, board: &[u64], buckets: &[u8; 24], m: usize, r: [u8; 8]) -> u8 {
        let [op, gate, loc, test, dir, delta, pool, _] = r;
        let pick = |i: u8| board[i as usize];
        let base = 1u64 << m;
        let target = pick(test);
        let mask = self.ray[m][dir as usize];
        let hits = mask & pick(loc);
        let first = |x: u64| {
            if dir < 4 {
                x & (1u64.wrapping_shl(63u32.wrapping_sub(x.leading_zeros())))
            } else {
                x & x.wrapping_neg()
            }
        };
        let bit = |v: u64| if target & v == 0 { 0u8 } else { 64 };
        let mut left = hits;
        let mut repeated = 0;
        while left != 0 {
            let at = first(left);
            if target & at != 0 {
                repeated = 64;
                break;
            }
            left ^= at;
        }
        // Keep the same work for every deployed rule, including the sham.
        let signals = std::hint::black_box([
            bit(base),
            buckets[pool as usize],
            target.count_ones() as u8,
            bit(self.shifted[m][delta as usize]),
            bit(first(hits)),
            repeated,
            bit(first(mask)),
        ]);
        signals[op as usize] * ((pick(gate) & base != 0) as u8)
    }
}
pub fn scan() {
    use std::io::{Read, Write};
    let atlas = Atlas::new();
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    let mut data = Vec::new();
    std::io::stdin().read_to_end(&mut data).unwrap();
    let size = u32::from_le_bytes(data[..4].try_into().unwrap()) as usize;
    let rules: Vec<[u8; 8]> = data[4..4 + 8 * size]
        .chunks_exact(8)
        .map(|r| r.try_into().unwrap())
        .collect();
    let mut input = &data[4 + size * 8..];
    let mut row = Vec::with_capacity(size);
    while !input.is_empty() {
        let mut board = [!0u64; NMAP + 1];
        let mut sum = [0u16; 24];
        let mut n = [0u16; 24];
        for (i, v) in board[..NMAP].iter_mut().enumerate() {
            *v = u64::from_le_bytes(input[..8].try_into().unwrap());
            input = &input[8..];
            sum[i % 24] += v.count_ones() as u16;
            n[i % 24] += 1;
        }
        let buckets = std::array::from_fn(|i| ((sum[i] + n[i] / 2) / n[i]) as u8);
        let count = input[0] as usize;
        for &m in &input[1..=count] {
            row.clear();
            for &r in &rules {
                row.push(atlas.response(&board, &buckets, m as usize, r));
            }
            out.write_all(&row).unwrap();
        }
        input = &input[count + 1..];
    }
}
