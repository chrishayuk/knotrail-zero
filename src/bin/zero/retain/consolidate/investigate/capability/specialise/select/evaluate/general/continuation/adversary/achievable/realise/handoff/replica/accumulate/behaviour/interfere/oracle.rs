//! Finite oracle for merging the recorded writes, starting from frozen A+B.
//! An unchanged counterexample is a certificate against every such extension.
use super::*;
fn compatible(a: &Patch, b: &Patch) -> bool {
    a.iter()
        .all(|&(k, v)| b.iter().all(|&(j, w)| k != j || v == w))
}
struct Study<'a> {
    lab: &'a Lab,
    protected: Vec<bool>,
    failures: Vec<Vec<Vec<usize>>>,
}
impl Study<'_> {
    fn defeats(&self, p: &Plan, lines: &[Vec<usize>], prior: &Plan) -> bool {
        lines.iter().all(|line| {
            line.iter().any(|&i| {
                let n = self.lab.node(i);
                p.act(&n.c) != prior.act(&n.c)
            })
        })
    }
    fn score(&self, p: &Plan) -> Option<usize> {
        let root = |r| self.lab.won(r, NONE, |_, n| p.act(&n.c));
        for (&x, &w) in self.lab.xs.iter().zip(&self.protected) {
            if w && !root(x) {
                return None;
            }
        }
        Some(
            self.lab
                .xs
                .iter()
                .zip(&self.protected)
                .filter(|&(&x, &w)| !w && root(x))
                .count(),
        )
    }
    fn pairs(&self) -> [usize; 6] {
        let mut stats = [0; 6];
        for (i, a) in self.lab.patches.iter().enumerate() {
            if self.failures[i].is_empty() {
                continue;
            }
            let first = apply_patch(ab(), a);
            for (j, b) in self.lab.patches.iter().enumerate() {
                if i == j || self.failures[j].is_empty() {
                    continue;
                }
                let agree = compatible(a, b);
                if agree && j < i {
                    continue;
                }
                stats[usize::from(!agree)] += 1;
                let p = apply_patch(first, b);
                if !self.defeats(&p, &self.failures[i], &first)
                    || !self.defeats(&p, &self.failures[j], &apply_patch(ab(), b))
                {
                    continue;
                }
                if let Some(g) = self.score(&p) {
                    if g > 0 {
                        stats[2 + usize::from(!agree)] += 1;
                        stats[4 + usize::from(!agree)] = stats[4 + usize::from(!agree)].max(g)
                    }
                }
            }
        }
        stats
    }
    fn survivors(&self) -> Vec<usize> {
        let mut ids: Vec<_> = (0..self.lab.patches.len()).collect();
        loop {
            let before = ids.clone();
            ids.retain(|&i| {
                let a = &self.lab.patches[i];
                let p = apply_patch(ab(), a);
                let mut possible = [0u16; CELLS];
                for &j in &before {
                    let b = &self.lab.patches[j];
                    if i != j && compatible(a, b) {
                        for &(k, v) in b {
                            possible[k] |= 1 << v
                        }
                    }
                }
                self.failures[i].iter().all(|line| {
                    line.iter().any(|&id| {
                        let c = self.lab.node(id).c;
                        let mut mask = possible[c.key];
                        while mask != 0 {
                            let v = mask.trailing_zeros() as u8;
                            mask &= mask - 1;
                            if pick(&c, v) != p.act(&c) {
                                return true;
                            }
                        }
                        false
                    })
                })
            });
            if ids.len() == before.len() {
                return ids;
            }
        }
    }
}
pub(super) fn run(d: &Dirs, s: u64) {
    let lab = Lab::new(s);
    let base = ab();
    let traces = lab
        .xs
        .iter()
        .map(|&x| lab.trace(x, &base))
        .collect::<Vec<_>>();
    let mut st = Study {
        lab: &lab,
        protected: traces.iter().map(|t| t.win).collect(),
        failures: vec![],
    };
    let mut covered = st.protected.clone();
    let mut w = log(d, &format!("fixed-{s}"), "id gain loss");
    for (i, e) in lab.patches.iter().enumerate() {
        let p = apply_patch(base, e);
        let mut bad = vec![];
        let mut g = 0;
        for (r, (&x, t)) in lab.xs.iter().zip(&traces).enumerate() {
            if t.ids.iter().all(|&k| {
                let c = lab.node(k).c;
                p.act(&c) == base.act(&c)
            }) {
                continue;
            }
            let win = lab.won(x, NONE, |_, n| p.act(&n.c));
            if win && !t.win {
                covered[r] = true;
                g += 1
            }
            if !win && t.win {
                bad.push(lab.defence(x, &p))
            }
        }
        writeln!(w, "{} {g} {}", i + 1, bad.len()).unwrap();
        st.failures.push(bad)
    }
    let ids = st.survivors();
    println!("{s} survivors {}", ids.len());
    let pairs = st.pairs();
    // Canonicalise the union of write sets. Unassigned cells retain the baseline.
    // Every patch differs from A+B at all its assigned cells.
    let mut states = BTreeSet::from([Vec::new()]);
    for &i in &ids {
        let add = &lab.patches[i];
        let mut more = vec![];
        for e in &states {
            if compatible(e, add) {
                let both = BTreeSet::from_iter(e.iter().chain(add).copied())
                    .into_iter()
                    .collect();
                more.push(both)
            }
        }
        states.extend(more);
        assert!(states.len() < 1_000_000, "raise exact search budget")
    }
    let mut valid = 0;
    let mut best = Vec::new();
    let mut peak = 0;
    for e in &states {
        if let Some(g) = st.score(&apply_patch(base, e)) {
            valid += 1;
            if g > peak || (g == peak && e.len() < best.len()) {
                peak = g;
                best = e.clone()
            }
        }
    }
    let chosen = apply_patch(base, &best);
    let entry = st.protected.iter().filter(|&&x| x).count();
    let total = lab
        .xs
        .iter()
        .filter(|&&x| stamp(x, |y, k| chosen.act(&lab.fetch(y, k).1.c)))
        .count();
    assert_eq!(total, entry + peak);
    let mut log=log(d,&format!("oracle-{s}"),"roots ab union damaging survivors states valid best pairs overwrites compensated overwritten best_pair best_overwrite sparse");
    writeln!(
        log,
        "{} {entry} {} {} {} {} {valid} {peak} {} {}",
        lab.xs.len(),
        covered.iter().filter(|&&x| x).count(),
        st.failures.iter().filter(|v| !v.is_empty()).count(),
        ids.len(),
        states.len(),
        pairs.map(|x| x.to_string()).join(" "),
        encode_plan(&chosen)
    )
    .unwrap();
}
