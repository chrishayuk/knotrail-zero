//! Matched from-empty students. The frozen banks never change.
use super::*;
use knotrail_zero::{
    mcts::Leaf,
    policy::Policy,
    teach::{self, Lesson},
};
pub(super) const STEPS: [usize; 3] = [25, 50, 100];
pub(super) fn expand(p: &Policy, tied: bool) -> Policy {
    let mut out = Policy::default();
    for t in &p.terms {
        let mut a = t.clone();
        a.weight *= 0.5;
        out.terms.push(a.clone());
        if tied {
            for q in &mut a.template.preds {
                q.dx = -q.dx
            }
            a.template.preds.sort()
        }
        out.terms.push(a)
    }
    out
}
pub(super) fn path(d: &Dirs, s: u64, tied: bool, g: usize) -> String {
    format!(
        "{}/rules/{s}-{}-{g}.txt",
        d.out,
        if tied { "tied" } else { "plain" }
    )
}
pub(super) fn train(d: &Dirs, s: u64) {
    for tied in [false, true] {
        let kind = if tied { "tied" } else { "plain" };
        let mut out = log(
            d,
            &format!("train-{kind}-{s}"),
            "generation fresh replay simulations terms",
        );
        let mut raw = BufWriter::new(fs::File::create(format!("{}/{kind}-{s}", d.work)).unwrap());
        let mut past = Vec::<Lesson>::new();
        let mut p = Policy::default();
        for g in 1..=100 {
            let mut rng = Rng::of(s, 241000, g);
            let mut view = expand(&p, tied);
            let cp = view.compile(&C4);
            let prior = if p.terms.is_empty() {
                Leaf::Rollout
            } else {
                Leaf::Prior(&cp)
            };
            let (events, _) =
                crate::retain::consolidate::play::episodes(rng.draw(), 128, None, |_, _, _| prior);
            let mut batch = Vec::new();
            if !past.is_empty() {
                for _ in 0..128 {
                    batch.push(past[rng.below(past.len())].clone())
                }
            }
            for e in &events {
                let x = e.lesson.s;
                writeln!(
                    raw,
                    "{} {} {}",
                    x.mine,
                    x.theirs,
                    e.lesson
                        .share
                        .iter()
                        .map(|n| n.to_string())
                        .collect::<Vec<_>>()
                        .join(" ")
                )
                .unwrap();
                batch.push(e.lesson.clone());
                past.push(e.lesson.clone())
            }
            let cfg = teach::Cfg {
                passes: 0,
                rate: 0.009,
                grow: 4,
                beam: 8,
                cells: 4,
                ..teach::Cfg::new(1)
            };
            if g == 1 || g % 4 == 0 {
                let n = view.terms.len();
                teach::grow_fixed(&C4, &mut view, &batch, &cfg, g as u32, rng.draw());
                let mut seen: BTreeSet<_> = expand(&p, tied)
                    .terms
                    .into_iter()
                    .map(|v| v.template)
                    .collect();
                for t in view.terms.drain(n..) {
                    if seen.insert(t.template.clone()) {
                        let mut r = t.template.clone();
                        if tied {
                            for a in &mut r.preds {
                                a.dx = -a.dx
                            }
                            r.preds.sort();
                            seen.insert(r);
                        }
                        p.terms.push(t)
                    }
                }
            }
            // Project each pair onto the shared coefficient after every pass.
            for _ in 0..2 {
                let mut expanded = expand(&p, tied);
                teach::fit(
                    &C4,
                    &mut expanded,
                    &batch,
                    &teach::Cfg { passes: 1, ..cfg },
                    rng.draw(),
                );
                for (t, q) in p.terms.iter_mut().zip(expanded.terms.as_chunks::<2>().0) {
                    t.weight = q[0].weight + q[1].weight
                }
            }
            writeln!(
                out,
                "{g} {} {} {} {}",
                events.len(),
                batch.len() - events.len(),
                64 * events.len(),
                p.terms.len()
            )
            .unwrap();
            if STEPS.contains(&(g as usize)) {
                let path = path(d, s, tied, g as usize);
                fs::write(&path, p.to_text()).unwrap();
                assert_eq!(
                    Policy::from_text(&fs::read_to_string(path).unwrap()).unwrap(),
                    p
                );
                out.flush().unwrap()
            }
        }
    }
}
