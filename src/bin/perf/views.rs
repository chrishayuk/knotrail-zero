//! ZERO-PERF-004: both sides of the board kept, and a plan prepared once.
use crate::meter::*;
use crate::observe::observe;
use crate::setup::*;
use knotrail::compute::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::game::State;
use knotrail_zero::knot::{Ops, OUTPUT};
use knotrail_zero::plan::{Plan, State as Values};

/// The value for the player to move and the value after each legal move, in
/// several ways with the same bits. The model sees the board from the player
/// to move, so a state for each side is kept, and a move changes one cell in
/// both.
pub fn views(x: &Setup, positions: &[(State, bool)]) {
    let game = &x.game;
    let graph = x.e.graph(x.e.tip).unwrap();
    let start = cpu();
    let plan = Plan::new(&graph).unwrap();
    let prepared = cpu() - start;
    let start = cpu();
    let first = Values::new(&plan);
    let ran = cpu() - start;
    let (a, b) = plan.bytes();
    println!(
        "plan: prepared in {:.2} ms, first run {:.3} ms, {a} bytes, {b} bytes for each state",
        1e3 * prepared,
        1e3 * ran
    );

    // One change: the cell and its content for the first and the second player.
    type Change = (knotrail::Id, [f64; 2]);
    let seen = |s: &State| {
        [fixed(game, s), {
            let f = fixed(game, s);
            State {
                mine: f.theirs,
                theirs: f.mine,
            }
        }]
    };
    let between = |a: &State, b: &State| -> Vec<Change> {
        let (a, b) = (seen(a), seen(b));
        let sides = [0, 1].map(|i| (x.e.observation(&a[i]), x.e.observation(&b[i])));
        (0..sides[0].0.len())
            .filter(|&c| sides[0].0[c].1 != sides[0].1[c].1)
            .map(|c| (sides[0].0[c].0, [sides[0].1[c].1, sides[1].1[c].1]))
            .collect()
    };
    // Everything that is asked, prepared so that no way pays for finding it.
    struct Ask {
        s: State,
        side: usize,
        made: Vec<Change>,
        tried: Vec<(State, u64, Change)>,
    }
    let mut asks = vec![];
    let mut before = positions[positions.len() - 1].0;
    for (s, _) in positions {
        let tried = game
            .moves(s)
            .as_slice()
            .iter()
            .map(|&m| {
                (
                    game.play(s, m),
                    game.landing(s, m),
                    between(s, &game.play(s, m))[0],
                )
            })
            .collect();
        asks.push(Ask {
            s: *s,
            side: (game.ply(s) % 2) as usize,
            made: between(&before, s),
            tried,
        });
        before = *s;
    }
    let last = seen(&positions[positions.len() - 1].0);
    let moves: u64 = asks.iter().map(|a| a.tried.len() as u64).sum();
    let least = |f: &dyn Fn(&Ask) -> u64| asks.iter().map(f).sum::<u64>() as f64;
    let side = |s: &State, i: usize| seen(s)[i];
    println!("{} positions, {moves} moves tried", asks.len());
    println!("| question | way | least work | examined | us | thousand instructions |");
    println!("|---|---|---:|---:|---:|---:|");
    let row = |question: &str,
               way: &str,
               n: u64,
               least: Option<f64>,
               examined: Option<u64>,
               (time, count): (f64, u64)| {
        let n = n as f64;
        let show = |v: Option<f64>| v.map_or("-".into(), |v| format!("{:.1}", v / n));
        println!(
            "| {question} | {way} | {} | {} | {:.3} | {:.2} |",
            show(least),
            show(examined.map(|e| e as f64)),
            1e6 * time / n,
            count as f64 / n / 1e3
        );
    };
    let timed = |rounds: u64, run: &mut dyn FnMut()| {
        run();
        let (start, begun) = (cpu(), instructions());
        for _ in 0..rounds {
            run();
        }
        (
            (cpu() - start) / rounds as f64,
            (instructions() - begun) / rounds,
        )
    };
    let n = asks.len() as u64;

    // Position by position.
    let mut old = positions[positions.len() - 1].0;
    let mut mover = 0;
    for a in &asks {
        mover += x.least.between(game, &old, &a.s).1;
        old = a.s;
    }
    let both = least(&|a| {
        let at = asks.iter().position(|b| std::ptr::eq(a, b)).unwrap();
        let p = if at == 0 {
            positions[positions.len() - 1].0
        } else {
            asks[at - 1].s
        };
        (0..2)
            .map(|i| x.least.between(game, &side(&p, i), &side(&a.s, i)).1)
            .sum()
    });
    // Knotrail, one tick for each side.
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    assert!(session.skip_provenance(&graph).unwrap());
    for s in &last {
        session
            .observe(&graph, x.e.observation(s))
            .map(|_| ())
            .unwrap();
    }
    let mut states = [first.clone(), first.clone()];
    for i in 0..2 {
        for (id, v) in x.e.observation(&last[i]) {
            states[i].set(&plan, plan.place(id), v);
        }
        states[i].settle(&plan);
        states[i].keep();
        states[i].examined = 0;
    }
    // First everything once with every value compared, then the clocks.
    let mut examined = 0;
    let mut tried_examined = [0u64; 2];
    for a in &asks {
        for (id, v) in &a.made {
            for (i, v) in v.iter().enumerate() {
                session
                    .intervene(&graph, i as u64, *id, Some(*v))
                    .map(|_| ())
                    .unwrap();
                examined += session.spent().logical.operations;
                states[i].set(&plan, plan.place(*id), *v);
            }
        }
        for (i, state) in states.iter_mut().enumerate() {
            state.settle(&plan);
            state.keep();
            for (at, id) in plan.ids().iter().enumerate() {
                assert_eq!(
                    session.value(i as u64, *id).unwrap().to_bits(),
                    state.value(at).to_bits(),
                    "operation {id} differs from Knotrail"
                );
            }
        }
        let bits = x.compiled.raw(&a.s).to_bits();
        assert_eq!(
            session.value(a.side as u64, OUTPUT).unwrap().to_bits(),
            bits
        );
        assert_eq!(states[a.side].value(plan.place(OUTPUT)).to_bits(), bits);
        // After a move the other one is to move.
        let i = 1 - a.side;
        for (next, _, (id, v)) in &a.tried {
            let bits = x.compiled.raw(next).to_bits();
            let (value, spent) = session.probe(|p| {
                p.intervene(&graph, i as u64, *id, Some(v[i]))
                    .map(|_| ())
                    .unwrap();
                (*p.value(i as u64, OUTPUT).unwrap(), p.spent())
            });
            assert_eq!(value.to_bits(), bits);
            tried_examined[0] += spent.logical.operations;
            let had = states[i].examined;
            states[i].set(&plan, plan.place(*id), v[i]);
            assert_eq!(states[i].settle(&plan).to_bits(), bits);
            states[i].take_back();
            tried_examined[1] += states[i].examined - had;
            states[i].examined = had;
        }
    }
    let plan_examined = states[0].examined + states[1].examined;
    let mut lone = first.clone();
    for (id, v) in x.e.observation(&positions[positions.len() - 1].0) {
        lone.set(&plan, plan.place(id), v);
    }
    lone.settle(&plan);
    lone.examined = 0;
    let observed: Vec<Vec<(usize, f64)>> = asks
        .iter()
        .map(|a| {
            x.e.observation(&a.s)
                .into_iter()
                .map(|(id, v)| (plan.place(id), v))
                .collect()
        })
        .collect();
    for (a, o) in asks.iter().zip(&observed) {
        for (i, v) in o {
            lone.set(&plan, *i, *v);
        }
        assert_eq!(lone.settle(&plan).to_bits(), x.compiled.raw(&a.s).to_bits());
        lone.keep();
    }
    let lone_examined = lone.examined;

    let knot = observe(x, "observe-mover", positions);
    row(
        "the next position",
        "Knotrail, seen by the player to move",
        knot.positions,
        Some(knot.least as f64),
        Some(knot.examined),
        (knot.time, knot.instructions),
    );
    let t = timed(1, &mut || {
        for a in &asks {
            for (id, v) in &a.made {
                for (i, v) in v.iter().enumerate() {
                    session
                        .intervene(&graph, i as u64, *id, Some(*v))
                        .map(|_| ())
                        .unwrap();
                }
            }
            std::hint::black_box(session.value(a.side as u64, OUTPUT));
        }
    });
    row(
        "the next position",
        "Knotrail, both sides kept",
        n,
        Some(both),
        Some(examined),
        t,
    );
    let t = timed(200, &mut || {
        for o in &observed {
            for (i, v) in o {
                lone.set(&plan, *i, *v);
            }
            std::hint::black_box(lone.settle(&plan));
            lone.keep();
        }
    });
    row(
        "the next position",
        "plan, seen by the player to move",
        n,
        Some(mover as f64),
        Some(lone_examined),
        t,
    );
    let made: Vec<Vec<(usize, [f64; 2])>> = asks
        .iter()
        .map(|a| a.made.iter().map(|(id, v)| (plan.place(*id), *v)).collect())
        .collect();
    let t = timed(200, &mut || {
        for (a, m) in asks.iter().zip(&made) {
            for (at, v) in m {
                states[0].set(&plan, *at, v[0]);
                states[1].set(&plan, *at, v[1]);
            }
            let out = [states[0].settle(&plan), states[1].settle(&plan)];
            states[0].keep();
            states[1].keep();
            std::hint::black_box(out[a.side]);
        }
    });
    row(
        "the next position",
        "plan, both sides kept",
        n,
        Some(both),
        Some(plan_examined),
        t,
    );
    let t = timed(200, &mut || {
        for a in &asks {
            std::hint::black_box(x.compiled.raw(std::hint::black_box(&a.s)));
        }
    });
    row(
        "the next position",
        "written by hand, everything again",
        n,
        None,
        None,
        t,
    );

    // Every legal move tried and taken back. Making the move is not counted.
    let tried_least = least(&|a| {
        a.tried
            .iter()
            .map(|(next, ..)| x.least.between(game, &side(&a.s, 1 - a.side), next).1)
            .sum()
    });
    let mut spent = (0.0, 0u64);
    for a in &asks {
        for (id, v) in &a.made {
            for (i, v) in v.iter().enumerate() {
                session
                    .intervene(&graph, i as u64, *id, Some(*v))
                    .map(|_| ())
                    .unwrap();
            }
        }
        let i = 1 - a.side;
        let (start, begun) = (cpu(), instructions());
        for (_, _, (id, v)) in &a.tried {
            std::hint::black_box(session.probe(|p| {
                p.intervene(&graph, i as u64, *id, Some(v[i]))
                    .map(|_| ())
                    .unwrap();
                *p.value(i as u64, OUTPUT).unwrap()
            }));
        }
        spent.0 += cpu() - start;
        spent.1 += instructions() - begun;
    }
    row(
        "a move tried",
        "Knotrail, a probe on the other side",
        moves,
        Some(tried_least),
        Some(tried_examined[0]),
        spent,
    );
    let tries: Vec<Vec<(usize, f64)>> = asks
        .iter()
        .map(|a| {
            a.tried
                .iter()
                .map(|(_, _, (id, v))| (plan.place(*id), v[1 - a.side]))
                .collect()
        })
        .collect();
    // The positions are fixed here, so that only the moves are timed.
    let mut spent = (0.0, 0u64);
    for ((a, m), t) in asks.iter().zip(&made).zip(&tries) {
        for i in 0..2 {
            for (at, v) in m {
                states[i].set(&plan, *at, v[i]);
            }
            states[i].settle(&plan);
            states[i].keep();
        }
        let state = &mut states[1 - a.side];
        let (time, count) = timed(200, &mut || {
            for (at, v) in t {
                state.set(&plan, *at, *v);
                std::hint::black_box(state.settle(&plan));
                state.take_back();
            }
        });
        spent.0 += time;
        spent.1 += count;
    }
    row(
        "a move tried",
        "plan, on the other side",
        moves,
        Some(tried_least),
        Some(tried_examined[1]),
        spent,
    );
    let (mut turned, mut scratch) = (vec![0; x.compiled.terms()], vec![0; x.compiled.terms()]);
    let mut hand = |is_counted: bool| {
        timed(200, &mut || {
            for a in &asks {
                if is_counted {
                    x.compiled.counts(
                        &State {
                            mine: a.s.theirs,
                            theirs: a.s.mine,
                        },
                        &mut turned,
                    );
                }
                for (_, landing, _) in &a.tried {
                    std::hint::black_box(x.compiled.raw_after(
                        &turned,
                        &a.s,
                        *landing,
                        &mut scratch,
                    ));
                }
            }
        })
    };
    let with = hand(true);
    row(
        "a move tried",
        "written by hand, as in the search, with counting the position first",
        moves,
        None,
        None,
        with,
    );
    let t = timed(200, &mut || {
        for a in &asks {
            for (next, ..) in &a.tried {
                std::hint::black_box(x.compiled.raw(std::hint::black_box(next)));
            }
        }
    });
    row(
        "a move tried",
        "written by hand, everything again",
        moves,
        None,
        None,
        t,
    );

    // If a plan ran as one unit, it could be named once by the plan and all
    // that it was given: the commit and an identity of each cell.
    let contents: Vec<Vec<u8>> = asks
        .iter()
        .map(|a| {
            x.e.observation(&a.s)
                .iter()
                .flat_map(|(_, v)| knotrail::pin(&v.to_bits().to_le_bytes()))
                .chain(x.e.tip)
                .collect()
        })
        .collect();
    let t = timed(200, &mut || {
        for c in &contents {
            std::hint::black_box(knotrail::pin(std::hint::black_box(c)));
        }
    });
    row(
        "one name for a whole run",
        "SHA-256 of the commit and the identity of every cell",
        n,
        None,
        None,
        t,
    );
}
