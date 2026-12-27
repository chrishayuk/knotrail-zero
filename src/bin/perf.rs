//! ZERO-PERF: three workloads of Knotrail Zero for the engine.
//!
//!     perf observe MODEL [GAMES]     ZERO-PERF-001, sparse changes of a full state
//!     perf probe MODEL [GAMES]       ZERO-PERF-002, speculative moves taken back
//!     perf views MODEL [GAMES]       ZERO-PERF-004, both sides kept, and a prepared plan
//!     perf replay MODEL [GAMES]      explanations made afterwards from a receipt
//!     perf storage [SIMS] [SAVES]    what the bytes of ZERO-PERF-003 are
//!     perf sparse [SIMS] [SAVES]     the same, giving only what differs
//!     perf checkpoint [SIMS] [SAVES] ZERO-PERF-003, saving a growing search
//!     perf spin MODEL MODE SECONDS   one mode of 001 in a loop, for a profiler
//!
//! Times are processor time of the calling thread. Every value is compared with
//! the compiled evaluator bit for bit, and a difference ends the run.
use knotrail::{compute::*, ordered2::*};
use knotrail_zero::arena::cpu;
use knotrail_zero::game::{Game, State, C4};
use knotrail_zero::knot::{load_search, say, search_edits, Evaluator, Ops, OUTPUT};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::model::{Compiled, Model, Placed};
use knotrail_zero::rng::Rng;
use knotrail_zero::plan::{Plan, State as Values};
use std::path::PathBuf;
use std::time::Instant;

