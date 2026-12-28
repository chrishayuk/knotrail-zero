//! A boundary on *pre-entry* evidence. Only an Access value crosses into
//! training. Post-entry lessons are available on the same terms in each arm.
use super::*;
use knotrail_zero::mcts::Leaf;
pub(super) const ARMS: &str = "ABCDEFGHI";
const BATCH: usize = 64;
const STEPS: usize = 100;
const BYTES: usize = 23;
pub(super) fn student(s: u64, g: usize) -> Policy {
    Policy::from_text(&fs::read_to_string(prospective::path(&previous(), s, true, g)).unwrap())
        .unwrap()
}
pub(super) fn compile(p: &Policy) -> CompiledPolicy {
    prospective::expand(p, true).compile(&C4)
}
fn fit(p: &mut Policy, batch: &[Lesson], rng: &mut Rng) {
    for _ in 0..2 {
        let mut view = prospective::expand(p, true);
        teach::fit(
            &C4,
            &mut view,
            batch,
            &teach::Cfg {
                passes: 1,
                rate: 0.009,
                ..teach::Cfg::new(1)
            },
            rng.draw(),
        );
        for (t, pair) in p.terms.iter_mut().zip(view.terms.as_chunks::<2>().0) {
            t.weight = pair[0].weight + pair[1].weight;
        }
    }
}
fn distribution(p: &CompiledPolicy, x: State) -> Vec<f64> {
    let mut q = C4
        .moves(&x)
        .as_slice()
        .iter()
        .map(|&m| p.raw(&x, C4.landing(&x, m)).exp())
        .collect::<Vec<_>>();
    let sum = q.iter().sum::<f64>();
    for a in &mut q {
        *a /= sum
    }
    q
}
fn encode(v: &Lesson) -> [u8; BYTES] {
    let mut b = [0; BYTES];
    b[..8].copy_from_slice(&v.s.mine.to_le_bytes());
    b[8..16].copy_from_slice(&v.s.theirs.to_le_bytes());
    for (i, &a) in v.share.iter().enumerate() {
        b[16 + i] = (63. * a).round() as u8;
    }
    assert_eq!(decode(&b).share, v.share);
    b
}
fn decode(b: &[u8; BYTES]) -> Lesson {
    let s = State {
        mine: u64::from_le_bytes(b[..8].try_into().unwrap()),
        theirs: u64::from_le_bytes(b[8..16].try_into().unwrap()),
    };
    let n = C4.moves(&s).as_slice().len();
    Lesson {
        s,
        share: b[16..16 + n].iter().map(|&v| f64::from(v) / 63.).collect(),
    }
}
enum Access {
    Samples(Vec<[u8; BYTES]>),
    Revisions(Vec<CompiledPolicy>),
    Summary(Vec<f64>),
    None,
}
impl Access {
    fn replay(&self, r: &mut Rng, recent: &[Lesson], entry: &Policy) -> Vec<Lesson> {
        let pick = |p: &CompiledPolicy, r: &mut Rng| {
            let s = recent[r.below(recent.len())].s;
            Lesson {
                s,
                share: distribution(p, s),
            }
        };
        match self {
            Self::Samples(rows) => (0..BATCH)
                .map(|_| decode(&rows[r.below(rows.len())]))
                .collect(),
            Self::None => (0..BATCH)
                .map(|_| recent[r.below(recent.len())].clone())
                .collect(),
            Self::Revisions(ps) => (0..BATCH)
                .map(|_| pick(&ps[r.below(ps.len())], r))
                .collect(),
            Self::Summary(w) => {
                let mut p = entry.clone();
                let n = p.terms.len();
                let chunk = &w[n * r.below(w.len() / n)..];
                for (t, &v) in p.terms.iter_mut().zip(chunk) {
                    t.weight = v;
                }
                let q = compile(&p);
                (0..BATCH).map(|_| pick(&q, r)).collect()
            }
        }
    }
}
// Learn a binned predictor of squared error from entry confidence and
// progress. Each random group of ten supplies its highest predicted error.
fn admission(entry: &Policy, rows: &[Lesson]) -> Vec<[u8; BYTES]> {
    let p = compile(entry);
    let mut stats = [(0., 0usize); 200];
    let mut ids = vec![];
    for v in rows {
        let q = distribution(&p, v.s);
        let peak = q.iter().copied().fold(0., f64::max);
        let i = (C4.ply(&v.s) as usize / 5) * 20 + ((peak * 20.) as usize).min(19);
        stats[i].0 += q
            .iter()
            .zip(&v.share)
            .map(|(a, b)| (a - b).powi(2))
            .sum::<f64>();
        stats[i].1 += 1;
        ids.push(i);
    }
    rows.as_chunks::<10>()
        .0
        .iter()
        .zip(ids.as_chunks::<10>().0)
        .map(|(group, id)| {
            let score = |j: usize| {
                let (v, n) = stats[id[j]];
                v / (n + 1) as f64
            };
            encode(
                &group[(0..10)
                    .max_by(|&a, &b| score(a).total_cmp(&score(b)))
                    .unwrap()],
            )
        })
        .collect()
}
fn access(s: u64, arm: char, entry: &Policy) -> (Access, usize) {
    if arm == 'F' {
        return (Access::None, 0);
    }
    if arm == 'H' {
        let mut bytes = 0;
        let models = [25, 50]
            .iter()
            .map(|&g| {
                let p = student(s, g);
                bytes += p.to_text().len();
                compile(&p)
            })
            .collect();
        return (Access::Revisions(models), bytes);
    }
    let mut rows = sharing::lessons(&previous(), s, "tied")
        .into_iter()
        .map(|(s, share)| Lesson { s, share })
        .collect::<Vec<_>>();
    let mut r = Rng::of(s, 242000, 0);
    if arm == 'I' {
        let mut weights = vec![];
        for block in rows.as_chunks::<400>().0 {
            let mut p = entry.clone();
            fit(&mut p, block, &mut r);
            weights.extend(p.terms.iter().map(|t| t.weight));
        }
        let bytes = weights.len() * 8;
        assert!(bytes <= rows.len() * BYTES / 10);
        return (Access::Summary(weights), bytes);
    }
    for i in (1..rows.len()).rev() {
        rows.swap(i, r.below(i + 1));
    }
    let items = if arm == 'G' {
        admission(entry, &rows)
    } else {
        let pct = [100, 50, 25, 10, 1][arm as usize - 'A' as usize];
        rows.iter()
            .take(rows.len() * pct / 100)
            .map(encode)
            .collect()
    };
    let bytes = items.len() * BYTES;
    (Access::Samples(items), bytes)
}
pub(super) fn path(d: &Dirs, s: u64, arm: char, mode: &str, g: usize) -> String {
    format!("{}/rules/{s}-{mode}-{arm}-{g}.txt", d.out)
}
fn learn(p: &Policy, s: u64, g: usize) -> Vec<Lesson> {
    let q = compile(p);
    crate::retain::consolidate::play::episodes(
        Rng::of(s, 242001, g as u64).draw(),
        BATCH,
        None,
        |_, _, _| Leaf::Prior(&q),
    )
    .0
    .into_iter()
    .map(|v| v.lesson)
    .collect()
}
pub(super) fn train(d: &Dirs, s: u64) {
    let entry = student(s, 100);
    assert_eq!(entry.terms.len(), 104);
    let mut out = log(
        d,
        &format!("access-{s}"),
        "arm mode generation bytes prep_us train_us different_inputs l2",
    );
    let mut mask = BufWriter::new(fs::File::create(format!("{}/input-{s}", d.work)).unwrap());
    let mut matched: Vec<Vec<Lesson>> = vec![];
    let mut reference = vec![];
    for arm in ARMS.chars() {
        let t = cpu();
        let (memory, bytes) = access(s, arm, &entry);
        let prep = (cpu() - t) * 1e6;
        for mode in ["own", "matched"] {
            let mut p = entry.clone();
            assert_eq!(p.to_text(), student(s, 100).to_text());
            let mut recent = vec![];
            let mut different = 0;
            let mut elapsed = 0.;
            for g in 1..=STEPS {
                let t = cpu();
                let fresh = if mode == "matched" {
                    matched[g - 1].clone()
                } else {
                    learn(&p, s, g)
                };
                if arm == 'A' && mode == "own" {
                    matched.push(fresh.clone())
                }
                assert_eq!(fresh.len(), BATCH);
                for (v, u) in fresh.iter().zip(&matched[g - 1]) {
                    different += usize::from(v.s != u.s || v.share != u.share);
                    if mode == "own" {
                        writeln!(mask, "{} {}", v.s.mine, v.s.theirs).unwrap()
                    }
                }
                recent.extend_from_slice(&fresh);
                let mut batch = memory.replay(&mut Rng::of(s, 242002, g as u64), &recent, &entry);
                batch.extend(fresh);
                fit(&mut p, &batch, &mut Rng::of(s, 242003, g as u64));
                elapsed += cpu() - t;
                if arm == 'A' && mode == "own" {
                    reference.push(p.clone());
                }
                if mode == "matched" || arm == 'A' {
                    assert_eq!(different, 0)
                }
                if arm == 'A' {
                    assert_eq!(p, reference[g - 1])
                }
                if matches!(g, 10 | 25 | 50 | 100) {
                    let l2 = p
                        .terms
                        .iter()
                        .zip(&reference[g - 1].terms)
                        .map(|(a, b)| (a.weight - b.weight).powi(2))
                        .sum::<f64>()
                        .sqrt();
                    writeln!(
                        out,
                        "{arm} {mode} {g} {bytes} {prep:.1} {:.1} {different} {l2:.8}",
                        elapsed * 1e6
                    )
                    .unwrap();
                    fs::write(path(d, s, arm, mode, g), p.to_text()).unwrap();
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn counted_visits_round_trip() {
        let mut x = C4.start();
        for _ in 0..6 {
            x = C4.play(&x, 2)
        }
        let v = Lesson {
            s: x,
            share: vec![1., 2., 3., 4., 5., 48.]
                .into_iter()
                .map(|a| a / 63.)
                .collect(),
        };
        let u = decode(&encode(&v));
        assert_eq!(u.s, x);
        assert_eq!(u.share, v.share);
    }
    #[test]
    fn no_access_only_replays_new_data() {
        let v = Lesson {
            s: C4.start(),
            share: vec![1. / 7.; 7],
        };
        let a = Access::None.replay(
            &mut Rng::new(1),
            std::slice::from_ref(&v),
            &Policy::default(),
        );
        assert_eq!(a.len(), BATCH);
        assert!(a.iter().all(|u| u.s == v.s && u.share == v.share));
    }
}
