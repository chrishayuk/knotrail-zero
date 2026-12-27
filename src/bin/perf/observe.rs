//! ZERO-PERF-001: a full state observed, few changes.
use crate::meter::*;
use crate::setup::*;
use knotrail::compute::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::game::State;
use knotrail_zero::knot::{Ops, OUTPUT};

pub const MODES: [&str; 5] = [
    "observe-mover",
    "observe-fixed",
    "observe-fixed-traced",
    "intervene",
    "intervene-demand",
];
/// One mode over a list of positions, with a fresh session.
pub fn observe(x: &Setup, mode: &str, positions: &[(State, bool)]) -> Tally {
    let graph = x.e.graph(x.e.tip).unwrap();
    let is_demand = mode == "intervene-demand";
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    if mode != "observe-fixed-traced" {
        assert!(session.skip_provenance(&graph).unwrap());
    }
    let view = |s: &State| {
        if mode == "observe-mover" {
            *s
        } else {
            fixed(&x.game, s)
        }
    };
    let mut before = view(&positions[0].0);
    session.observe(&graph, x.e.observation(&before)).unwrap();
    if is_demand {
        session.change_options(|o| o.evaluation = Evaluation::OnDemand);
    }
    let mut t = Tally::default();
    for (s, _) in &positions[1..] {
        let now = view(s);
        let (cells, least) = x.least.between(&x.game, &before, &now);
        let (start, begun) = (cpu(), instructions());
        let value = if mode.starts_with("observe") {
            let tick = session.ticks();
            session
                .observe(&graph, x.e.observation(&now))
                .map(|_| ())
                .unwrap();
            t.add(session.spent());
            let v = *session.value(tick, OUTPUT).unwrap();
            if (tick + 1).is_multiple_of(256) {
                session.release(&graph, tick).unwrap();
            }
            v
        } else {
            let (old, new) = (x.e.observation(&before), x.e.observation(&now));
            for (a, b) in old.into_iter().zip(new).filter(|(a, b)| a.1 != b.1) {
                debug_assert_eq!(a.0, b.0);
                session
                    .intervene(&graph, 0, b.0, Some(b.1))
                    .map(|_| ())
                    .unwrap();
                t.add(session.spent());
            }
            if is_demand {
                session.demand(&graph, 0, [OUTPUT]).map(|_| ()).unwrap();
                t.add(session.spent());
            }
            *session.value(0, OUTPUT).unwrap()
        };
        t.time += cpu() - start;
        t.instructions += instructions() - begun;
        assert_eq!(
            value.to_bits(),
            x.compiled.raw(&now).to_bits(),
            "{mode} differs from the compiled evaluator"
        );
        t.positions += 1;
        t.cells += cells;
        t.least += least;
        before = now;
    }
    t
}
pub fn plain(x: &Setup, positions: &[(State, bool)]) {
    let rounds = 200;
    let start = cpu();
    for _ in 0..rounds {
        for (s, _) in positions {
            std::hint::black_box(x.compiled.raw(std::hint::black_box(s)));
        }
    }
    println!(
        "compiled evaluator: {:.2} us per position",
        1e6 * (cpu() - start) / (rounds * positions.len()) as f64
    );
}
