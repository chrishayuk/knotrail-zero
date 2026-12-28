//! Only evaluation imports the unrestricted solver. The directional
//! comparison is within a menu, so an easy position cannot compensate for
//! choosing the wrong move on a difficult one.
use super::*;
use knotrail_zero::solve::Solver;
pub(super) struct Label {
    game: Option<bool>,
    bank: bool,
    direct: bool,
    restored: bool,
    probs: [f64; 5],
}
pub(super) type Examples = Vec<Label>;
pub(super) fn labels(a: &Agent, heads: &[Rule; 5], x: State, k: usize) -> Examples {
    let menu = a.menu(x, k);
    if menu.options.len() < 2 {
        return vec![];
    }
    let mut solver = Solver::new(C4, 4_000_000);
    menu.options
        .iter()
        .map(|c| {
            let game = solver.solve(&C4.play(&x, c.action.0)).map(|v| v == -1);
            let bank = panels::acceptable(&a.b, x, c.action.0);
            let direct = prove(x, k, &mut 5_000_000, &|y, j| {
                if x == y {
                    c.action
                } else {
                    a.entry.act(&a.b, y, j)
                }
            })
            .unwrap();
            assert!(!direct || bank);
            assert!(!bank || game != Some(false));
            let mut probs = heads.each_ref().map(|h| c.probability(&h.weights));
            // Put the conditional risk on the same success scale.
            probs[3] = 1. - probs[3];
            Label {
                game,
                bank,
                direct,
                restored: false,
                probs,
            }
        })
        .collect()
}
// The opening may still be fine. Follow one concrete refutation to
// the first action that makes a complete specialist win impossible.
pub(super) fn exit(a: &Agent, heads: &[Rule; 5], root: State) -> (usize, Examples) {
    let (mut x, mut k) = (root, NONE);
    let act = |s, j| a.entry.act(&a.b, s, j);
    for t in 1..=21 {
        let (m, next) = act(x, k);
        if !panels::acceptable(&a.b, x, m) {
            let mut options = labels(a, heads, x, k);
            let menu = a.menu(x, k);
            for (result, c) in options.iter_mut().zip(menu.options) {
                result.restored = result.direct
                    && prove(root, NONE, &mut 5_000_000, &|s, j| {
                        if s == x && j == k {
                            c.action
                        } else {
                            act(s, j)
                        }
                    })
                    .unwrap();
            }
            assert!(options.iter().any(|c| c.bank));
            return (t, options);
        }
        let y = C4.play(&x, m);
        x = C4
            .moves(&y)
            .as_slice()
            .iter()
            .map(|&r| C4.play(&y, r))
            .find(|&z| !prove(z, next, &mut 5_000_000, &act).unwrap())
            .unwrap();
        k = next
    }
    unreachable!()
}
#[derive(Default)]
struct Measure {
    pts: Vec<(f64, bool)>,
    pairs: [usize; 3],
    squared: f64,
    sum: f64,
}
// The AUC numerator is stored in half units, stratified by history
// and draw. Ties receive half credit in both rankings.
impl Measure {
    fn add(&mut self, obs: &[(f64, bool)]) {
        for &(q, ok) in obs {
            self.pts.push((q, ok));
            self.squared += (q - f64::from(ok)).powi(2);
            self.sum += q;
            if ok {
                for &(v, other) in obs {
                    if !other {
                        self.pairs[if q > v {
                            0
                        } else if q == v {
                            1
                        } else {
                            2
                        }] += 1;
                    }
                }
            }
        }
    }
    fn write(&mut self, name: &str, f: &mut impl Write) {
        self.pts.sort_by(|a, b| a.0.total_cmp(&b.0));
        let (mut hit, mut miss, mut auc2) = (0usize, 0usize, 0usize);
        let mut bins = [[0usize; 2]; 10];
        for group in self.pts.chunk_by(|a, b| a.0 == b.0) {
            let pos = group.iter().filter(|(_, v)| *v).count();
            let neg = group.len() - pos;
            let row = &mut bins[((10. * group[0].0) as usize).min(9)];
            row[0] += pos;
            row[1] += neg;
            auc2 += pos * (2 * miss + neg);
            miss += neg;
            hit += pos;
        }
        let [w, t, l] = self.pairs;
        let histogram = bins
            .iter()
            .map(|[p, n]| format!("{p},{n}"))
            .collect::<Vec<_>>()
            .join(" ");
        writeln!(
            f,
            "{name} {hit} {miss} {auc2} {w} {t} {l} {:.10} {:.10} {histogram}",
            self.squared, self.sum
        )
        .unwrap();
    }
}
pub(super) const COLUMNS:&str="history cohort target estimate yes no auc2 better tied worse brier_sum forecast_sum deciles_yes,no";
pub(super) fn report<'a>(
    s: u64,
    cohort: &str,
    rows: impl Iterator<Item = &'a Examples>,
    f: &mut impl Write,
) {
    let rows: Vec<_> = rows.filter(|r| !r.is_empty()).collect();
    for name in [
        "game",
        "bank",
        "execution",
        "bank_if_game",
        "execution_if_bank",
    ] {
        for (i, method) in HEADS.iter().enumerate() {
            let mut m = Measure::default();
            for row in &rows {
                let sample: Vec<_> = row
                    .iter()
                    .filter_map(|c| {
                        let truth = match name {
                            "game" => c.game?,
                            "bank" => c.bank,
                            "execution" => c.direct,
                            "bank_if_game" if c.game == Some(true) => c.bank,
                            "execution_if_bank" if c.bank => c.direct,
                            _ => return None,
                        };
                        Some((c.probs[i], truth))
                    })
                    .collect();
                m.add(&sample);
            }
            m.write(&format!("{s} {cohort} {name} {method}"), f);
        }
    }
}
#[test]
fn same_menu_pairs_do_not_cross_position_boundaries() {
    let mut v = Measure::default();
    v.add(&[(0.5, true), (0.5, false), (0.1, false)]);
    v.add(&[(0.2, true), (0.6, false)]);
    assert_eq!(v.pairs, [1, 1, 1]);
    let mut f = Vec::new();
    v.write("test", &mut f);
    // Two positives. Each beats 0.1, one ties 0.5.
    assert!(String::from_utf8(f)
        .unwrap()
        .starts_with("test 2 3 5 1 1 1 "));
}

// Changing the first bank exit is a hindsight intervention. A winning
// continuation from there need not cover the other defences at the root.
pub(super) fn repairs<'a>(
    s: u64,
    cohort: &str,
    rows: impl Iterator<Item = &'a Examples>,
    out: &mut impl Write,
) {
    let rows: Vec<_> = rows.collect();
    for (i, name) in HEADS.into_iter().chain(["any"]).enumerate() {
        let mut counts = [0usize; 3];
        for row in &rows {
            let best = if i == HEADS.len() {
                row.iter().max_by_key(|r| (r.restored, r.direct, r.bank))
            } else {
                row.iter().max_by(|l, r| l.probs[i].total_cmp(&r.probs[i]))
            }
            .unwrap();
            for (c, v) in counts
                .iter_mut()
                .zip([best.bank, best.direct, best.restored])
            {
                *c += usize::from(v)
            }
        }
        let [b, e, r] = counts;
        writeln!(out, "{s} {cohort} {name} {} {b} {e} {r}", rows.len()).unwrap()
    }
}
