//! ZERO-PERF-002: a move tried and taken back.
use crate::meter::*;
use crate::setup::*;
use knotrail::compute::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::game::State;
use knotrail_zero::knot::{Ops, OUTPUT};

/// Every move of a position tried and taken back, then the move made.
pub fn probe(x: &Setup, positions: &[(State, bool)]) {
    let graph = x.e.graph(x.e.tip).unwrap();
    println!("| history before | moves tried | least work | examined | ran | us per move tried | us per move made | thousand instructions per move tried |");
    println!("|---:|---:|---:|---:|---:|---:|---:|---:|");
    for history in [0usize, 100, 1000] {
        let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
        assert!(session.skip_provenance(&graph).unwrap());
        // Earlier ticks, which the work below never touches.
        for i in 0..history {
            session
                .observe(
                    &graph,
                    x.e.observation(&fixed(&x.game, &positions[i % positions.len()].0)),
                )
                .map(|_| ())
                .unwrap();
        }
        let mut at = fixed(&x.game, &positions[0].0);
        let tick = session.ticks();
        session
            .observe(&graph, x.e.observation(&at))
            .map(|_| ())
            .unwrap();
        let (mut t, mut made, mut made_time) = (Tally::default(), 0u64, 0.0);
        for (s, _) in positions {
            let now = fixed(&x.game, s);
            let old = x.e.observation(&at);
            let start = cpu();
            for (a, b) in old
                .into_iter()
                .zip(x.e.observation(&now))
                .filter(|(a, b)| a.1 != b.1)
            {
                debug_assert_eq!(a.0, b.0);
                session
                    .intervene(&graph, tick, b.0, Some(b.1))
                    .map(|_| ())
                    .unwrap();
                made += 1;
            }
            made_time += cpu() - start;
            at = now;
            let held = session.value(tick, OUTPUT).unwrap().to_bits();
            assert_eq!(held, x.compiled.raw(&at).to_bits());
            for mv in x.game.moves(s).as_slice() {
                let next = fixed(&x.game, &x.game.play(s, *mv));
                let (_, least) = x.least.between(&x.game, &at, &next);
                let changed =
                    x.e.observation(&at)
                        .into_iter()
                        .zip(x.e.observation(&next))
                        .find(|(a, b)| a.1 != b.1)
                        .unwrap()
                        .1;
                let (start, begun) = (cpu(), instructions());
                let (v, spent) = session.probe(|p| {
                    p.intervene(&graph, tick, changed.0, Some(changed.1))
                        .map(|_| ())
                        .unwrap();
                    (*p.value(tick, OUTPUT).unwrap(), p.spent())
                });
                t.time += cpu() - start;
                t.instructions += instructions() - begun;
                t.add(spent);
                t.positions += 1;
                t.least += least;
                assert_eq!(
                    v.to_bits(),
                    x.compiled.raw(&next).to_bits(),
                    "a trial differs"
                );
                assert_eq!(
                    session.value(tick, OUTPUT).unwrap().to_bits(),
                    held,
                    "a trial left something behind"
                );
            }
        }
        let n = t.positions as f64;
        println!(
            "| {history} | {} | {:.1} | {:.1} | {:.1} | {:.1} | {:.1} | {:.0} |",
            t.positions,
            t.least as f64 / n,
            t.examined as f64 / n,
            t.ran as f64 / n,
            1e6 * t.time / n,
            1e6 * made_time / made as f64,
            t.instructions as f64 / n / 1e3
        );
    }
}
