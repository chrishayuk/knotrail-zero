//! Fixed feature learning from Zero experience only. No assessment file is read.
use knotrail_zero::{
    game::{State, C4},
    mind::Mind,
    policy::{cell_of, fits, softmax, Policy},
    rng::Rng,
    teach::{self, Cfg, Lesson},
};
use std::{collections::HashMap, fs};
const ARMS: [&str; 7] = [
    "visits", "prefer", "mass", "value", "separate", "joint", "adagrad",
];

struct Row {
    game: usize,
    s: State,
    visits: Vec<f64>,
    q: Vec<f64>,
    hits: Vec<Vec<usize>>,
}
fn load(seed: u64, policy: &Policy) -> (Vec<Row>, Vec<(usize, usize)>) {
    let games = fs::read_to_string(format!("work/zero-iii/path-{seed}.txt")).unwrap();
    let qs = fs::read_to_string(format!("work/objectives/q-{seed}.txt")).unwrap();
    assert_eq!(games.lines().count(), qs.lines().count());
    let mut names = HashMap::new();
    let mut rows = vec![];
    for (line, values) in games.lines().zip(qs.lines()) {
        let f: Vec<_> = line.split_whitespace().collect();
        let game = f[0].parse::<usize>().unwrap();
        if game >= 1024 {
            break;
        }
        let mut v = values.split_whitespace();
        assert_eq!(v.next(), Some(f[1]));
        let mut q: Vec<_> = v.map(|x| x.parse::<f64>().unwrap()).collect();
        let n = q.len();
        let mut visits: Vec<_> = f[4 + n..4 + 2 * n]
            .iter()
            .map(|x| x.parse::<f64>().unwrap() / 511.)
            .collect();
        assert!((visits.iter().sum::<f64>() - 1.).abs() < 1e-9);
        names.entry(f[1]).or_insert(rows.len());
        for flip in [false, true] {
            let s = f[1].bytes().fold(C4.start(), |s, c| {
                C4.play(&s, if flip { b'6' - c } else { c - b'0' })
            });
            assert_eq!(C4.moves(&s).as_slice().len(), n);
            let hits = C4
                .moves(&s)
                .as_slice()
                .iter()
                .map(|&c| {
                    let (x, y) = cell_of(&C4, C4.landing(&s, c));
                    policy
                        .terms
                        .iter()
                        .enumerate()
                        .filter_map(|(i, t)| fits(&C4, &t.template, &s, x, y).then_some(i))
                        .collect()
                })
                .collect();
            rows.push(Row {
                game,
                s,
                visits: visits.clone(),
                q: q.clone(),
                hits,
            });
            q.reverse();
            visits.reverse();
        }
    }
    let mut pairs = vec![];
    for line in fs::read_to_string(format!("results/structure/pairs-{seed}.txt"))
        .unwrap()
        .lines()
    {
        let f: Vec<_> = line.split_whitespace().collect();
        // Only use the two raw self-play identifiers, never an external label.
        for j in 0..2 {
            pairs.push((names[f[0]] + j, names[f[3]] + j));
        }
    }
    (rows, pairs)
}

