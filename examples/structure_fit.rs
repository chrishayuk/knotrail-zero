//! A common learner for all four structures. No external data enters fitting.
use knotrail_zero::{
    game::{State, C4},
    mind::Mind,
    policy::Policy,
    rng::Rng,
    teach::{self, Cfg, Lesson},
};
use std::{collections::HashSet, fs, path::Path};
fn board(s: &str, mirror: bool) -> State {
    s.bytes().fold(C4.start(), |s, c| {
        C4.play(&s, if mirror { b'6' - c } else { c - b'0' })
    })
}
fn decisions(p: &Policy, rows: &[State]) -> Vec<u8> {
    let pol = p.compile(&C4);
    rows.iter()
        .map(|s| {
            let mut best = (0, f64::NEG_INFINITY);
            for &c in C4.moves(s).as_slice() {
                let score = pol.raw(s, C4.landing(s, c));
                if score > best.1 {
                    best = (c, score)
                }
            }
            best.0
        })
        .collect()
}
fn retire(m: &Mind, rows: &[State]) -> (Mind, Vec<usize>) {
    let original = decisions(&m.policy, rows);
    let mut order: Vec<_> = (480..576).step_by(2).collect();
    let strength = |i: usize| m.policy.terms[i].weight.abs() + m.policy.terms[i + 1].weight.abs();
    order.sort_by(|&i, &j| strength(i).total_cmp(&strength(j)));
    let mut keep = [true; 576];
    let mut removed = vec![];
    let mut accepted = m.clone();
    for i in order {
        keep[i] = false;
        keep[i + 1] = false;
        let mut test = m.clone();
        test.policy.terms = m
            .policy
            .terms
            .iter()
            .enumerate()
            .filter(|(k, _)| keep[*k])
            .map(|(_, t)| t.clone())
            .collect();
        if decisions(&test.policy, rows) == original {
            accepted = test;
            removed.push((i - 480) / 2);
        } else {
            keep[i] = true;
            keep[i + 1] = true;
        }
    }
    (accepted, removed)
}
fn main() {
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let lab = Path::new("work/structure");
    let root = Path::new("results/structure");
    let parent = Mind::from_text(include_str!("../results/championship/direct.model")).unwrap();
    let mut lessons = vec![];
    let mut seen = HashSet::new();
    let mut calibration = vec![];
    let source = fs::read_to_string(format!("work/zero-iii/path-{seed}.txt")).unwrap();
    for line in source.lines() {
        let f: Vec<_> = line.split_whitespace().collect();
        let s = board(f[1], false);
        let flip = board(f[1], true);
        let fresh = seen.insert(s.min(flip));
        if f[0].parse::<u32>().unwrap() >= 1024 {
            if fresh {
                calibration.push(s);
            }
            continue;
        }
        let n = C4.moves(&s).as_slice().len();
        let mut share: Vec<_> = f[4 + n..4 + 2 * n]
            .iter()
            .map(|v| v.parse::<f64>().unwrap() / 511.)
            .collect();
        assert!((share.iter().sum::<f64>() - 1.).abs() < 1e-10);
        lessons.push(Lesson {
            s,
            share: share.clone(),
        });
        share.reverse();
        lessons.push(Lesson { s: flip, share });
    }
    let cfg = Cfg {
        passes: 2,
        batch: 128,
        rate: 0.009,
        ..Cfg::new(2)
    };
    for arm in ["refit", "ordinary", "structural", "recursive"] {
        let new = if arm == "refit" {
            Policy::default()
        } else {
            Policy::from_text(&fs::read_to_string(lab.join(format!("{arm}-{seed}.terms"))).unwrap())
                .unwrap()
        };
        let mut rows = lessons.clone();
        let mut m = parent.clone();
        for step in 0..4 {
            if !new.terms.is_empty() {
                assert_eq!(new.terms.len(), 96);
                m.policy
                    .terms
                    .extend_from_slice(&new.terms[step * 24..(step + 1) * 24]);
            }
            let stream = seed + step as u64;
            let mut rng = Rng::new(stream);
            for i in (1..rows.len()).rev() {
                rows.swap(i, rng.below(i + 1));
            }
            teach::fit(&C4, &mut m.policy, &rows, &cfg, stream);
        }
        for (i, t) in m.policy.terms.iter_mut().enumerate() {
            let old = parent.policy.terms.get(i).map_or(0., |a| {
                assert_eq!(a.template, t.template);
                a.weight
            });
            t.weight = 0.5 * (old + t.weight);
        }
        let file = root.join(format!("{arm}-{seed}.model"));
        if arm == "refit" {
            assert_eq!(
                m.to_text(),
                fs::read_to_string(format!("work/zero-iii/visits-half-{seed}.model")).unwrap()
            );
        }
        fs::write(file, m.to_text()).unwrap();
        if arm == "recursive" {
            let (small, removed) = retire(&m, &calibration);
            fs::write(root.join(format!("compact-{seed}.model")), small.to_text()).unwrap();
            println!(
                "{seed} {} {} {:?}",
                calibration.len(),
                small.policy.terms.len(),
                removed
            );
        }
    }
}
