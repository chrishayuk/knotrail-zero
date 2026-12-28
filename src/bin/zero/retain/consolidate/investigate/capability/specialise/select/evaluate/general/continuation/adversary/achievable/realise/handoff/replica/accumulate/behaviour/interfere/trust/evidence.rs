use super::*;
fn episodes(s: u64) -> HashMap<State, usize> {
    let xs = read_states(&format!("work/specialise/teacher-{s}-500/boards"));
    assert_eq!(xs.len(), 64000);
    let mut ids = HashMap::new();
    let mut game = 0;
    for (i, &x) in xs.iter().enumerate() {
        if matches!(i % 128, 0 | 96) || !child(xs[i - 1], x) {
            game += 1
        }
        ids.entry(canonical(x)).or_insert(game);
    }
    ids
}
fn child(a: State, b: State) -> bool {
    b.mine == a.theirs && (a.mine & b.theirs) == a.mine && (a.mine ^ b.theirs).count_ones() == 1
}
fn close(a: State, b: State) -> bool {
    let b = if (a.mine | a.theirs).count_ones() % 2 != (b.mine | b.theirs).count_ones() % 2 {
        b.turned()
    } else {
        b
    };
    [b, reflect(b)]
        .iter()
        .any(|y| ((a.mine ^ y.mine) | (a.theirs ^ y.theirs)).count_ones() <= 4)
}
struct Witness {
    root: State,
    game: usize,
    sites: BTreeSet<State>,
}
fn families(ws: &[Witness]) -> usize {
    let mut group: Vec<_> = (0..ws.len()).collect();
    for (i, w) in ws.iter().enumerate() {
        for (j, v) in ws[..i].iter().enumerate() {
            if group[i] != group[j]
                && (v.game == w.game || close(w.root, v.root) || !v.sites.is_disjoint(&w.sites))
            {
                let (a, b) = (group[i], group[j]);
                for g in &mut group {
                    if *g == a {
                        *g = b
                    }
                }
            }
        }
    }
    group.into_iter().collect::<BTreeSet<_>>().len()
}
#[derive(Default)]
struct Evidence {
    wins: Vec<Witness>,
    harm: usize,
}
struct Population {
    xs: Vec<State>,
    base: Vec<bool>,
    full: Vec<bool>,
    ev: Vec<Evidence>,
}
impl Population {
    fn measure(st: &Study, xs: Vec<State>, ids: Option<&HashMap<State, usize>>) -> Self {
        let mut ev: Vec<Evidence> = (0..st.labels.len()).map(|_| Evidence::default()).collect();
        let mut base = vec![];
        let mut full = vec![];
        for (i, &x) in xs.iter().enumerate() {
            st.memo.borrow_mut().clear();
            let b = st.win(x, |_| false);
            let f = st.win(x, |_| true);
            base.push(b);
            full.push(f);
            if b == f {
                continue;
            }
            // Reverse proof traversal can visit other branches. An irrelevant leaf
            // cannot pass the global leave-one-out test.
            let mut touched = BTreeMap::<usize, BTreeSet<State>>::new();
            for (&(site, _), a) in st.memo.borrow().iter() {
                if let Some(id) = a.id.filter(|_| a.edit != a.base) {
                    touched.entry(id).or_default().insert(canonical(site));
                }
            }
            for (id, sites) in touched {
                if st.win(x, |j| j != id) != f {
                    if f {
                        ev[id].wins.push(Witness {
                            root: x,
                            game: ids.map_or(i, |m| m[&canonical(x)]),
                            sites,
                        })
                    } else {
                        ev[id].harm += 1
                    }
                }
            }
        }
        Self { xs, base, full, ev }
    }
    fn score(
        &self,
        st: &Study,
        keep: &[bool],
        name: &str,
        pop: &str,
        out: &mut File,
    ) -> [usize; 2] {
        let mut totals = [0; 2];
        let width = if pop == "fit" { self.xs.len() } else { WAVE };
        for (arm, block) in self.xs.chunks(width).enumerate() {
            let mut n = [0usize; 4];
            for (i, &x) in block.iter().enumerate() {
                let at = i + arm * width;
                let b = self.base[at];
                let w = if name == "full" {
                    self.full[at]
                } else {
                    st.memo.borrow_mut().clear();
                    st.win(x, |j| keep[j])
                };
                n[usize::from(b) * 2 + usize::from(w)] += 1
            }
            writeln!(
                out,
                "{pop} {arm} {name} {} {} {} {} {}",
                keep.iter().filter(|v| **v).count(),
                n[2] + n[3],
                n[1],
                n[2],
                n[1] + n[3]
            )
            .unwrap();
            totals[0] += n[1];
            totals[1] += n[2];
        }
        totals
    }
}
pub(super) fn qualify(d: &Dirs, s: u64) {
    let st = Study::new(s);
    let fit = Population::measure(&st, fit::roots(&st.p.a.b, s), Some(&episodes(s)));
    let mut results = log(
        d,
        &format!("scores-{s}"),
        "population source method leaves ab gains losses wins",
    );
    let train: Vec<_> = fit.ev.iter().map(|e| families(&e.wins)).collect();
    let mut arms = vec![("full".to_string(), vec![true; st.labels.len()])];
    for n in LIMITS {
        arms.push((format!("n{n}"), train.iter().map(|&q| q >= n).collect()))
    }
    for (name, keep) in &arms {
        let score = fit.score(&st, keep, name, "fit", &mut results);
        if name == "full" {
            let old = fs::read_to_string(format!("{}/lock-{s}.txt", prior().out)).unwrap();
            let row: Vec<_> = old.lines().last().unwrap().split_whitespace().collect();
            assert_eq!(score, [row[5].parse().unwrap(), 0]);
            assert_eq!(
                fit.base.iter().filter(|b| **b).count(),
                row[1].parse::<usize>().unwrap()
            );
        }
        save(d, s, name, &st.filter(keep));
    }
    println!("{s} acquisition complete");
    let wave = |i| {
        let xs = read_states(&format!("{}/wave-{i}", d.work));
        assert_eq!(xs.len(), 2 * WAVE);
        Population::measure(&st, xs, None)
    };
    let first = wave(0);
    let mut support = log(
        d,
        &format!("support-{s}"),
        "leaf cell action roots games families wave0_gains wave0_harm provisional",
    );
    let mut proposal = vec![];
    for (i, &(cell, v)) in st.labels.iter().enumerate() {
        let ws = &fit.ev[i].wins;
        let games = ws.iter().map(|w| w.game).collect::<BTreeSet<_>>().len();
        let q = &first.ev[i];
        let keep = train[i] > 0 && !q.wins.is_empty() && q.harm == 0;
        writeln!(
            support,
            "{i} {cell} {v} {} {games} {} {} {} {}",
            ws.len(),
            train[i],
            q.wins.len(),
            q.harm,
            usize::from(keep)
        )
        .unwrap();
        proposal.push(keep);
    }
    let clean = |[g, l]: [usize; 2]| g > 0 && l == 0;
    let mut ok = clean(fit.score(&st, &proposal, "draft", "fit", &mut results));
    save(d, s, "draft", &st.filter(&proposal));
    arms.push(("draft".into(), proposal.clone()));
    for (name, keep) in &arms {
        let score = first.score(&st, keep, name, "wave0", &mut results);
        if name == "draft" {
            ok &= clean(score)
        }
    }
    let second = wave(1);
    for (name, keep) in &arms {
        let score = second.score(&st, keep, name, "wave1", &mut results);
        if name == "draft" {
            ok &= clean(score)
        }
    }
    if !ok {
        proposal.fill(false)
    }
    save(d, s, "adaptive", &st.filter(&proposal));
    for (name, p) in [("fit", &fit), ("wave0", &first), ("wave1", &second)] {
        p.score(&st, &proposal, "adaptive", name, &mut results);
    }
    println!("{s} qualified, accepted={ok}")
}

