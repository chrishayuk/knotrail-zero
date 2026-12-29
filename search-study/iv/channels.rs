//! Post-fit experiment. Each mask is learned offline, then held fixed.
use super::*;
type Weights = [f64; 27];
type Stage = Vec<Vec<(i8, i8, bool)>>;
struct Program {
    base: u64,
    stages: [Stage; 2],
}
fn offset(a: u8, y: i8, x: i8) -> u64 {
    let i = (a / 8) as i8 + y;
    let j = (a % 8) as i8 + x;
    if (0..8).contains(&i) && (0..8).contains(&j) {
        1u64 << (i * 8 + j)
    } else {
        0
    }
}
impl Program {
    fn read(k: usize) -> Self {
        let text =
            fs::read_to_string(format!("search-study/iv/results/channels/{k}.program")).unwrap();
        let mut t = text.lines();
        let base = t.next().unwrap().parse().unwrap();
        let mut stages: [Stage; 2] = Default::default();
        for line in t {
            let row: Vec<i8> = line
                .split_whitespace()
                .map(|x| x.parse().unwrap())
                .collect();
            assert_eq!(row.len() % 3, 1);
            stages[row[0] as usize].push(
                row[1..]
                    .chunks(3)
                    .map(|q| (q[0], q[1], q[2] == 1))
                    .collect(),
            );
        }
        Self { base, stages }
    }
    fn mask(&self, s: State, arm: usize) -> u64 {
        if arm == 0 {
            return 0;
        }
        if arm == 1 {
            return !0;
        }
        let mut known = self.base;
        for step in 0..[0, 0, 0, 1, 2, 64][arm] {
            let mut add = 0;
            let mut remaining = (s.mine | s.theirs) & !known;
            while remaining != 0 {
                let a = remaining.trailing_zeros() as u8;
                let same = if s.mine & (1 << a) != 0 {
                    s.mine
                } else {
                    s.theirs
                };
                if self.stages[step.min(1)].iter().any(|clause| {
                    clause.iter().all(|&(dy, dx, linked)| {
                        let b = offset(a, dy, dx);
                        if linked {
                            known & same & b != 0
                        } else {
                            b == 0
                        }
                    })
                }) {
                    add |= 1 << a
                }
                remaining &= remaining - 1;
            }
            if add == 0 {
                break;
            }
            known |= add;
        }
        known
    }
}
struct Candidate {
    prior: f64,
    features: Vec<usize>,
    target: f64,
}
impl Candidate {
    fn new(p: &CompiledPolicy, s: State, a: u8, mask: u64, target: f64) -> Self {
        let mut features = vec![];
        for j in 0i8..9 {
            let bit = offset(a, j / 3 - 1, j % 3 - 1);
            if bit & mask != 0 {
                features.push(
                    j as usize * 3
                        + if bit & s.mine != 0 {
                            1
                        } else if bit & s.theirs != 0 {
                            2
                        } else {
                            0
                        },
                );
            }
        }
        Self {
            prior: p.raw(&s, ENV.landing(&s, a)),
            features,
            target,
        }
    }
    fn score(&self, w: &Weights) -> f64 {
        self.features.iter().fold(self.prior, |x, &i| x + w[i])
    }
}
fn loss(batch: &[Vec<Candidate>], w: &Weights) -> (f64, Weights) {
    let mut grad = [0.; 27];
    let mut l = 0.;
    for row in batch {
        let z: Vec<_> = row.iter().map(|a| a.score(w)).collect();
        let m = z.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let logsum = m + z.iter().map(|x| (x - m).exp()).sum::<f64>().ln();
        for (a, x) in row.iter().zip(z) {
            l += a.target * (logsum - x);
            for &i in &a.features {
                grad[i] += (x - logsum).exp() - a.target;
            }
        }
    }
    (l / batch.len() as f64, grad)
}
fn entry(k: usize) -> CompiledPolicy {
    Policy::from_text(
        &fs::read_to_string(format!("search-study/iv/results/{}/4-1.policy", 671104 + k)).unwrap(),
    )
    .unwrap()
    .compile(&ENV)
}
pub fn lessons(k: usize) {
    let prog = Program::read(k);
    let p = entry(k);
    let raw = selfplay::self_play(
        &ENV,
        Side {
            kind: arena::Kind::Rollout,
            model: None,
            policy: None,
        },
        Past::NONE,
        &[],
        &Play {
            games: 64,
            sims: 512,
            warm: 12,
            wander: 0.05,
            threads: 1,
            prove: false,
            noise: None,
        },
        673101 + k as u64,
        0,
    );
    let mut roots = String::new();
    let mut weights = String::new();
    for arm in 0..6 {
        let mut fit = vec![];
        let mut valid = vec![];
        for r in &raw {
            if arm == 0 && ENV.ply(&r.s) == 16 {
                roots += &format!("{} {}\n", r.s.mine, r.s.theirs)
            }
            let ms = ENV.moves(&r.s);
            if ms.n < 2 {
                continue;
            }
            assert_eq!(r.visits.iter().sum::<u32>(), 511);
            let mask = prog.mask(r.s, arm);
            let row = ms
                .as_slice()
                .iter()
                .enumerate()
                .map(|(j, &a)| Candidate::new(&p, r.s, a, mask, r.visits[j] as f64 / 511.))
                .collect();
            if r.game < 48 {
                fit.push(row)
            } else {
                valid.push(row)
            }
        }
        let mut best = (f64::INFINITY, 0, [0.; 27]);
        let mut w = [0.; 27];
        for step in 0..=32 {
            let score = loss(&valid, &w).0;
            if score < best.0 {
                best = (score, step, w)
            }
            if arm == 0 {
                break;
            }
            let grad = loss(&fit, &w).1;
            for i in 0..27 {
                w[i] -= 2. * grad[i] / fit.len() as f64
            }
        }
        weights += &format!("{arm} {} {}", best.1, best.0);
        for x in best.2 {
            weights += &format!(" {x}")
        }
        weights.push(10 as char);
    }
    study::put(&format!("channels/{k}.roots"), roots);
    study::put(&format!("channels/{k}.weights"), weights);
}
pub fn matches(k: usize) {
    let p = entry(k);
    let prog = Program::read(k);
    let text = fs::read_to_string(format!("search-study/iv/results/channels/{k}.weights")).unwrap();
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let (id, prefix) = row.split_once(' ').unwrap();
        let key = id.parse::<u64>().unwrap();
        let mut start = ENV.start();
        for i in (0..prefix.len()).step_by(2) {
            let a = u8::from_str_radix(&prefix[i..i + 2], 16).unwrap();
            assert!(ENV.moves(&start).as_slice().contains(&a));
            start = ENV.play(&start, a);
        }
        let repeat = key >= 4000;
        for (arm, line) in text
            .lines()
            .chain(text.lines().last().filter(|_| repeat))
            .enumerate()
        {
            assert_eq!(
                arm.min(5),
                line.split_whitespace()
                    .next()
                    .unwrap()
                    .parse::<usize>()
                    .unwrap()
            );
            let w: Weights = line
                .split_whitespace()
                .skip(3)
                .map(|x| x.parse().unwrap())
                .collect::<Vec<_>>()
                .try_into()
                .unwrap();
            for seat in 0..2 {
                let mut s = start;
                let mut path = prefix.to_owned();
                let mut t = 0;
                while ENV.outcome(&s).is_none() {
                    let mut r = Rng::of(673201, key * 2 + seat, t);
                    let ms = ENV.moves(&s);
                    let a = if seat == t % 2 {
                        if ms.n == 1 {
                            ms.m[0]
                        } else {
                            let mask = prog.mask(s, if arm == 6 { 4 } else { arm });
                            let z: Vec<_> = ms
                                .as_slice()
                                .iter()
                                .map(|&a| Candidate::new(&p, s, a, mask, 0.).score(&w))
                                .collect();
                            let max = z.iter().copied().fold(f64::NEG_INFINITY, f64::max);
                            let top: Vec<_> = ms
                                .as_slice()
                                .iter()
                                .zip(z)
                                .filter(|(_, x)| *x == max)
                                .map(|(&a, _)| a)
                                .collect();
                            if arm == 0 {
                                assert_eq!(top, probes::tied(&p, s))
                            }
                            top[r.below(top.len())]
                        }
                    } else {
                        let mut search = mcts::Search::new(
                            ENV,
                            s,
                            mcts::Leaf::Rollout,
                            mcts::Config::new(30),
                            r,
                        );
                        search.run();
                        search.best().0
                    };
                    path += &format!("{a:02x}");
                    s = ENV.play(&s, a);
                    t += 1;
                }
                let z = ENV.outcome(&s).unwrap() as i32;
                let pts = 1 + if seat == t % 2 { z } else { -z };
                println!("{key},{arm},{seat},{pts},{path}");
            }
        }
    }
}