/// Instructions this process has retired, which a busy machine changes far less
/// than times. 0 where the system does not tell.
fn instructions() -> u64 {
    #[cfg(target_os = "macos")]
    {
        let mut info: libc::rusage_info_v4 = unsafe { std::mem::zeroed() };
        let out = &mut info as *mut _ as *mut libc::rusage_info_t;
        if unsafe { libc::proc_pid_rusage(std::process::id() as i32, libc::RUSAGE_INFO_V4, out) } == 0 {
            return info.ri_instructions;
        }
    }
    0
}
/// What the least possible work is, counted without Knotrail.
struct Least {
    matches: Vec<(usize, Vec<Placed>)>,
    weights: Vec<f64>,
}
impl Least {
    fn new(game: &Game, model: &Model) -> Self {
        let matches = model.terms.iter().enumerate().flat_map(|(i, t)| t.template.placements(game).into_iter().map(move |p| (i, p))).collect();
        Least { matches, weights: model.terms.iter().map(|t| t.weight).collect() }
    }
    /// Cells that differ, and operations with an input whose value differs.
    fn between(&self, game: &Game, a: &State, b: &State) -> (u64, u64) {
        let at = |s: &State, p: &Placed| game.content(s, p.x as i32, p.y as i32);
        let mut cells = 0;
        for y in 0..game.h as i32 {
            for x in 0..game.w as i32 {
                cells += (game.content(a, x, y) != game.content(b, x, y)) as u64;
            }
        }
        let holds = |s: &State, m: &[Placed]| m.iter().all(|p| at(s, p) & p.mask != 0);
        let mut work = cells;
        let (mut touched, mut change) = (vec![false; self.weights.len()], vec![0i32; self.weights.len()]);
        for (term, m) in &self.matches {
            if m.iter().any(|p| at(a, p) != at(b, p)) {
                work += 1;
                let (x, y) = (holds(a, m), holds(b, m));
                touched[*term] |= x != y;
                change[*term] += y as i32 - x as i32;
            }
        }
        work += touched.iter().filter(|t| **t).count() as u64;
        work += change.iter().zip(&self.weights).any(|(c, w)| *c != 0 && *w != 0.0) as u64;
        (cells, work)
    }
}
/// The positions of random games, and whether each begins a game.
fn games(game: &Game, n: usize) -> Vec<(State, bool)> {
    let mut rng = Rng::new(31);
    let mut out = vec![];
    for _ in 0..n {
        let mut s = game.start();
        let mut first = true;
        while game.outcome(&s).is_none() {
            out.push((s, first));
            first = false;
            let moves = game.moves(&s);
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    out
}
/// The same board seen by the first player whoever is to move, so that a move
/// changes one cell.
fn fixed(game: &Game, s: &State) -> State {
    match game.ply(s) % 2 {
        0 => *s,
        _ => State { mine: s.theirs, theirs: s.mine },
    }
}
struct Setup {
    game: Game,
    e: Evaluator,
    compiled: Compiled,
    least: Least,
    dir: PathBuf,
}
fn setup(path: &str) -> Setup {
    let game = C4;
    let model = Model::from_text(&std::fs::read_to_string(path).expect("a model")).expect("a model");
    let dir = std::env::temp_dir().join(format!("zero-perf-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let mut e = Evaluator::create(&dir.join("e.knot"), &game).unwrap();
    e.install(&model, "perf").unwrap();
    let (nodes, uses) = e.counts(e.tip).unwrap();
    println!("graph: {nodes} occurrences, {uses} uses");
    Setup { game, compiled: model.compile(&game), least: Least::new(&game, &model), e, dir }
}
#[derive(Default)]
struct Tally {
    positions: u64,
    cells: u64,
    least: u64,
    examined: u64,
    ran: u64,
    time: f64,
    instructions: u64,
}
impl Tally {
    fn row(&self, name: &str) {
        let n = self.positions as f64;
        println!(
            "| {name} | {} | {:.1} | {:.1} | {:.1} | {:.1} | {:.1} | {:.2} | {:.0} |",
            self.positions, self.cells as f64 / n, self.least as f64 / n, self.examined as f64 / n, self.ran as f64 / n, 1e6 * self.time / n, 1e6 * self.time / self.examined.max(1) as f64, self.instructions as f64 / n / 1e3
        );
    }
    fn add(&mut self, s: Spent) {
        self.examined += s.logical.operations;
        self.ran += s.physical.operations;
    }
}
const MODES: [&str; 5] = ["observe-mover", "observe-fixed", "observe-fixed-traced", "intervene", "intervene-demand"];
/// One mode over a list of positions, with a fresh session.
fn observe(x: &Setup, mode: &str, positions: &[(State, bool)]) -> Tally {
    let graph = x.e.graph(x.e.tip).unwrap();
    let is_demand = mode == "intervene-demand";
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    if mode != "observe-fixed-traced" {
        assert!(session.skip_provenance(&graph).unwrap());
    }
    let view = |s: &State| if mode == "observe-mover" { *s } else { fixed(&x.game, s) };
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
            session.observe(&graph, x.e.observation(&now)).map(|_| ()).unwrap();
            t.add(session.spent());
            let v = *session.value(tick, OUTPUT).unwrap();
            if (tick + 1) % 256 == 0 {
                session.release(&graph, tick).unwrap();
            }
            v
        } else {
            let (old, new) = (x.e.observation(&before), x.e.observation(&now));
            for (a, b) in old.into_iter().zip(new).filter(|(a, b)| a.1 != b.1) {
                debug_assert_eq!(a.0, b.0);
                session.intervene(&graph, 0, b.0, Some(b.1)).map(|_| ()).unwrap();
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
        assert_eq!(value.to_bits(), x.compiled.raw(&now).to_bits(), "{mode} differs from the compiled evaluator");
        t.positions += 1;
        t.cells += cells;
        t.least += least;
        before = now;
    }
    t
}
fn head() {
    println!("| mode | positions | cells changed | least work | examined | ran | us per position | us per operation examined | thousand instructions per position |");
    println!("|---|---:|---:|---:|---:|---:|---:|---:|---:|");
}
fn plain(x: &Setup, positions: &[(State, bool)]) {
    let rounds = 200;
    let start = cpu();
    for _ in 0..rounds {
        for (s, _) in positions {
            std::hint::black_box(x.compiled.raw(std::hint::black_box(s)));
        }
    }
    println!("compiled evaluator: {:.2} us per position", 1e6 * (cpu() - start) / (rounds * positions.len()) as f64);
}
/// Every move of a position tried and taken back, then the move made.
fn probe(x: &Setup, positions: &[(State, bool)]) {
    let graph = x.e.graph(x.e.tip).unwrap();
    println!("| history before | moves tried | least work | examined | ran | us per move tried | us per move made | thousand instructions per move tried |");
    println!("|---:|---:|---:|---:|---:|---:|---:|---:|");
    for history in [0usize, 100, 1000] {
        let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
        assert!(session.skip_provenance(&graph).unwrap());
        // Earlier ticks, which the work below never touches.
        for i in 0..history {
            session.observe(&graph, x.e.observation(&fixed(&x.game, &positions[i % positions.len()].0))).map(|_| ()).unwrap();
        }
        let mut at = fixed(&x.game, &positions[0].0);
        let tick = session.ticks();
        session.observe(&graph, x.e.observation(&at)).map(|_| ()).unwrap();
        let (mut t, mut made, mut made_time) = (Tally::default(), 0u64, 0.0);
        for (s, _) in positions {
            let now = fixed(&x.game, s);
            let old = x.e.observation(&at);
            let start = cpu();
            for (a, b) in old.into_iter().zip(x.e.observation(&now)).filter(|(a, b)| a.1 != b.1) {
                debug_assert_eq!(a.0, b.0);
                session.intervene(&graph, tick, b.0, Some(b.1)).map(|_| ()).unwrap();
                made += 1;
            }
            made_time += cpu() - start;
            at = now;
            let held = session.value(tick, OUTPUT).unwrap().to_bits();
            assert_eq!(held, x.compiled.raw(&at).to_bits());
            for mv in x.game.moves(s).as_slice() {
                let next = fixed(&x.game, &x.game.play(s, *mv));
                let (_, least) = x.least.between(&x.game, &at, &next);
                let changed = x.e.observation(&at).into_iter().zip(x.e.observation(&next)).find(|(a, b)| a.1 != b.1).unwrap().1;
                let (start, begun) = (cpu(), instructions());
                let (v, spent) = session.probe(|p| {
                    p.intervene(&graph, tick, changed.0, Some(changed.1)).map(|_| ()).unwrap();
                    (*p.value(tick, OUTPUT).unwrap(), p.spent())
                });
                t.time += cpu() - start;
                t.instructions += instructions() - begun;
                t.add(spent);
                t.positions += 1;
                t.least += least;
                assert_eq!(v.to_bits(), x.compiled.raw(&next).to_bits(), "a trial differs");
                assert_eq!(session.value(tick, OUTPUT).unwrap().to_bits(), held, "a trial left something behind");
            }
        }
        let n = t.positions as f64;
        println!("| {history} | {} | {:.1} | {:.1} | {:.1} | {:.1} | {:.1} | {:.0} |", t.positions, t.least as f64 / n, t.examined as f64 / n, t.ran as f64 / n, 1e6 * t.time / n, 1e6 * made_time / made as f64, t.instructions as f64 / n / 1e3);
    }
}
/// The value for the player to move and the value after each legal move, in
/// several ways with the same bits. The model sees the board from the player
/// to move, so a state for each side is kept, and a move changes one cell in
/// both.
fn views(x: &Setup, positions: &[(State, bool)]) {
    let game = &x.game;
    let graph = x.e.graph(x.e.tip).unwrap();
    let start = cpu();
    let plan = Plan::new(&graph).unwrap();
    let prepared = cpu() - start;
    let start = cpu();
    let first = Values::new(&plan);
    let ran = cpu() - start;
    let (a, b) = plan.bytes();
    println!("plan: prepared in {:.2} ms, first run {:.3} ms, {a} bytes, {b} bytes for each state", 1e3 * prepared, 1e3 * ran);

    // One change: the cell and its content for the first and the second player.
    type Change = (Id2, [f64; 2]);
    let seen = |s: &State| [fixed(game, s), { let f = fixed(game, s); State { mine: f.theirs, theirs: f.mine } }];
    let between = |a: &State, b: &State| -> Vec<Change> {
        let (a, b) = (seen(a), seen(b));
        let sides = [0, 1].map(|i| (x.e.observation(&a[i]), x.e.observation(&b[i])));
        (0..sides[0].0.len()).filter(|&c| sides[0].0[c].1 != sides[0].1[c].1).map(|c| (sides[0].0[c].0, [sides[0].1[c].1, sides[1].1[c].1])).collect()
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
        let tried = game.moves(s).as_slice().iter().map(|&m| (game.play(s, m), game.landing(s, m), between(s, &game.play(s, m))[0])).collect();
        asks.push(Ask { s: *s, side: (game.ply(s) % 2) as usize, made: between(&before, s), tried });
        before = *s;
    }
    let last = seen(&positions[positions.len() - 1].0);
    let moves: u64 = asks.iter().map(|a| a.tried.len() as u64).sum();
    let least = |f: &dyn Fn(&Ask) -> u64| asks.iter().map(f).sum::<u64>() as f64;
    let side = |s: &State, i: usize| seen(s)[i];
    println!("{} positions, {moves} moves tried", asks.len());
    println!("| question | way | least work | examined | us | thousand instructions |");
    println!("|---|---|---:|---:|---:|---:|");
    let row = |question: &str, way: &str, n: u64, least: Option<f64>, examined: Option<u64>, (time, count): (f64, u64)| {
        let n = n as f64;
        let show = |v: Option<f64>| v.map_or("-".into(), |v| format!("{:.1}", v / n));
        println!("| {question} | {way} | {} | {} | {:.3} | {:.2} |", show(least), show(examined.map(|e| e as f64)), 1e6 * time / n, count as f64 / n / 1e3);
    };
    let timed = |rounds: u64, run: &mut dyn FnMut()| {
        run();
        let (start, begun) = (cpu(), instructions());
        for _ in 0..rounds {
            run();
        }
        ((cpu() - start) / rounds as f64, (instructions() - begun) / rounds)
    };
    let n = asks.len() as u64;

    // Position by position.
    let mut old = positions[positions.len() - 1].0;
    let mut mover = 0;
    for a in &asks {
        mover += x.least.between(game, &old, &a.s).1;
        old = a.s;
    }
    let both = least(&|a| { let at = asks.iter().position(|b| std::ptr::eq(a, b)).unwrap(); let p = if at == 0 { positions[positions.len() - 1].0 } else { asks[at - 1].s }; (0..2).map(|i| x.least.between(game, &side(&p, i), &side(&a.s, i)).1).sum() });
    // Knotrail, one tick for each side.
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    assert!(session.skip_provenance(&graph).unwrap());
    for s in &last {
        session.observe(&graph, x.e.observation(s)).map(|_| ()).unwrap();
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
            for i in 0..2 {
                session.intervene(&graph, i as u64, *id, Some(v[i])).map(|_| ()).unwrap();
                examined += session.spent().logical.operations;
                states[i].set(&plan, plan.place(*id), v[i]);
            }
        }
        for i in 0..2 {
            states[i].settle(&plan);
            states[i].keep();
            for (at, id) in plan.ids().iter().enumerate() {
                assert_eq!(session.value(i as u64, *id).unwrap().to_bits(), states[i].value(at).to_bits(), "operation {id} differs from Knotrail");
            }
        }
        let bits = x.compiled.raw(&a.s).to_bits();
        assert_eq!(session.value(a.side as u64, OUTPUT).unwrap().to_bits(), bits);
        assert_eq!(states[a.side].value(plan.place(OUTPUT)).to_bits(), bits);
        // After a move the other one is to move.
        let i = 1 - a.side;
        for (next, _, (id, v)) in &a.tried {
            let bits = x.compiled.raw(next).to_bits();
            let (value, spent) = session.probe(|p| {
                p.intervene(&graph, i as u64, *id, Some(v[i])).map(|_| ()).unwrap();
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
    let observed: Vec<Vec<(usize, f64)>> = asks.iter().map(|a| x.e.observation(&a.s).into_iter().map(|(id, v)| (plan.place(id), v)).collect()).collect();
    for (a, o) in asks.iter().zip(&observed) {
        for (i, v) in o {
            lone.set(&plan, *i, *v);
        }
        assert_eq!(lone.settle(&plan).to_bits(), x.compiled.raw(&a.s).to_bits());
        lone.keep();
    }
    let lone_examined = lone.examined;

    let knot = observe(x, "observe-mover", positions);
    row("the next position", "Knotrail, seen by the player to move", knot.positions, Some(knot.least as f64), Some(knot.examined), (knot.time, knot.instructions));
    let t = timed(1, &mut || {
        for a in &asks {
            for (id, v) in &a.made {
                for i in 0..2 {
                    session.intervene(&graph, i as u64, *id, Some(v[i])).map(|_| ()).unwrap();
                }
            }
            std::hint::black_box(session.value(a.side as u64, OUTPUT));
        }
    });
    row("the next position", "Knotrail, both sides kept", n, Some(both), Some(examined), t);
    let t = timed(200, &mut || {
        for o in &observed {
            for (i, v) in o {
                lone.set(&plan, *i, *v);
            }
            std::hint::black_box(lone.settle(&plan));
            lone.keep();
        }
    });
    row("the next position", "plan, seen by the player to move", n, Some(mover as f64), Some(lone_examined), t);
    let made: Vec<Vec<(usize, [f64; 2])>> = asks.iter().map(|a| a.made.iter().map(|(id, v)| (plan.place(*id), *v)).collect()).collect();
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
    row("the next position", "plan, both sides kept", n, Some(both), Some(plan_examined), t);
    let t = timed(200, &mut || {
        for a in &asks {
            std::hint::black_box(x.compiled.raw(std::hint::black_box(&a.s)));
        }
    });
    row("the next position", "written by hand, everything again", n, None, None, t);

    // Every legal move tried and taken back. Making the move is not counted.
    let tried_least = least(&|a| a.tried.iter().map(|(next, ..)| x.least.between(game, &side(&a.s, 1 - a.side), next).1).sum());
    let mut spent = (0.0, 0u64);
    for a in &asks {
        for (id, v) in &a.made {
            for i in 0..2 {
                session.intervene(&graph, i as u64, *id, Some(v[i])).map(|_| ()).unwrap();
            }
        }
        let i = 1 - a.side;
        let (start, begun) = (cpu(), instructions());
        for (_, _, (id, v)) in &a.tried {
            std::hint::black_box(session.probe(|p| {
                p.intervene(&graph, i as u64, *id, Some(v[i])).map(|_| ()).unwrap();
                *p.value(i as u64, OUTPUT).unwrap()
            }));
        }
        spent.0 += cpu() - start;
        spent.1 += instructions() - begun;
    }
    row("a move tried", "Knotrail, a probe on the other side", moves, Some(tried_least), Some(tried_examined[0]), spent);
    let tries: Vec<Vec<(usize, f64)>> = asks.iter().map(|a| a.tried.iter().map(|(_, _, (id, v))| (plan.place(*id), v[1 - a.side])).collect()).collect();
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
    row("a move tried", "plan, on the other side", moves, Some(tried_least), Some(tried_examined[1]), spent);
    let (mut turned, mut scratch) = (vec![0; x.compiled.terms()], vec![0; x.compiled.terms()]);
    let mut hand = |is_counted: bool| {
        timed(200, &mut || {
            for a in &asks {
                if is_counted {
                    x.compiled.counts(&State { mine: a.s.theirs, theirs: a.s.mine }, &mut turned);
                }
                for (_, landing, _) in &a.tried {
                    std::hint::black_box(x.compiled.raw_after(&turned, &a.s, *landing, &mut scratch));
                }
            }
        })
    };
    let with = hand(true);
    row("a move tried", "written by hand, as in the search, with counting the position first", moves, None, None, with);
    let t = timed(200, &mut || {
        for a in &asks {
            for (next, ..) in &a.tried {
                std::hint::black_box(x.compiled.raw(std::hint::black_box(next)));
            }
        }
    });
    row("a move tried", "written by hand, everything again", moves, None, None, t);

    // If a plan ran as one unit, it could be named once by the plan and all
    // that it was given: the commit and an identity of each cell.
    let contents: Vec<Vec<u8>> = asks.iter().map(|a| x.e.observation(&a.s).iter().flat_map(|(_, v)| knotrail::pin(&v.to_bits().to_le_bytes())).chain(x.e.tip).collect()).collect();
    let t = timed(200, &mut || {
        for c in &contents {
            std::hint::black_box(knotrail::pin(std::hint::black_box(c)));
        }
    });
    row("one name for a whole run", "SHA-256 of the commit and the identity of every cell", n, None, None, t);
}
type Id2 = knotrail::Id;
/// What a prepared run leaves behind: enough to run it again, and a name that
/// covers all of it. Nothing about single operations.
#[derive(Clone)]
struct Receipt {
    commit: knotrail::Pin,
    /// The rules of the operations, as the session names them.
    rules: knotrail::Pin,
    inputs: Vec<(Id2, f64)>,
    output: f64,
    name: knotrail::Pin,
}
impl Receipt {
    fn new(commit: knotrail::Pin, inputs: Vec<(Id2, f64)>, output: f64) -> Self {
        let mut r = Receipt { commit, rules: Operations::version(&Ops), inputs, output, name: [0; 32] };
        r.name = r.digest();
        r
    }
    fn digest(&self) -> knotrail::Pin {
        let mut bytes = b"knotrail-zero run 1".to_vec();
        bytes.extend(self.commit);
        bytes.extend(self.rules);
        bytes.extend((self.inputs.len() as u64).to_le_bytes());
        for (id, v) in &self.inputs {
            bytes.extend(id.to_le_bytes());
            bytes.extend(v.to_bits().to_le_bytes());
        }
        bytes.extend(self.output.to_bits().to_le_bytes());
        knotrail::pin(&bytes)
    }
}
/// Run a receipt again in a session that knows nothing else. None if the
/// receipt was altered or the output is another one.
fn explain<'e>(e: &'e Evaluator, r: &Receipt) -> Option<Session<Ops>> {
    if r.digest() != r.name || r.rules != Operations::version(&Ops) {
        return None;
    }
    let graph = e.graph(r.commit).ok()?;
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).ok()?;
    session.observe(&graph, r.inputs.iter().copied()).ok()?;
    (session.value(0, OUTPUT)?.to_bits() == r.output.to_bits()).then_some(session)
}
/// Explanations made afterwards, from a receipt alone, against those that a
/// full session had at the time.
fn replay(x: &Setup, positions: &[(State, bool)]) {
    let graph = x.e.graph(x.e.tip).unwrap();
    let plan = Plan::new(&graph).unwrap();
    let mut state = Values::new(&plan);
    // The full session keeps provenance and goes through all positions.
    let mut full = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    let mut receipts = vec![];
    let (mut made, mut n) = ((0.0, 0u64), 0u64);
    for (s, _) in positions {
        let inputs = x.e.observation(s);
        full.observe(&graph, inputs.iter().copied()).map(|_| ()).unwrap();
        for (id, v) in &inputs {
            state.set(&plan, plan.place(*id), *v);
        }
        let out = state.settle(&plan);
        state.keep();
        // Many at once, or the clocks cost more than what they measure.
        let (start, begun) = (cpu(), instructions());
        for _ in 0..200 {
            std::hint::black_box(Receipt::new(x.e.tip, std::hint::black_box(inputs.clone()), out));
        }
        made.0 += (cpu() - start) / 200.0;
        made.1 += (instructions() - begun) / 200;
        receipts.push(Receipt::new(x.e.tip, inputs, out));
        n += 1;
    }
    let (mut same_value, mut same_cause, mut same_provenance, mut all) = (0u64, 0u64, 0u64, 0u64);
    let mut again = (0.0, 0u64);
    for (tick, r) in receipts.iter().enumerate() {
        let (start, begun) = (cpu(), instructions());
        let session = explain(&x.e, r).expect("a receipt that holds");
        again.0 += cpu() - start;
        again.1 += instructions() - begun;
        for id in plan.ids() {
            let (a, b) = (tick as u64, 0);
            all += 1;
            same_value += (full.value(a, *id).map(|v| v.to_bits()) == session.value(b, *id).map(|v| v.to_bits())) as u64;
            same_cause += (full.cause(a, *id).is_some() && full.cause(a, *id) == session.cause(b, *id)) as u64;
            same_provenance += (full.provenance(a, *id).is_some() && full.provenance(a, *id) == session.provenance(b, *id)) as u64;
        }
    }
    assert!(all == same_value && all == same_cause && all == same_provenance, "an explanation made afterwards differs: {all} results, {same_value} values, {same_cause} causes, {same_provenance} provenances");
    println!("{n} positions, {all} results of single operations explained afterwards");
    println!("the same as in the full session: values {same_value}, causes {same_cause}, provenances {same_provenance}");
    println!("a receipt with its name: {:.1} thousand instructions, {:.2} us, {} bytes if written plainly", made.1 as f64 / n as f64 / 1e3, 1e6 * made.0 / n as f64, 32 * 3 + 8 + receipts[0].inputs.len() * 16);
    println!("explaining one run: {:.0} thousand instructions, {:.2} ms", again.1 as f64 / n as f64 / 1e3, 1e3 * again.0 / n as f64);
    // One input told wrongly. How often does the output alone give it away?
    let (mut wrong, mut seen, mut named) = (0u64, 0u64, 0u64);
    for r in &receipts {
        for i in 0..r.inputs.len() {
            for other in [1.0, 2.0, 4.0] {
                if r.inputs[i].1 == other {
                    continue;
                }
                let mut bad = r.clone();
                bad.inputs[i].1 = other;
                wrong += 1;
                named += explain_name(&bad) as u64;
                for (id, v) in &bad.inputs {
                    state.set(&plan, plan.place(*id), *v);
                }
                seen += (state.settle(&plan).to_bits() != r.output.to_bits()) as u64;
                state.keep();
            }
        }
    }
    println!("one input told wrongly, {wrong} ways: the output gives it away in {seen}, the name in {named}");
}
fn explain_name(r: &Receipt) -> bool {
    r.digest() != r.name
}
/// What a save consists of, by reading the segment that a commit makes.
fn storage(sims: u32, saves: usize) {
    println!("| save | positions | new | changed | directory KB | edits KB | chunks KB | other KB | chunks | all KB | the same graph alone, chunks KB |");
    println!("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|");
    let mut search = Search::new(C4, C4.start(), Leaf::Rollout, Config::new(sims), Rng::new(1));
    let mut store = Store::new();
    let mut tip = None;
    let mut last: Vec<knotrail_zero::dump::DumpNode> = vec![];
    let parts = |segment: &[u8]| {
        let word = |at: usize| u64::from_le_bytes(segment[at..at + 8].try_into().unwrap()) as usize;
        let count = word(8);
        let mut kb = std::collections::BTreeMap::new();
        for i in 0..count {
            let entry = 32 + 48 * i;
            let (offset, len) = (word(entry + 32), word(entry + 40));
            assert_eq!(&segment[offset..offset + 4], b"KTR2");
            let sum = kb.entry(segment[offset + 4]).or_insert((0usize, 0usize));
            *sum = (sum.0 + len.next_multiple_of(8), sum.1 + 1);
        }
        let head = 32 + 48 * count;
        assert_eq!(head + kb.values().map(|k| k.0).sum::<usize>(), segment.len(), "bytes not accounted for");
        (head, kb)
    };
    for save in 1..=saves {
        for _ in 0..sims {
            search.simulate();
        }
        let dump = search.dump();
        let edits = search_edits(&dump, last.len() as u64).unwrap();
        let next = commit(&store, tip.as_slice(), &edits).unwrap();
        let (head, kb) = parts(next.segment().bytes());
        let get = |k: u8| kb.get(&k).copied().unwrap_or((0, 0));
        let (x, t) = (get(b'X'), get(b'T'));
        let all = next.segment().bytes().len();
        let empty = Store::new();
        let alone = commit(&empty, &[], &search_edits(&dump, 0).unwrap()).unwrap();
        let alone = parts(alone.segment().bytes()).1.get(&b'T').unwrap().0;
        let changed = last.iter().zip(&dump.nodes).filter(|(a, b)| a != b).count();
        let k = |b: usize| b as f64 / 1e3;
        println!(
            "| {save} | {} | {} | {changed} | {:.0} | {:.0} | {:.0} | {:.1} | {} | {:.0} | {:.0} |",
            dump.nodes.len(), dump.nodes.len() - last.len(), k(head), k(x.0), k(t.0), k(all - head - x.0 - t.0), t.1, k(all), k(alone)
        );
        tip = Some(next.admit(&mut store).unwrap());
        last = dump.nodes;
    }
}
/// Save a search that goes on, in different ways.
/// How much of a save goes away if only what differs from the last save is
/// given. Three histories of the same search, each on its own store.
fn sparse(sims: u32, saves: usize) {
    println!("| save | given | edits | uses given | of these new or changed | directory KB | edits KB | chunks KB | all KB |");
    println!("|---:|---|---:|---:|---:|---:|---:|---:|---:|");
    let mut search = Search::new(C4, C4.start(), Leaf::Rollout, Config::new(sims), Rng::new(1));
    let mut stores = [Store::new(), Store::new(), Store::new()];
    let mut tips = [None; 3];
    let mut sums = [0usize; 3];
    let mut had = 0;
    let key = |e: &Edit| match e {
        Edit::PutNode(id, _) => (0u8, *id),
        Edit::SetRow(id, _) => (1, *id),
        _ => panic!("an edit that a growing search does not make"),
    };
    let mut last: std::collections::HashMap<(u8, Id2), String> = Default::default();
    let mut uses: std::collections::HashMap<Id2, String> = Default::default();
    for save in 1..=saves {
        for _ in 0..sims {
            search.simulate();
        }
        let dump = search.dump();
        let all = search_edits(&dump, had).unwrap();
        had = dump.nodes.len() as u64;
        let text: std::collections::HashMap<_, _> = all.iter().map(|e| (key(e), format!("{e:?}"))).collect();
        let some: Vec<Edit> = all.iter().filter(|e| last.get(&key(e)) != Some(&text[&key(e)])).cloned().collect();
        // A row that keeps its uses can be corrected use by use.
        let mut fine = vec![];
        for e in &some {
            match e {
                Edit::SetRow(owner, row) if last.contains_key(&(1, *owner)) && row.iter().all(|u| uses.contains_key(&u.id)) => {
                    fine.extend(row.iter().filter(|u| uses[&u.id] != format!("{u:?}")).cloned().map(Edit::ReplaceEdge));
                }
                _ => fine.push(e.clone()),
            }
        }
        let mut states = vec![];
        for (i, (name, edits)) in [("everything", &all), ("what differs", &some), ("what differs, use by use", &fine)].into_iter().enumerate() {
            let next = commit(&stores[i], tips[i].as_slice(), edits).unwrap();
            let segment = next.segment().bytes();
            let word = |at: usize| u64::from_le_bytes(segment[at..at + 8].try_into().unwrap()) as usize;
            let (mut x, mut t) = (0, 0);
            for k in 0..word(8) {
                let (offset, len) = (word(64 + 48 * k), word(72 + 48 * k).next_multiple_of(8));
                match segment[offset + 4] {
                    b'X' => x += len,
                    b'T' => t += len,
                    _ => {}
                }
            }
            let (mut given, mut changed) = (0, 0);
            for e in edits {
                let row = match e {
                    Edit::SetRow(_, row) => &row[..],
                    Edit::ReplaceEdge(u) => std::slice::from_ref(u),
                    _ => &[],
                };
                given += row.len();
                changed += row.iter().filter(|u| uses.get(&u.id) != Some(&format!("{u:?}"))).count();
            }
            sums[i] += segment.len();
            let kb = |b: usize| b as f64 / 1e3;
            println!("| {save} | {name} | {} | {given} | {changed} | {:.0} | {:.0} | {:.0} | {:.0} |", edits.len(), kb(32 + 48 * word(8)), kb(x), kb(t), kb(segment.len()));
            let pin = next.admit(&mut stores[i]).unwrap();
            states.push(Graph::open(&stores[i], pin).unwrap().state());
            tips[i] = Some(pin);
        }
        assert!(states.iter().all(|s| *s == states[0]), "leaving out what is the same gives another graph");
        last = text;
        for e in &all {
            if let Edit::SetRow(_, row) = e {
                uses.extend(row.iter().map(|u| (u.id, format!("{u:?}"))));
            }
        }
    }
    println!("all saves: everything {:.1} MB, what differs {:.1} MB, use by use {:.1} MB, the same graph after each", sums[0] as f64 / 1e6, sums[1] as f64 / 1e6, sums[2] as f64 / 1e6);
}
fn checkpoint(sims: u32, saves: usize) {
    println!("| way | verify | save | positions | new | rewritten the same | edits | open ms | make edits ms | commit ms | publish ms | wall ms | file MB | read back |");
    println!("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|");
    for (way, verify) in [("everything", Verify::OnRead), ("everything", Verify::Now), ("changed", Verify::OnRead), ("changed", Verify::Now), ("everything, new file", Verify::OnRead)] {
        let dir = std::env::temp_dir().join(format!("zero-perf-c-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let mut file = dir.join("s.knot");
        let mut search = Search::new(C4, C4.start(), Leaf::Rollout, Config::new(sims), Rng::new(1));
        let mut last: Option<knotrail_zero::dump::SearchDump> = None;
        for save in 1..=saves {
            for _ in 0..sims {
                search.simulate();
            }
            let dump = search.dump();
            if way.ends_with("new file") {
                file = dir.join(format!("s{save}.knot"));
                last = None;
            }
            let had = last.as_ref().map_or(0, |d| d.nodes.len());
            // Numbers are given in order and kept, so a position keeps its number.
            // A use also changes when the position after its move becomes stored.
            let new: std::collections::HashSet<(u64, u64)> = dump.nodes[had..].iter().map(|n| (n.mine, n.theirs)).collect();
            let same: Vec<bool> = (0..dump.nodes.len())
                .map(|i| {
                    let n = &dump.nodes[i];
                    let s = State { mine: n.mine, theirs: n.theirs };
                    let gained = |e: &knotrail_zero::dump::DumpEdge| {
                        let c = C4.play(&s, e.mv);
                        new.contains(&(c.mine, c.theirs))
                    };
                    last.as_ref().and_then(|d| d.nodes.get(i)).is_some_and(|o| o == n) && !n.edges.iter().any(gained)
                })
                .collect();
            let wall = Instant::now();
            let mut repository = match file.exists() {
                true => Repository::open(&file, Durability::System),
                false => Repository::create(&file, Durability::System),
            }
            .unwrap();
            let mut store = repository.load(verify).unwrap();
            let opened = wall.elapsed().as_secs_f64();
            let tip = repository.head("main").unwrap();
            let a = cpu();
            let mut edits = search_edits(&dump, had as u64).unwrap();
            if way == "changed" {
                edits.retain(|e| match e {
                    Edit::PutNode(id, _) | Edit::SetRow(id, _) if *id >= 2 => !same.get(*id as usize - 2).copied().unwrap_or(false),
                    _ => true,
                });
            }
            let b = cpu();
            let count = edits.len();
            let next = commit(&store, tip.as_slice(), &edits).map_err(say).unwrap();
            let c = cpu();
            let pause = Instant::now();
            if way == "changed" {
                // The commits differ, since a commit covers its edits. The graphs must not.
                let all = commit(&store, tip.as_slice(), &search_edits(&dump, had as u64).unwrap()).unwrap();
                let all = all.admit(&mut store).unwrap();
                let some = commit(&store, tip.as_slice(), &edits).unwrap().admit(&mut store).unwrap();
                let state = |pin| Graph::open(&store, pin).unwrap().state();
                assert!(state(all) == state(some), "leaving out what is the same gives another graph");
            }
            let pause = pause.elapsed().as_secs_f64();
            let c2 = cpu();
            repository.publish("main", &next, &[]).unwrap();
            let d = cpu();
            let wall = wall.elapsed().as_secs_f64() - pause;
            drop(store);
            drop(repository);
            let back = load_search(&file, "main").unwrap() == dump;
            assert!(back, "the search read back differs");
            println!(
                "| {way} | {verify:?} | {save} | {} | {} | {} | {count} | {:.0} | {:.0} | {:.0} | {:.0} | {:.0} | {:.1} | equal |",
                dump.nodes.len(), dump.nodes.len() - had, same.iter().filter(|s| **s).count(), 1e3 * opened, 1e3 * (b - a), 1e3 * (c - b), 1e3 * (d - c2), 1e3 * wall, std::fs::metadata(&file).unwrap().len() as f64 / 1e6
            );
            last = Some(dump);
        }
        let _ = std::fs::remove_dir_all(&dir);
    }
}
fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let number = |i: usize, or: usize| args.get(i).map_or(or, |a| a.parse().expect("a number"));
    match args.first().map(String::as_str) {
        Some("observe") => {
            let x = setup(&args[1]);
            let positions = games(&x.game, number(2, 10));
            head();
            for mode in MODES {
                observe(&x, mode, &positions).row(mode);
            }
            plain(&x, &positions);
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("probe") => {
            let x = setup(&args[1]);
            probe(&x, &games(&x.game, number(2, 4)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("views") => {
            let x = setup(&args[1]);
            views(&x, &games(&x.game, number(2, 10)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("replay") => {
            let x = setup(&args[1]);
            replay(&x, &games(&x.game, number(2, 10)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("sparse") => sparse(number(1, 10_000) as u32, number(2, 3)),
        Some("storage") => storage(number(1, 10_000) as u32, number(2, 3)),
        Some("checkpoint") => checkpoint(number(1, 10_000) as u32, number(2, 3)),
        Some("spin") => {
            let x = setup(&args[1]);
            let positions = games(&x.game, 10);
            let start = Instant::now();
            while start.elapsed().as_secs() < number(3, 10) as u64 {
                observe(&x, &args[2], &positions);
            }
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        _ => eprintln!("usage: perf observe|probe|views|replay|checkpoint|storage|sparse|spin"),
    }
}
