//! ZERO-PERF: three workloads of Knotrail Zero for the engine.
//!
//!     perf observe MODEL [GAMES]     ZERO-PERF-001, sparse changes of a full state
//!     perf probe MODEL [GAMES]       ZERO-PERF-002, speculative moves taken back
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
/// Save a search that goes on, in different ways.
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
        _ => eprintln!("usage: perf observe|probe|checkpoint|spin"),
    }
}