// Examination only. Attribute both benefits and harms against the exact
// same unpruned player. Events can require more than one leaf.
pub(super) fn attribution(d: &Dirs, s: u64, st: &Study, xs: &[State], rows: &[examine::PanelRow]) {
    let exam = Population::measure(st, xs.to_vec(), None);
    for (i, r) in rows.iter().enumerate() {
        assert_eq!((exam.base[i], exam.full[i]), (r.result[1], r.result[3]));
    }
    let mut out = log(
        d,
        &format!("attribution-{s}"),
        "leaf necessary_gains rescued_losses",
    );
    for (i, e) in exam.ev.iter().enumerate() {
        writeln!(out, "{i} {} {}", e.wins.len(), e.harm).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reflection_preserves_play_and_proximity() {
        let mut x = C4.start();
        for a in [0, 2, 4, 6, 2, 0, 4, 6, 5, 6] {
            let y = C4.play(&x, a);
            assert!(child(x, y));
            assert_eq!(reflect(y), C4.play(&reflect(x), 6 - a));
            assert_eq!(reflect(reflect(y)), y);
            assert!(close(x, reflect(y)));
            x = y;
        }
        assert!(!close(C4.start(), x));
    }
    #[test]
    fn related_evidence_merges_transitively() {
        let a = C4.start();
        let b = State {
            mine: 127,
            theirs: 0,
        };
        let c = State {
            mine: 0,
            theirs: 127 << 8,
        };
        let mut w = vec![
            Witness {
                root: a,
                game: 1,
                sites: BTreeSet::new(),
            },
            Witness {
                root: b,
                game: 1,
                sites: BTreeSet::from([a]),
            },
            Witness {
                root: c,
                game: 2,
                sites: BTreeSet::new(),
            },
        ];
        assert_eq!(families(&w), 2);
        w[2].sites.insert(a);
        assert_eq!(families(&w), 1);
    }
    #[test]
    fn pruning_tracks_paths_and_collapses_redundant_branches() {
        let t = Test(
            1,
            Box::new([Use(3), Test(2, Box::new([Use(DEFAULT), Use(3)]))]),
        );
        let mut labels = vec![];
        let ix = Index::build(&t, 7, &mut labels);
        assert_eq!(ix.find(&[]), Some(0));
        assert_eq!(ix.find(&[1]), None);
        assert_eq!(ix.find(&[1, 2]), Some(1));
        assert_eq!(ix.prune(&labels, &[true, true]), t);
        assert_eq!(
            ix.prune(&labels, &[true, false]),
            Test(1, Box::new([Use(3), Use(DEFAULT)]))
        );
        assert_eq!(ix.prune(&labels, &[false, false]), Use(DEFAULT))
    }
}
