//! Cache all seven move activations per template in one byte. Weight-only
//! proposals touch just the changed columns. Every trial starts from the
//! published baseline. Close decisions fall back to exact summation order.
use super::*;
#[derive(Default)]
pub(super) struct Cache {
    policy: Policy,
    rows: Vec<Entry>,
}
struct Entry {
    at: usize,
    mask: Vec<u8>,
    v: [f64; 7],
}
fn changes(a: &Policy, b: &Policy) -> Vec<(usize, f64)> {
    assert_eq!(a.terms.len(), b.terms.len());
    a.terms
        .iter()
        .zip(&b.terms)
        .enumerate()
        .filter_map(|(i, (x, y))| {
            assert_eq!(x.template, y.template);
            (x.weight != y.weight).then_some((i, y.weight - x.weight))
        })
        .collect()
}
fn shifted(mut v: [f64; 7], mask: &[u8], changes: &[(usize, f64)]) -> [f64; 7] {
    for &(i, d) in changes {
        let mut hits = mask[i];
        while hits != 0 {
            v[hits.trailing_zeros() as usize] += d;
            hits &= hits - 1;
        }
    }
    v
}
impl Entry {
    fn build(item: &Item, old: &Policy) -> Self {
        let s = item.lesson.s;
        let moves = C4.moves(&s);
        let mut v = [0.; 7];
        let mask = old
            .terms
            .iter()
            .map(|t| {
                let mut bits = 0;
                for (j, &m) in moves.as_slice().iter().enumerate() {
                    let (x, y) = cell_of(&C4, C4.landing(&s, m));
                    if fits(&C4, &t.template, &s, x, y) {
                        bits |= 1 << j;
                        v[j] += t.weight;
                    }
                }
                bits
            })
            .collect();
        Self {
            at: item.at,
            mask,
            v,
        }
    }
    fn support(&self, l: &Lesson, v: &[f64; 7], p: &Policy) -> f64 {
        let s = &v[..l.share.len()];
        let j = first(s);
        if gap(s, j) > 1e-8 {
            return l.share[j];
        }
        let mut exact = [0.; 7];
        for (k, t) in p.terms.iter().enumerate() {
            for (i, x) in exact.iter_mut().enumerate().take(s.len()) {
                if self.mask[k] & (1 << i) != 0 {
                    *x += t.weight;
                }
            }
        }
        l.share[first(&exact[..s.len()])]
    }
}
impl Cache {
    pub(super) fn losses(
        &mut self,
        items: &[Item],
        old: &Policy,
        trial: &Policy,
    ) -> (Vec<f64>, usize) {
        let baseline = if self.rows.is_empty() {
            vec![]
        } else {
            changes(&self.policy, old)
        };
        let diff = changes(old, trial);
        self.policy = old.clone();
        let mut reads = 0;
        let mut losses = Vec::with_capacity(items.len());
        for (j, item) in items.iter().enumerate() {
            if self.rows.get(j).is_none_or(|r| r.at != item.at) {
                let e = Entry::build(item, old);
                reads += e.mask.len();
                if j == self.rows.len() {
                    self.rows.push(e)
                } else {
                    self.rows[j] = e
                }
            } else {
                let e = &mut self.rows[j];
                e.v = shifted(e.v, &e.mask, &baseline);
                reads += baseline.len();
            }
            let row = &self.rows[j];
            let v = shifted(row.v, &row.mask, &diff);
            reads += diff.len();
            losses.push(
                row.support(&item.lesson, &row.v, old) - row.support(&item.lesson, &v, trial),
            );
        }
        (losses, reads)
    }
}
