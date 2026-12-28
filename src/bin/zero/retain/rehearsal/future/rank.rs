//! Fit within-pair differences, with no intercept. Each deployed ranker
//! excludes the entire seed on which its admissions will be assessed.
use super::*;
#[derive(Clone)]
struct Pair {
    seed: u64,
    g: usize,
    index: usize,
    rep: usize,
    dx: Features,
    dy: f64,
}
fn diff(a: Features, b: Features) -> Features {
    std::array::from_fn(|i| a[i] - b[i])
}
pub(super) fn dot(a: &Features, b: &Features) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}
fn pairs(dir: &ConfigDir) -> Vec<Pair> {
    let mut out = vec![];
    for seed in 1..=3 {
        for g in WINDOWS {
            let file = fs::read_to_string(format!("{}/pairs-{seed}-{g}.txt", dir.out)).unwrap();
            let rows: Vec<Vec<_>> = file
                .lines()
                .skip(1)
                .map(|s| s.split_whitespace().collect())
                .collect();
            assert_eq!(rows.len(), 4 * PAIRS);
            for (k, rows) in rows.as_chunks::<2>().0.iter().enumerate() {
                let index = k % PAIRS;
                let rep = k / PAIRS;
                for (j, row) in rows.iter().enumerate() {
                    assert_eq!(
                        &row[..3],
                        &[index.to_string(), rep.to_string(), j.to_string()]
                    );
                }
                let f = |r: usize, i: usize| rows[r][6 + i].parse::<f64>().unwrap();
                let x = |r| std::array::from_fn(|i| f(r, i));
                out.push(Pair {
                    seed,
                    g,
                    index,
                    rep,
                    dx: diff(x(0), x(1)),
                    dy: (f(0, DIM) - f(1, DIM)) / (4 * ROOTS) as f64,
                });
            }
        }
    }
    out
}
// Standardize differences by RMS. Penalty equals 10% of the diagonal.
pub(super) fn ridge(rows: &[(Features, f64)]) -> Features {
    assert!(!rows.is_empty());
    let scale: Features = std::array::from_fn(|i| {
        (rows.iter().map(|(x, _)| x[i] * x[i]).sum::<f64>() / rows.len() as f64)
            .sqrt()
            .max(1e-10)
    });
    let mut a = [[0.; DIM + 1]; DIM];
    for (x, y) in rows {
        for i in 0..DIM {
            for j in 0..DIM {
                a[i][j] += x[i] * x[j] / scale[i] / scale[j]
            }
            a[i][DIM] += x[i] * y / scale[i]
        }
    }
    for (i, row) in a.iter_mut().enumerate() {
        row[i] += 0.1 * rows.len() as f64
    }
    for i in 0..DIM {
        let pivot = a[i][i];
        assert!(pivot > 0.);
        for v in &mut a[i] {
            *v /= pivot;
        }
        let row = a[i];
        for (k, r) in a.iter_mut().enumerate() {
            if k != i {
                let factor = r[i];
                for (v, x) in r.iter_mut().zip(row) {
                    *v -= factor * x
                }
            }
        }
    }
    std::array::from_fn(|i| a[i][DIM] / scale[i])
}
pub(super) fn train(dir: &ConfigDir) -> [Features; 3] {
    let rows = pairs(dir);
    let mut f = assess::writer(
        &dir.out,
        "predictions",
        "seed g index rep predicted observed",
    );
    let mut models = assess::writer(&dir.out, "models", &format!("held_seed {COLS}"));
    std::array::from_fn(|i| {
        let held = i as u64 + 1;
        let train: Vec<_> = rows
            .iter()
            .filter(|r| r.seed != held)
            .map(|r| (r.dx, r.dy))
            .collect();
        let w = ridge(&train);
        writeln!(models, "{held} {}", fields(&w)).unwrap();
        for r in rows.iter().filter(|r| r.seed == held) {
            writeln!(
                f,
                "{held} {} {} {} {} {}",
                r.g,
                r.index,
                r.rep,
                dot(&w, &r.dx),
                r.dy
            )
            .unwrap()
        }
        w
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn swapping_both_sides_preserves_the_model() {
        let x = [1.; DIM];
        let y = [-1.; DIM];
        let a = ridge(&[(x, 0.4), (y, -0.3)]);
        let b = ridge(&[(y, -0.4), (x, 0.3)]);
        assert_eq!(a, b);
        assert!(dot(&a, &x) > 0.);
    }
}
