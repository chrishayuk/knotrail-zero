//! One matched refit from each generation-31 parent. No solver or opponent data.
use knotrail_zero::{
    cycle::{lessons, targets, Cycle},
    game::C4,
    learn,
    mcts::Noise,
    mind::Mind,
    setup::Setup,
    teach,
};
use std::{fs, path::Path};
fn main() {
    let dir = Path::new("work/crossover");
    for seed in [247001, 247002, 247003] {
        let mut s = Setup::usual(C4, seed, 1).with_policy();
        s.games = 32;
        s.sims = 16;
        s.warm = 10;
        s.wander = 0.;
        s.variant.noise = Some(Noise {
            share: 0.25,
            alpha: 1.4,
        });
        s.variant.ungated = true;
        let source = dir.join(format!("K-{seed}"));
        let copy = dir.join(format!("refit-{seed}.knotrail"));
        fs::copy(source.join("history.knotrail"), &copy).unwrap();
        let mut c = Cycle::open(&copy, s).unwrap();
        let parent =
            Mind::from_text(&fs::read_to_string(source.join("31.model")).unwrap()).unwrap();
        let mut samples = vec![];
        for g in (32 - c.setup.variant.window..32).rev() {
            samples.extend_from_slice(c.experience(g).unwrap());
        }
        let cfg = &c.setup;
        let key = cfg.seed_at(32) * 1000 + 32;
        for arm in ["original", "wide", "outcome"] {
            let mut train = samples.clone();
            let mut value = cfg.value;
            let mut policy = cfg.policy.unwrap();
            if arm == "wide" {
                value.span = 7;
                policy.reach = 6;
            }
            if arm == "outcome" {
                for ex in &mut train {
                    if C4.ply(&ex.s) < 14 {
                        ex.q = ex.z;
                    }
                }
            }
            let (model, _) = learn::revise(
                &C4,
                &parent.model,
                &targets(&train, false),
                &targets(&train, true),
                &value,
                32,
                key,
            );
            let (policy, _) = teach::revise(
                &C4,
                &parent.policy,
                &lessons(&C4, &train, false),
                &lessons(&C4, &train, true),
                &policy,
                32,
                key,
            );
            let m = Mind { model, policy };
            if arm == "original" {
                assert_eq!(
                    m.to_text(),
                    fs::read_to_string(source.join("32.model")).unwrap()
                );
            }
            let changed = m
                .policy
                .terms
                .iter()
                .filter(|t| {
                    t.template
                        .preds
                        .iter()
                        .any(|p| p.dx.abs() > 3 || p.dy.abs() > 3)
                })
                .count();
            let long = m
                .model
                .terms
                .iter()
                .filter(|t| {
                    t.template.preds.iter().any(|p| {
                        t.template
                            .preds
                            .iter()
                            .any(|q| (p.dx - q.dx).abs() > 3 || (p.dy - q.dy).abs() > 3)
                    })
                })
                .count();
            println!(
                "{seed} {arm} {} {} {} {long} {changed}",
                train.len(),
                m.model.terms.len(),
                m.policy.terms.len()
            );
            fs::write(dir.join(format!("{arm}-{seed}.model")), m.to_text()).unwrap();
        }
    }
}