fn logsum(z: &[f64]) -> f64 {
    let m = z.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    m + z.iter().map(|x| (x - m).exp()).sum::<f64>().ln()
}
fn derivative(arm: &str, z: &[f64], q: &[f64], visits: &[f64]) -> (f64, Vec<f64>) {
    let mut d = z.to_vec();
    let n = z.len() as f64;
    match arm {
        "visits" => {
            softmax(&mut d);
            for (x, t) in d.iter_mut().zip(visits) {
                *x -= t;
            }
        }
        "value" => {
            let mean = (z.iter().sum::<f64>() - 4. * q.iter().sum::<f64>()) / n;
            for (x, y) in d.iter_mut().zip(q) {
                *x = (*x - 4. * y - mean) / n;
            }
        }
        "prefer" => {
            d.fill(0.);
            for (i, &a) in q.iter().enumerate() {
                for (j, &b) in q.iter().enumerate() {
                    if a > b + 0.1 {
                        let g = (a - b) / (1. + (z[i] - z[j]).exp()) * 2. / (n * (n - 1.));
                        d[i] -= g;
                        d[j] += g;
                    }
                }
            }
        }
        "mass" | "separate" | "joint" | "adagrad" => {
            let cut = q.iter().copied().fold(f64::NEG_INFINITY, f64::max) - 0.1;
            let mut good = z.to_vec();
            for (x, &a) in good.iter_mut().zip(q) {
                if a < cut {
                    *x = f64::NEG_INFINITY;
                }
            }
            let loss = logsum(z) - logsum(&good);
            softmax(&mut d);
            softmax(&mut good);
            for (x, t) in d.iter_mut().zip(good) {
                *x -= t;
            }
            return (loss, d);
        }
        _ => unreachable!(),
    }
    (0., d)
}
impl Row {
    fn differentiate(&self, w: &[f64], arm: &str) -> (f64, Vec<f64>) {
        let z: Vec<f64> = self
            .hits
            .iter()
            .map(|h| h.iter().map(|&i| w[i]).sum())
            .collect();
        derivative(arm, &z, &self.q, &self.visits)
    }
    fn add(&self, grad: &mut [f64], d: &[f64], scale: f64) {
        for (hits, &a) in self.hits.iter().zip(d) {
            for &i in hits {
                grad[i] += a * scale;
            }
        }
    }
}
fn shuffle<T>(order: &mut [T], rng: &mut Rng) {
    for i in (1..order.len()).rev() {
        order.swap(i, rng.below(i + 1));
    }
}
fn fit(
    rows: &[Row],
    pairs: &[(usize, usize)],
    w: &mut [f64],
    arm: &str,
    seed: u64,
    subset: &[usize],
) {
    let mut order = subset.to_vec();
    let mut rng = Rng::new(seed);
    let mut step = 0;
    let mut m = vec![0.; w.len()];
    let mut v = vec![0.; w.len()];
    let mut grad = vec![0.; w.len()];
    for pass in 0..2 {
        shuffle(&mut order, &mut rng);
        let mut groups: Vec<_> = order.iter().map(|&i| (i, None)).collect();
        if matches!(arm, "joint" | "separate") {
            let mut extra = pairs.repeat(16);
            shuffle(&mut extra, &mut Rng::new(seed + 100 + pass));
            groups.extend(extra.into_iter().map(|(i, j)| (i, Some(j))));
        }
        for batch in groups.chunks(128) {
            grad.fill(0.);
            for &(i, j) in batch {
                let (loss, d) = rows[i].differentiate(w, arm);
                if let Some(j) = j {
                    let (other, dy) = rows[j].differentiate(w, arm);
                    // Smooth maximum of two set losses vs their arithmetic mean.
                    let alpha = if arm == "joint" {
                        1. / (1. + (other - loss).exp())
                    } else {
                        0.5
                    };
                    rows[i].add(&mut grad, &d, alpha);
                    rows[j].add(&mut grad, &dy, 1. - alpha);
                } else {
                    rows[i].add(&mut grad, &d, 1.);
                }
            }
            step += 1;
            let rate = 0.009 * (1. - pass as f64 / 2.);
            let (c1, c2) = (1. - 0.9f64.powi(step), 1. - 0.999f64.powi(step));
            for k in 0..w.len() {
                let g = grad[k] / batch.len() as f64 + 1e-5 * w[k];
                if arm == "adagrad" {
                    v[k] += g * g;
                    w[k] -= rate * 10. * g / (v[k].sqrt() + 1e-8);
                } else {
                    m[k] = 0.9 * m[k] + (1. - 0.9) * g;
                    v[k] = 0.999 * v[k] + (1. - 0.999) * g * g;
                    w[k] -= rate * (m[k] / c1) / ((v[k] / c2).sqrt() + 1e-8);
                }
            }
        }
    }
    assert!(w.iter().all(|v| v.is_finite()));
}
fn main() {
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let parent = Mind::from_text(include_str!("../results/championship/direct.model")).unwrap();
    for width in [480, 576] {
        let mut base = if width == 480 {
            parent.clone()
        } else {
            Mind::from_text(
                &fs::read_to_string(format!("results/structure/structural-{seed}.model")).unwrap(),
            )
            .unwrap()
        };
        assert_eq!(base.policy.terms.len(), width);
        for (i, t) in base.policy.terms.iter_mut().enumerate() {
            t.weight = parent.policy.terms.get(i).map_or(0., |x| {
                assert_eq!(t.template, x.template);
                x.weight
            });
        }
        let (rows, pairs) = load(seed, &base.policy);
        let initial: Vec<_> = base.policy.terms.iter().map(|t| t.weight).collect();
        for arm in ARMS {
            let mut w = initial.clone();
            let mut check = base.policy.clone();
            for stage in 1..=4 {
                let first = rows.partition_point(|r| r.game < (stage - 1) * 256);
                let last = rows.partition_point(|r| r.game < stage * 256);
                let stream = seed + stage as u64 - 1;
                // Rehearse a pair only after both members have arrived.
                let prior: Vec<_> = pairs
                    .iter()
                    .copied()
                    .filter(|&(i, j)| i < last && j < last)
                    .collect();
                let mut subset: Vec<_> = (first..last).collect();
                shuffle(&mut subset, &mut Rng::new(stream));
                let batch: Vec<_> = subset.iter().map(|&i| &rows[i]).collect();
                if arm == "visits" {
                    let lessons: Vec<_> = batch
                        .iter()
                        .map(|r| Lesson {
                            s: r.s,
                            share: r.visits.clone(),
                        })
                        .collect();
                    teach::fit(
                        &C4,
                        &mut check,
                        &lessons,
                        &Cfg {
                            passes: 2,
                            batch: 128,
                            rate: 0.009,
                            ..Cfg::new(2)
                        },
                        stream,
                    );
                }
                fit(&rows, &prior, &mut w, arm, stream, &subset);
                if arm == "visits" {
                    assert!(check.terms.iter().zip(&w).all(|(t, x)| t.weight == *x));
                }
                if stage == 4 || matches!(arm, "visits" | "mass") {
                    let mut m = base.clone();
                    for (i, t) in m.policy.terms.iter_mut().enumerate() {
                        t.weight = 0.5 * (initial[i] + w[i]);
                    }
                    let name = format!("{arm}-{width}-{seed}-{stage}");
                    fs::write(format!("results/objectives/{name}.model"), m.to_text()).unwrap();
                    println!("{name} {} {}", last / 2, prior.len() / 2);
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn derivative_matches_finite_differences() {
        let q = [0.85, 0.20, 0.91];
        let visits = [0.3, 0.2, 0.5];
        for arm in ARMS {
            let loss = |z: &[f64]| -> f64 {
                match arm {
                    "visits" => logsum(z) - visits.iter().zip(z).map(|(a, b)| a * b).sum::<f64>(),
                    "prefer" => {
                        // Both high-valued actions should beat the second one.
                        [0, 2]
                            .into_iter()
                            .map(|k| (q[k] - q[1]) * (z[1] - z[k]).exp().ln_1p() / 3.)
                            .sum()
                    }
                    "value" => {
                        let residual: Vec<_> = z.iter().zip(q).map(|(a, b)| a - 4. * b).collect();
                        let mean = residual.iter().sum::<f64>() / 3.;
                        residual.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / 6.
                    }
                    _ => logsum(z) - logsum(&[z[0], z[2]]),
                }
            };
            let z = [0.7, -0.2, -0.1];
            let (_, g) = derivative(arm, &z, &q, &visits);
            assert!(g.iter().sum::<f64>().abs() < 1e-10);
            for i in 0..3 {
                let mut plus = z;
                let mut minus = z;
                plus[i] += 1e-6;
                minus[i] -= 1e-6;
                assert!(
                    ((loss(&plus) - loss(&minus)) / 2e-6 - g[i]).abs() < 1e-8,
                    "{arm}"
                );
            }
        }
    }

    #[test]
    fn indifferent_sets_do_not_force_a_tie() {
        let (loss, g) = derivative("mass", &[1., -1., 20.], &[0.94, 0.99, 1.], &[]);
        assert_eq!(loss, 0.);
        assert_eq!(g, vec![0.; 3]);
        assert_eq!(derivative("prefer", &[2.], &[0.], &[]).1, vec![0.]);
    }
}
