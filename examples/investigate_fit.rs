//! Train from partial orders over legal moves. The raw self-play stream plus
//! a per-position bit matrix is the entire training interface.
use knotrail_zero::{
    arena::cpu,
    game::C4,
    mind::Mind,
    policy::{cell_of, fits, softmax, Policy},
    rng::Rng,
};
use std::fs;
const ARMS: [&str; 9] = [
    "visits",
    "binary",
    "mean",
    "supported",
    "challenge",
    "uniform",
    "random",
    "info",
    "carry",
];

struct Row {
    game: usize,
    cols: Vec<u8>,
    hits: Vec<Vec<usize>>,
    visits: Vec<f64>,
}
fn observations(seed: u64, policy: &Policy) -> Vec<Row> {
    let source = fs::read_to_string(format!("work/zero-iii/path-{seed}.txt")).unwrap();
    let mut rows = vec![];
    for line in source.lines() {
        let f: Vec<_> = line.split_whitespace().collect();
        let game = f[0].parse().unwrap();
        if game >= 1024 {
            break;
        }
        for flip in [false, true] {
            let s = f[1].bytes().fold(C4.start(), |s, c| {
                C4.play(&s, if flip { b'6' - c } else { c - b'0' })
            });
            let actions = C4.moves(&s);
            let hits = actions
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
            let cols = actions
                .as_slice()
                .iter()
                .map(|&c| if flip { 6 - c } else { c })
                .collect();
            let n = actions.as_slice().len();
            let mut visits: Vec<_> = f[4 + n..4 + 2 * n]
                .iter()
                .map(|x| x.parse::<f64>().unwrap() / 511.)
                .collect();
            if flip {
                visits.reverse();
            }
            rows.push(Row {
                game,
                cols,
                hits,
                visits,
            });
        }
    }
    rows
}
fn gradient(z: &mut [f64], cols: &[u8], edges: u64) {
    let mut d = [0.; 7];
    let n = z.len();
    for (i, &a) in cols.iter().enumerate() {
        for (j, &b) in cols.iter().enumerate() {
            let included = ((edges >> (7 * a + b)) & 1) as f64;
            let g = included * (1. - z[i] + z[j]).max(0.) / ((n * (n - 1) / 2).max(1) as f64);
            d[i] -= g;
            d[j] += g;
        }
    }
    z.copy_from_slice(&d[..n]);
}
fn shuffle<T>(a: &mut [T], rng: &mut Rng) {
    for k in (1..a.len()).rev() {
        a.swap(k, rng.below(k + 1));
    }
}
fn fit(w: &mut [f64], rows: &[Row], targets: &[u64], visits: bool, seed: u64) {
    let mut order: Vec<_> = (0..rows.len()).collect();
    let mut rng = Rng::new(seed);
    shuffle(&mut order, &mut rng);
    let mut rng = Rng::new(seed);
    let mut m = vec![0.; w.len()];
    let mut v = vec![0.; w.len()];
    let mut grad = vec![0.; w.len()];
    let mut step = 0;
    for rate in [0.009, 0.0045] {
        shuffle(&mut order, &mut rng);
        for batch in order.chunks(128) {
            grad.fill(0.);
            for &idx in batch {
                let r = &rows[idx];
                let mut z = [0.; 7];
                let z = &mut z[..r.cols.len()];
                for (s, terms) in z.iter_mut().zip(&r.hits) {
                    *s = terms.iter().map(|&i| w[i]).sum();
                }
                if visits {
                    softmax(z);
                    for (a, b) in z.iter_mut().zip(&r.visits) {
                        *a -= b;
                    }
                } else {
                    gradient(z, &r.cols, targets[idx / 2]);
                }
                for (g, h) in z.iter().zip(&r.hits) {
                    for &i in h {
                        grad[i] += g;
                    }
                }
            }
            step += 1;
            let (c1, c2) = (1. - 0.9f64.powi(step), 1. - 0.999f64.powi(step));
            for i in 0..w.len() {
                let g = grad[i] / batch.len() as f64 + 1e-5 * w[i];
                m[i] = 0.9 * m[i] + (1. - 0.9) * g;
                v[i] = 0.999 * v[i] + (1. - 0.999) * g * g;
                w[i] -= rate * (m[i] / c1) / ((v[i] / c2).sqrt() + 1e-8);
            }
        }
    }
    assert!(w.iter().all(|x| x.is_finite()));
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
        for (i, t) in base.policy.terms.iter_mut().enumerate() {
            t.weight = parent.policy.terms.get(i).map_or(0., |p| {
                assert_eq!(p.template, t.template);
                p.weight
            });
        }
        let rows = observations(seed, &base.policy);
        for arm in ARMS {
            let mut w: Vec<_> = base.policy.terms.iter().map(|t| t.weight).collect();
            for stage in 1..=4 {
                let count = rows.partition_point(|r| r.game < stage * 256);
                let bytes = fs::read(format!("work/investigate/{arm}-{seed}-{stage}.bin")).unwrap();
                assert_eq!(bytes.len(), count * 4);
                let targets: Vec<_> = bytes
                    .as_chunks::<8>()
                    .0
                    .iter()
                    .map(|b| u64::from_le_bytes(*b))
                    .collect();
                let start = cpu();
                fit(
                    &mut w,
                    &rows[..count],
                    &targets,
                    arm == "visits",
                    seed + stage as u64 - 1,
                );
                let name = format!("{arm}-{width}-{seed}-{stage}");
                println!("{name} {count} {:.6}", cpu() - start);
                if stage == 4 || matches!(arm, "binary" | "supported" | "info" | "carry" | "visits")
                {
                    let mut m = base.clone();
                    for (t, &a) in m.policy.terms.iter_mut().zip(&w) {
                        t.weight = 0.5 * (t.weight + a);
                    }
                    if arm == "visits" && stage == 1 {
                        assert_eq!(
                            m.to_text(),
                            fs::read_to_string(format!("results/objectives/{name}.model")).unwrap()
                        );
                    }
                    fs::write(format!("results/investigate/{name}.model"), m.to_text()).unwrap();
                }
            }
        }
    }
}

#[test]
fn unresolved_moves_are_free() {
    let mut z = [0.1, 0.3, 2.];
    let edge = 1 << 4;
    gradient(&mut z, &[0, 4, 6], edge);
    assert!((z[0] + 0.4).abs() < 1e-12 && z[2] == 0.);
    let mut reflected = [2., 0.3, 0.1];
    gradient(&mut reflected, &[6, 4, 0], edge);
    reflected.reverse();
    assert_eq!(z, reflected);
    gradient(&mut z, &[0, 4, 6], 0);
    assert_eq!(z, [0.; 3]);
}
