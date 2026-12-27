//! The move policy in Knotrail against its definition.
use knotrail_zero::game::{Game, C4, TTT};
use knotrail_zero::knot::*;
use knotrail_zero::mind::Mind;
use knotrail_zero::model::{Model, Pred, Template, Term};
use knotrail_zero::policy::Policy;
use knotrail_zero::rng::Rng;
use std::path::PathBuf;

fn at(name: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("knotrail-zero-moves-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d.join("mind.knotrail")
}
fn term(rng: &mut Rng, born: u32) -> Term {
    let mut preds: Vec<Pred> = vec![];
    for _ in 0..1 + rng.below(4) {
        let p = Pred {
            dy: rng.below(5) as i8 - 2,
            dx: rng.below(5) as i8 - 2,
            mask: 1 + rng.below(14) as u8,
        };
        if (p.dy, p.dx) != (0, 0) && !preds.iter().any(|q| (q.dy, q.dx) == (p.dy, p.dx)) {
            preds.push(p);
        }
    }
    Term {
        template: Template { preds },
        weight: rng.unit() - 0.5,
        born,
    }
}
/// New weights, a term gone, two in the other order, a new one, one twice.
fn changed(rng: &mut Rng, p: &Policy, round: u32) -> Policy {
    let mut p = p.clone();
    for t in &mut p.terms {
        if rng.below(2) == 0 {
            t.weight = rng.unit() - 0.5;
        }
    }
    p.terms.remove(rng.below(p.terms.len()));
    let (a, b) = (rng.below(p.terms.len()), rng.below(p.terms.len()));
    p.terms.swap(a, b);
    p.terms.push(term(rng, round));
    p.terms.push(p.terms[0].clone());
    p
}
fn compare(e: &Evaluator, mind: &Mind, rng: &mut Rng) {
    let game = e.game;
    let (model, policy) = (mind.model.compile(&game), mind.policy.compile(&game));
    let mut run = Run::new(e, e.tip).unwrap();
    for _ in 0..3 {
        let mut s = game.start();
        while game.outcome(&s).is_none() {
            let raw = run.raw(e, &s).unwrap();
            assert_eq!(raw.to_bits(), model.raw(&s).to_bits());
            let moves = game.moves(&s);
            let scores = run.moves(e, &s).unwrap();
            assert_eq!(scores.len(), moves.as_slice().len());
            for (score, &m) in scores.iter().zip(moves.as_slice()) {
                let wanted = policy.raw(&s, game.landing(&s, m));
                assert_eq!(score.to_bits(), wanted.to_bits());
            }
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
}
fn history_of_a_mind(game: Game, name: &str) {
    let (file, mut rng) = (at(name), Rng::new(23));
    let mut e = Evaluator::create(&file, &game).unwrap();
    let mut mind = Mind {
        model: Model {
            bias: 0.25,
            terms: (0..4).map(|i| term(&mut rng, i)).collect(),
        },
        policy: Policy::default(),
    };
    // Without a policy the commit is the one of the evaluation alone.
    let alone = {
        let mut e = Evaluator::create(&at(&format!("{name}-alone")), &game).unwrap();
        e.install(&mind.model, "first").unwrap()
    };
    assert_eq!(e.install_mind(&mind, "first").unwrap(), alone);
    assert_eq!(e.mind(e.tip).unwrap(), mind);

    let mut held = vec![(e.tip, mind.clone())];
    mind.policy.terms = (0..8).map(|i| term(&mut rng, i)).collect();
    for round in 0..4 {
        e.install_mind(&mind, "taught").unwrap();
        compare(&e, &mind, &mut rng);
        held.push((e.tip, mind.clone()));
        mind.policy = changed(&mut rng, &mind.policy, round);
    }
    // A revision of the evaluation alone leaves the policy as it is.
    let (tip, last) = held.last().unwrap().clone();
    let model = Model {
        bias: -1.0,
        terms: vec![],
    };
    e.install(&model, "only the evaluation").unwrap();
    assert_eq!(e.mind(e.tip).unwrap().policy, last.policy);
    // A trial is not published, and what it changes can be left again.
    let tried = e.trial_mind(&mind).unwrap();
    assert_eq!(e.mind(tried).unwrap(), mind);
    assert_ne!(e.tip, tried);
    let undone = e.tip;
    e.revert(undone, "back").unwrap();
    assert_eq!(e.mind(e.tip).unwrap(), last);
    assert_eq!(
        e.graph(e.tip).unwrap().state(),
        e.graph(tip).unwrap().state()
    );
    // No policy again, and every earlier mind is still there after a restart.
    mind.policy = Policy::default();
    e.install_mind(&mind, "forgotten").unwrap();
    held.push((e.tip, mind));
    drop(e);
    let e = Evaluator::open(&file).unwrap();
    for (commit, mind) in &held {
        assert_eq!(&e.mind(*commit).unwrap(), mind);
    }
}

#[test]
fn a_policy_is_a_graph_with_a_history_on_tic_tac_toe() {
    history_of_a_mind(TTT, "ttt");
}
#[test]
fn a_policy_is_a_graph_with_a_history_on_connect_four() {
    history_of_a_mind(C4, "c4");
}
