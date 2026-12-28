//! Learn on self-play only. The two students produce separate gradient estimates.
//! Each dictionary index still owns exactly one vector of five frozen weights.
use super::*;
const CELLS: usize = 36;
const STRIDE: usize = NONE + 1;
type Scores = [[f64; 5]; 7];
fn choose(rows: Scores, high: bool) -> [u8; 5] {
    std::array::from_fn(|i| {
        let mut best = f64::NEG_INFINITY;
        let mut col = 0;
        for (j, row) in rows.iter().enumerate() {
            if row[i] > best || (high && row[i] == best) {
                best = row[i];
                col = j as u8;
            }
        }
        col
    })
}
fn proposals(p: &Shared, x: State, arm: usize, flags: &[bool]) -> [u8; 5] {
    let y = reflect(x);
    let mut left = diagnose::scores(p, x);
    if arm == 4 {
        // Move half of each opted-in template's original contribution to its reflection.
        for &m in C4.moves(&x).as_slice() {
            let r = &mut left[m as usize];
            for (z, col, sign) in [(x, m, -0.5), (y, 6 - m, 0.5)] {
                p.a.b.dict.active_at(&C4, &z, col, |i| {
                    if flags[i] {
                        for (a, w) in r.iter_mut().zip(p.a.b.weights[i]) {
                            *a += sign * w
                        }
                    }
                })
            }
        }
    } else {
        let right = diagnose::scores(p, y);
        let ratio = [0., 9., 3., 1.][arm];
        for (r, v) in left.iter_mut().zip(right.into_iter().rev()) {
            for (a, b) in r.iter_mut().zip(v) {
                *a = ratio * *a + b
            }
        }
    }
    choose(left, x > y)
}
fn cell(a: &Options, b: &Options) -> usize {
    let vote = |v: &Options| (v.key % 32).count_ones() as usize;
    6 * vote(a) + vote(b)
}
pub(super) struct Player {
    pub p: Shared,
    base: Plan,
    flags: Vec<bool>,
    gate: [[usize; 2]; CELLS],
}
impl Player {
    fn new(s: u64) -> Self {
        Self {
            p: bank(s),
            base: ab(),
            flags: vec![],
            gate: [[3; 2]; CELLS],
        }
    }
    fn options(&self, x: State, k: usize, arm: usize) -> Options {
        if arm == 0 {
            self.p.options(x, k)
        } else {
            self.p
                .options_with(x, k, false, Some(proposals(&self.p, x, arm, &self.flags)))
        }
    }
    pub fn load(d: &Dirs, s: u64) -> Self {
        let mut v = Self::new(s);
        let data = fs::read_to_string(format!("{}/rules/{s}-sharing.txt", d.out)).unwrap();
        let mut lines = data.lines();
        v.flags = lines
            .next()
            .unwrap()
            .bytes()
            .map(|b| match b {
                b'0' => false,
                b'1' => true,
                _ => panic!(),
            })
            .collect();
        assert_eq!(v.flags.len(), v.p.a.b.weights.len());
        for row in &mut v.gate {
            let mut b = lines.next().unwrap().bytes();
            *row = std::array::from_fn(|_| usize::from(b.next().unwrap() - b'0'));
            assert!(row[0] <= 3 && matches!(row[1], 0 | 3) && b.next().is_none())
        }
        assert!(lines.next().is_none());
        v
    }
    pub fn act(&self, name: &str, x: State, k: usize) -> Move {
        let opt = |arm| self.options(x, k % STRIDE, arm);
        let fixed = |arm| self.base.act(&opt(arm));
        match name {
            "ab" => fixed(0),
            "ten" => fixed(1),
            "quarter" => fixed(2),
            "shared" => fixed(3),
            "template" => fixed(4),
            "frame" | "canonical" => {
                let lock = name == "frame";
                let flip = if lock && k >= STRIDE {
                    k >= 2 * STRIDE
                } else {
                    x > reflect(x)
                };
                let v = if flip { reflect(x) } else { x };
                let (m, j) = self.base.act(&self.options(v, k % STRIDE, 3));
                (
                    if flip { 6 - m } else { m },
                    if lock {
                        j + STRIDE * (1 + usize::from(flip))
                    } else {
                        j
                    },
                )
            }
            "adaptive" | "route" | "hold" => {
                let lock = name == "hold";
                if lock && k >= STRIDE {
                    let (m, j) = fixed(if k >= 2 * STRIDE { 3 } else { 0 });
                    return (m, j + k / STRIDE * STRIDE);
                }
                let (a, b) = (opt(0), opt(3));
                let arm = self.gate[cell(&a, &b)][usize::from(name != "adaptive")];
                let (m, j) = match arm {
                    0 => self.base.act(&a),
                    3 => self.base.act(&b),
                    _ => fixed(arm),
                };
                (
                    m,
                    if lock {
                        j + STRIDE * (1 + usize::from(arm == 3))
                    } else {
                        j
                    },
                )
            }
            _ => panic!("unknown player"),
        }
    }
}
pub(super) fn lessons(d: &Dirs, s: u64, kind: &str) -> Vec<(State, Vec<f64>)> {
    let raw = fs::read_to_string(format!("{}/{kind}-{s}", d.work)).unwrap();
    assert_eq!(raw.lines().count(), 12800);
    raw.lines()
        .map(|line| {
            let mut a = line.split_whitespace();
            let x = State {
                mine: a.next().unwrap().parse().unwrap(),
                theirs: a.next().unwrap().parse().unwrap(),
            };
            (x, a.map(|w| w.parse().unwrap()).collect())
        })
        .collect()
}
// Directional derivative of visit log likelihood at one quarter sharing.
// Each unique board votes once per student. Never feed in exam results.
fn gradient(p: &Shared, x: State, target: &[f64], grad: &mut [f64]) {
    let y = reflect(x);
    let (a, b) = (diagnose::scores(p, x), diagnose::scores(p, y));
    let legal = C4.moves(&x);
    assert_eq!(legal.as_slice().len(), target.len());
    let mut scores = [[0.; 5]; 7];
    let mut sum = [0.; 5];
    for &m in legal.as_slice() {
        let j = m as usize;
        for (i, v) in sum.iter_mut().enumerate() {
            let z = (0.75 * a[j][i] + 0.25 * b[6 - j][i]).exp();
            scores[j][i] = z;
            *v += z;
        }
    }
    for (&m, &t) in legal.as_slice().iter().zip(target) {
        let diff: [f64; 5] = std::array::from_fn(|j| t - scores[m as usize][j] / sum[j]);
        for (z, col, sign) in [(x, m, -1.), (y, 6 - m, 1.)] {
            p.a.b.dict.active_at(&C4, &z, col, |i| {
                grad[i] += sign
                    * diff
                        .iter()
                        .zip(p.a.b.weights[i])
                        .map(|(a, b)| a * b)
                        .sum::<f64>();
            });
        }
    }
}
pub(super) fn fit(d: &Dirs, s: u64) {
    let mut v = Player::new(s);
    let mut estimates = [vec![], vec![]];
    let mut roots = BTreeSet::new();
    let mut stats = [[0usize; 5]; CELLS];
    for (i, kind) in ["plain", "tied"].iter().enumerate() {
        let mut seen = HashSet::new();
        estimates[i] = vec![0.; v.p.a.b.weights.len()];
        let mut count = 0;
        for (x, t) in lessons(d, s, kind) {
            if !seen.insert(canonical(x)) {
                continue;
            }
            gradient(&v.p, x, &t, &mut estimates[i]);
            if count >= 768 || C4.ply(&x) < 22 || !roots.insert(canonical(x)) {
                continue;
            }
            let a = v.options(x, NONE, 0);
            let b = v.options(x, NONE, 3);
            let r = &mut stats[cell(&a, &b)];
            count += 1;
            r[0] += 1;
            for (j, n) in r[1..].iter_mut().enumerate() {
                *n += usize::from(stamp(x, |y, k| v.base.act(&v.options(y, k, j))))
            }
        }
    }
    let mut terms = log(d, &format!("terms-{s}"), "id plain tied share");
    for (i, (&a, &b)) in estimates[0].iter().zip(&estimates[1]).enumerate() {
        assert!(a.is_finite() && b.is_finite());
        let share = !(a < 0. && b < 0.);
        v.flags.push(share);
        writeln!(terms, "{i} {a:.8} {b:.8} {}", usize::from(share)).unwrap()
    }
    let mut table = log(
        d,
        &format!("fit-{s}"),
        "cell roots ab ten quarter shared adaptive route",
    );
    let mut f =
        BufWriter::new(fs::File::create(format!("{}/rules/{s}-sharing.txt", d.out)).unwrap());
    writeln!(
        f,
        "{}",
        v.flags
            .iter()
            .map(|&b| if b { '1' } else { '0' })
            .collect::<String>()
    )
    .unwrap();
    for (i, row) in stats.iter().enumerate() {
        let best = (0..4).max_by_key(|&j| row[j + 1]).unwrap();
        let arm = if row[best + 1] > row[4] + 1 { best } else { 3 };
        let route = if row[1] > row[4] + 1 { 0 } else { 3 };
        writeln!(
            table,
            "{i} {} {arm} {route}",
            row.map(|x| x.to_string()).join(" ")
        )
        .unwrap();
        writeln!(f, "{arm}{route}").unwrap()
    }
}
pub(super) fn exclude(d: &Dirs) {
    let mut seen = blocked(d);
    assert_eq!(seen.len(), 7_117_554);
    for s in ALL {
        for kind in ["plain", "tied"] {
            for (x, _) in lessons(d, s, kind) {
                seen.insert(canonical(x));
            }
        }
    }
    let mut sorted = seen.into_iter().collect::<Vec<_>>();
    sorted.sort_unstable();
    let mut mask = BufWriter::new(fs::File::create(format!("{}/mask", d.work)).unwrap());
    for x in sorted {
        mask.write_all(&x.mine.to_le_bytes()).unwrap();
        mask.write_all(&x.theirs.to_le_bytes()).unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shared_scores_and_locked_frame_match_their_reference() {
        let v = Player::new(102);
        let mut r = Rng::of(241200, 0, 0);
        for _ in 0..8 {
            let mut x = C4.start();
            while C4.outcome(&x).is_none() {
                let k = r.below(STRIDE);
                let y = reflect(x);
                let a = v.act("shared", x, k);
                assert_eq!(a, v.base.act(&shared(&v.p, x, k)));
                assert_eq!(v.act("ab", x, k), v.base.act(&v.p.options(x, k)));
                let (m, j) = v.act("frame", x, k + STRIDE);
                let (n, u) = v.act("frame", y, k + 2 * STRIDE);
                assert_eq!((m, j), (a.0, a.1 + STRIDE));
                assert_eq!((6 - n, u), (m, j + STRIDE));
                for name in ["ten", "quarter"] {
                    let q = v.act(name, x, k);
                    assert!(C4.moves(&x).as_slice().contains(&q.0));
                }
                let moves = C4.moves(&x);
                x = C4.play(&x, moves.as_slice()[r.below(moves.as_slice().len())])
            }
        }
    }
}
