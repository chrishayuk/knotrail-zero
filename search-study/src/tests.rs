use super::*;

#[test]
fn applies_interventions_only_where_requested() {
    let s = parse("103").unwrap();
    for (arm, root, middle, deep, uncertain) in [
        (1, false, false, false, false),
        (2, true, false, false, false),
        (3, true, true, true, true),
        (4, true, true, false, false),
        (5, true, false, false, false),
        (6, true, true, true, true),
        (7, true, false, false, true),
    ] {
        MODE.set(arm);
        for (depth, confidence, active) in [
            (0, 0.9, root),
            (2, 0.9, middle),
            (3, 0.5, deep),
            (3, 0.4, uncertain),
        ] {
            let p = prior(&s, depth, &[confidence, 0.3, 0.2]);
            assert_eq!(p.is_some(), active);
            if let Some(values) = p {
                assert!((values.iter().sum::<f64>() - 1.).abs() < 1e-10);
            }
        }
    }
}

#[test]
fn root_replays_frozen_guided() {
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let mut reference = Engine::new(Role::Guided);
    MODE.set(2);
    for line in ["", "103", "365", "13402631126055463", "44322265"] {
        let s = parse(line).unwrap();
        let mut t = tree::Search::new(
            C4,
            s,
            tree::Leaf::Ordered(&v, &p),
            tree::Config::new(1000),
            rng::Rng::new(0),
        );
        for n in [1, 10, 30, 100, 1000] {
            while t.sims < n {
                t.simulate();
            }
            assert_eq!(reference.decide(s, n as u32, || false).moves, t.moves());
        }
    }
}

// Writes an explanatory trace only when explicitly run with --ignored.
// The game lines come from two assessment rows. No evidence enters the learner.
#[test]
#[ignore]
fn trace() {
    use std::io::Write;
    let mut file = std::fs::File::create("data/trace.csv").unwrap();
    writeln!(file, "board,arm,sims,chosen,column,visits,mean").unwrap();
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    for seq in ["103", "365"] {
        let s = parse(seq).unwrap();
        assert!(scores(&s).into_iter().all(f32::is_finite));
        for arm in [2, 3, 4, 7] {
            MODE.set(arm);
            let mut t = tree::Search::new(
                C4,
                s,
                tree::Leaf::Ordered(&v, &p),
                tree::Config::new(10000),
                rng::Rng::new(0),
            );
            let mut last = None;
            for n in 1..=10000 {
                t.simulate();
                if n == 1 {
                    continue;
                }
                let action = t.best().0;
                if last != Some(action) || [10, 30, 100, 300, 1000, 3000, 10000].contains(&n) {
                    for (a, visits, q) in t.moves() {
                        if visits > 0 {
                            writeln!(file, "{seq},{arm},{n},{action},{a},{visits},{q:.8}").unwrap();
                        }
                    }
                }
                last = Some(action);
            }
        }
    }
}
