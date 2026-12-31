fn offset(a: u8, y: i8, x: i8) -> u64 {
    let i = (a / 8) as i8 + y;
    let j = (a % 8) as i8 + x;
    if (0..8).contains(&i) && (0..8).contains(&j) {
        1u64 << (i * 8 + j)
    } else {
        0
    }
}
struct Term {
    gate: usize,
    w: f64,
    i: usize,
    c: i8,
    j: i8,
    d: i8,
}
const PROBES: [(i8, i8); 8] = [
    (0, 1),
    (1, 1),
    (0, 2),
    (1, 2),
    (2, 2),
    (0, 3),
    (1, 3),
    (0, 4),
];
fn adjust(s: State, a: u8, mask: u64, terms: &[Term], prior: f64) -> f64 {
    let mut views = [[0i8; 8]; 8];
    for (i, view) in views.iter_mut().enumerate() {
        for (q, &(dy, dx)) in view.iter_mut().zip(&PROBES) {
            let (y, x) = if i & 1 == 0 { (dy, dx) } else { (dx, dy) };
            let b = offset(
                a,
                if i & 4 == 0 { -y } else { y },
                if i & 2 == 0 { -x } else { x },
            );
            *q = if b == 0 {
                0
            } else if b & s.mine != 0 {
                2
            } else if b & s.theirs != 0 {
                3
            } else {
                1
            };
            if mask & b != 0 {
                *q += 2
            }
        }
    }
    let n = (s.mine | s.theirs).count_ones();
    let active = [true, n <= 32, n > 32, n <= 48, n > 48];
    let test = |q: i8, c: i8| q == c || (q >= 4 && q - 2 == c);
    terms
        .iter()
        .filter(|t| active[t.gate])
        .fold(prior, |sum, t| {
            let count = views
                .iter()
                .filter(|v| test(v[t.i], t.c) && (t.j < 0 || test(v[t.j as usize], t.d)))
                .count();
            sum + t.w * (count as f64 / 8.)
        })
}
fn policy_terms(k: usize) -> Vec<Term> {
    CONSUMER[k]
        .lines()
        .filter(|s| s.starts_with("1 "))
        .map(|s| {
            let v: Vec<_> = s.split_whitespace().collect();
            Term {
                gate: v[1].parse().unwrap(),
                w: v[2].parse().unwrap(),
                i: v[3].parse().unwrap(),
                c: v[4].parse().unwrap(),
                j: v[5].parse().unwrap(),
                d: v[6].parse().unwrap(),
            }
        })
        .collect()
}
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
        let p = Policy::from_text(BASE[i]).unwrap();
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
