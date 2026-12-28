//! Joint non-neural policy fitting. Set membership changes the objective,
//! never the order of moves, examples, passes or weight updates.
use super::*;

/// The derivative of size × log-mean-exp of per-decision losses. Every
/// group carries its original mass. A singleton gives ordinary cross entropy.
fn factors(loss: &[f64], groups: &[Vec<usize>]) -> Vec<f64> {
    let mut mass = vec![0.; loss.len()];
    for ids in groups {
        let high = ids
            .iter()
            .map(|&i| loss[i])
            .fold(f64::NEG_INFINITY, f64::max);
        let mut total = 0.;
        for &i in ids {
            mass[i] = ((loss[i] - high) * 2.).exp();
            total += mass[i];
        }
        for &i in ids {
            mass[i] *= ids.len() as f64 / total
        }
    }
    mass
}
/// Fit one known historical action per observation. The groups must be
/// a partition of the rows, including duplicates as separate rows.
pub fn fit(
    game: &Game,
    policy: &mut Policy,
    ls: &[Lesson],
    groups: &[Vec<usize>],
    passes: usize,
    rate: f64,
) {
    assert!(!ls.is_empty() && groups.iter().all(|g| !g.is_empty()));
    let mut ids: Vec<_> = groups.iter().flatten().copied().collect();
    ids.sort_unstable();
    assert!(ids.into_iter().eq(0..ls.len()));
    let f = Fitting::new(game, policy, ls, 1);
    let mut w = weights(policy);
    let mut p = vec![];
    let mut probs = vec![0.; f.share.len()];
    let mut losses = vec![0.; ls.len()];
    let mut grad = vec![0.; w.len()];
    let mut rms = vec![0.; w.len()];
    for step in 0..passes {
        for (i, loss) in losses.iter_mut().enumerate() {
            f.chances(&w, i, &mut p);
            let range = f.moves(i);
            let y = first(&f.share[range.clone()]);
            assert_eq!(f.share[range.start + y], 1.);
            *loss = -p[y].max(1e-100).ln();
            probs[range].copy_from_slice(&p);
        }
        let mass = factors(&losses, groups);
        grad.fill(0.);
        for (i, a) in mass.iter().enumerate() {
            for j in f.moves(i) {
                let d = a * (probs[j] - f.share[j]) / ls.len() as f64;
                for &t in f.terms(j) {
                    grad[t as usize] += d
                }
            }
        }
        for (i, x) in w.iter_mut().enumerate() {
            rms[i] += grad[i] * grad[i];
            *x -=
                rate * (1. - 0.5 * step as f64 / passes as f64) * grad[i] / (rms[i].sqrt() + 1e-6);
        }
    }
    for (t, x) in policy.terms.iter_mut().zip(w) {
        t.weight = x
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn same_mass_different_relationships() {
        let loss = [0., 1., 1., 0.];
        let a = factors(&loss, &[vec![0, 1], vec![2, 3]]);
        assert!(a[1] > a[0] && (a.iter().sum::<f64>() - 4.).abs() < 1e-12);
        assert_eq!(factors(&loss, &[vec![0, 3], vec![1, 2]]), [1.; 4]);
        assert_eq!(
            factors(&loss, &[vec![0], vec![1], vec![2], vec![3]]),
            [1.; 4]
        );
    }
}
