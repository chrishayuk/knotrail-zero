//! A plan prepared from a graph gives the bits of the evaluator, and what is
//! tried is taken back exactly.
use knotrail_zero::game::C4;
use knotrail_zero::knot::{Evaluator, OUTPUT};
use knotrail_zero::model::Model;
use knotrail_zero::plan::{Plan, State};
use knotrail_zero::rng::Rng;

#[test]
fn a_plan_equals_the_evaluator_and_takes_back_what_was_tried() {
    let model = Model::from_text(include_str!("../bench/c4-seed-1.model")).unwrap();
    let dir = std::env::temp_dir().join(format!("zero-plan-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let mut e = Evaluator::create(&dir.join("e.knot"), &C4).unwrap();
    e.install(&model, "a test").unwrap();
    let plan = Plan::new(&e.graph(e.tip).unwrap()).unwrap();
    let compiled = model.compile(&C4);
    let mut state = State::new(&plan);
    let all = |s: &State| {
        (0..plan.ids().len())
            .map(|i| s.value(i).to_bits())
            .collect::<Vec<_>>()
    };
    let mut rng = Rng::new(5);
    let mut tried = 0;
    for _ in 0..5 {
        let mut s = C4.start();
        while C4.outcome(&s).is_none() {
            for (id, v) in e.observation(&s) {
                state.set(&plan, plan.place(id), v);
            }
            assert_eq!(state.settle(&plan).to_bits(), compiled.raw(&s).to_bits());
            state.keep();
            let before = all(&state);
            let moves = C4.moves(&s);
            for m in moves.as_slice() {
                let next = C4.play(&s, *m);
                for (id, v) in e.observation(&next) {
                    state.set(&plan, plan.place(id), v);
                }
                assert_eq!(state.settle(&plan).to_bits(), compiled.raw(&next).to_bits());
                state.take_back();
                assert_eq!(all(&state), before);
                assert_eq!(
                    state.value(plan.place(OUTPUT)).to_bits(),
                    compiled.raw(&s).to_bits()
                );
                tried += 1;
            }
            s = C4.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    assert!(tried > 200);
    let _ = std::fs::remove_dir_all(&dir);
}
