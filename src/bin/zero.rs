//! The experiments. Each prints plain lines and, where asked, writes files.
use knotrail_zero::arena::{cpu, greedy, play_match, Kind, Player};
use knotrail_zero::game::{Game, State, C4, TTT};
use knotrail_zero::learn::{self, Cfg};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::model::{Compiled, Model};
use knotrail_zero::rng::Rng;
use knotrail_zero::selfplay::{self_play, Play, Sample};
use knotrail_zero::solve::{solve_all, Solver};
use knotrail_zero::par;
use std::collections::HashMap;
use std::io::Write;
use std::sync::Arc;

fn arg<T: std::str::FromStr>(args: &[String], name: &str, default: T) -> T {
    let key = format!("--{name}");
    args.iter().position(|a| *a == key).and_then(|i| args.get(i + 1)).and_then(|v| v.parse().ok()).unwrap_or(default)
}
fn load(path: &str) -> Model {
    Model::from_text(&std::fs::read_to_string(path).expect("a model file")).expect("a model")
}
fn game_of(args: &[String]) -> Game {
    Game::by_name(&arg(args, "game", "tic-tac-toe".to_string())).expect("a game")
}

/// Whether a move keeps the value of the position.
fn keeps(game: &Game, truth: &HashMap<State, i8>, s: &State, mv: u8) -> bool {
    -truth[&game.play(s, mv)] == truth[s]
}

/// ZERO-001: tic-tac-toe, every position against the complete solution.
fn truth(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let game = TTT;
    let all = solve_all(&game);
    let mut open: Vec<State> = all.keys().copied().filter(|s| game.outcome(s).is_none()).collect();
    open.sort();
    let count = |v: i8| open.iter().filter(|s| all[*s] == v).count();
    println!("positions: {} reachable, {} not finished", all.len(), open.len());
    println!("for the player to move: {} won, {} drawn, {} lost; the start is {}", count(1), count(0), count(-1), all[&game.start()]);
    let chance: f64 = open.iter().map(|s| {
        let moves = game.moves(s);
        moves.as_slice().iter().filter(|&&m| keeps(&game, &all, s, m)).count() as f64 / moves.n as f64
    }).sum::<f64>() / open.len() as f64;
    println!("a random move keeps the value in {:.4} of positions", chance);
    println!("| simulations | shared | moves that keep the value | positions stored, mean | playout moves, mean | ms per position |");
    println!("|---:|---|---:|---:|---:|---:|");
    for sims in [25u32, 100, 400, 1600, 6400] {
        for share in [false, true] {
            let rows = par::map(&open, threads, |i, s| {
                let start = cpu();
                let mut search = Search::new(game, *s, Leaf::Rollout, Config { share, ..Config::new(sims) }, Rng::of(11, sims as u64, i as u64));
                search.run();
                (keeps(&game, &all, s, search.best().0), search.nodes(), search.playout_moves, cpu() - start)
            });
            let n = rows.len() as f64;
            println!(
                "| {sims} | {} | {} of {} ({:.4}) | {:.1} | {:.0} | {:.3} |",
                if share { "graph" } else { "tree" },
                rows.iter().filter(|r| r.0).count(), rows.len(),
                rows.iter().filter(|r| r.0).count() as f64 / n,
                rows.iter().map(|r| r.1 as f64).sum::<f64>() / n,
                rows.iter().map(|r| r.2 as f64).sum::<f64>() / n,
                1000.0 * rows.iter().map(|r| r.3).sum::<f64>() / n,
            );
        }
    }
}

/// How a model does against the complete solution of a small game.
fn against_truth(game: &Game, all: &HashMap<State, i8>, model: &Model, sims: u32, threads: usize) -> (f64, f64, f64, f64) {
    let compiled = model.compile(game);
    let mut open: Vec<State> = all.keys().copied().filter(|s| game.outcome(s).is_none()).collect();
    open.sort();
    let n = open.len() as f64;
    let no_search = open.iter().filter(|s| keeps(game, all, s, greedy(game, &compiled, s).0)).count() as f64 / n;
    let sign = open.iter().filter(|s| {
        let v = compiled.value(s);
        (if v > 0.33 { 1 } else if v < -0.33 { -1 } else { 0 }) == all[*s]
    }).count() as f64 / n;
    let with = par::map(&open, threads, |i, s| {
        let mut search = Search::new(*game, *s, Leaf::Lookahead(&compiled), Config::new(sims), Rng::of(13, 1, i as u64));
        search.run();
        keeps(game, all, s, search.best().0)
    }).iter().filter(|k| **k).count() as f64 / n;
    let plain = par::map(&open, threads, |i, s| {
        let mut search = Search::new(*game, *s, Leaf::Rollout, Config::new(sims), Rng::of(13, 2, i as u64));
        search.run();
        keeps(game, all, s, search.best().0)
    }).iter().filter(|k| **k).count() as f64 / n;
    (no_search, sign, with, plain)
}

fn targets(samples: &[Sample], hold: bool) -> Vec<(State, f64)> {
    samples.iter().filter(|s| (s.game % 10 == 0) == hold).map(|s| (s.s, 0.5 * s.z + 0.5 * s.q)).collect()
}

/// ZERO-002: self-play, revision, qualification, generation after generation.
fn learn_loop(args: &[String]) {
    let game = game_of(args);
    let small = game == TTT;
    let seed: u64 = arg(args, "seed", 1);
    let threads = arg(args, "threads", 8);
    let generations: u32 = arg(args, "generations", if small { 6 } else { 8 });
    let games = arg(args, "games", if small { 600 } else { 1200 });
    let sims = arg(args, "sims", if small { 50 } else { 200 });
    let pairs = arg(args, "pairs", 50);
    let out: String = arg(args, "out", format!("work/{}-{seed}", game.name));
    std::fs::create_dir_all(&out).unwrap();
    let mut log = std::fs::File::create(format!("{out}/log.txt")).unwrap();
    let mut say = |line: String| {
        println!("{line}");
        writeln!(log, "{line}").unwrap();
    };
    let mut cfg = Cfg::new(threads);
    cfg.span = arg(args, "span", (game.w.min(game.h) as i32).min(4));
    cfg.rounds = arg(args, "rounds", cfg.rounds);
    cfg.grow = arg(args, "grow", cfg.grow);
    cfg.gain = arg(args, "gain", cfg.gain);
    cfg.terms = arg(args, "terms", cfg.terms);
    cfg.better = arg(args, "better", cfg.better);
    cfg.beam = arg(args, "beam", cfg.beam);
    cfg.cells = arg(args, "cells", cfg.cells);
    let opening = if small { 2 } else { 4 };
    // A candidate has already predicted held-out games better. It replaces
    // the holder unless it plays worse. A higher bar, such as the 55% of
    // AlphaGo Zero, stalls in a game that good players draw.
    let bar: f64 = arg(args, "gate", 0.5);
    let all = if small { Some(solve_all(&game)) } else { None };
    let play = Play { games, sims, kind: Kind::Rollout, warm: if small { 3 } else { 8 }, wander: arg(args, "wander", if small { 0.1 } else { 0.03 }), threads, prove: args.iter().any(|a| a == "--prove") };
    say(format!("game {} seed {seed} generations {generations} games {games} simulations {sims} span {} cells {} gate {bar}{}", game.name, cfg.span, cfg.cells, if play.prove { " with proved values" } else { "" }));
    let mut model = Model::default();
    let mut data: Vec<Vec<Sample>> = vec![];
    let start = std::time::Instant::now();
    data.push(self_play(&game, None, &play, seed * 1000, 0));
    say(format!("generation 0: {} positions from playouts alone, {:.0} s", data[0].len(), start.elapsed().as_secs_f64()));
    std::fs::write(format!("{out}/gen-0.model"), model.to_text()).unwrap();
    for generation in 1..=generations {
        let window: Vec<Sample> = data.iter().rev().take(3).flatten().copied().collect();
        let (train, hold) = (targets(&window, false), targets(&window, true));
        let (candidate, report) = learn::revise(&game, &model, &train, &hold, &cfg, generation, seed * 1000 + generation as u64);
        let compiled = Arc::new(candidate.compile(&game));
        let challenger = Player::learned(sims, Kind::Lookahead, &compiled);
        let holder = if model.terms.is_empty() { Player::rollout(sims) } else { Player::learned(sims, Kind::Lookahead, &Arc::new(model.compile(&game))) };
        let gate = play_match(&game, &challenger, &holder, pairs, opening, seed * 77 + generation as u64, threads);
        let accepted = gate.points() >= bar;
        say(format!(
            "generation {generation}: train {} hold {} | held-out error {:.4} -> fitted {:.4} -> grown {:.4} | +{} terms in {} rounds, -{} | {} terms | against the holder {} | {}",
            train.len(), hold.len(), report.hold_before, report.hold_fitted, report.hold_after, report.added.len(), report.rounds_kept, report.dropped,
            candidate.terms.len(), gate.show(), if accepted { "ACCEPTED" } else { "rejected" }
        ));
        for (shown, gain) in &report.added {
            say(format!("    new {gain:.4} {shown}"));
        }
        std::fs::write(format!("{out}/candidate-{generation}.model"), candidate.to_text()).unwrap();
        if accepted {
            model = candidate;
        }
        std::fs::write(format!("{out}/gen-{generation}.model"), model.to_text()).unwrap();
        if let Some(all) = &all {
            let (no_search, sign, with, plain) = against_truth(&game, all, &model, sims, threads);
            say(format!("    against the solution: no search {no_search:.4}, value class {sign:.4}, with {sims} simulations {with:.4}, playouts with {sims} simulations {plain:.4}"));
        } else {
            let compiled = Arc::new(model.compile(&game));
            let base = play_match(&game, &Player::learned(sims, Kind::Lookahead, &compiled), &Player::rollout(sims), pairs / 2, opening, seed * 99 + generation as u64, threads);
            let none = play_match(&game, &Player::Greedy(compiled.clone()), &Player::rollout(sims), pairs / 2, opening, seed * 98 + generation as u64, threads);
            say(format!("    against playouts with {sims} simulations: with search {}, without search {}", base.show(), none.show()));
        }
        let compiled = model.compile(&game);
        let next = Play { kind: Kind::Lookahead, ..play };
        let from = data.iter().map(|d| d.last().map(|s| s.game + 1).unwrap_or(0)).max().unwrap_or(0);
        data.push(self_play(&game, if model.terms.is_empty() { None } else { Some(&compiled) }, &next, seed * 1000 + generation as u64, from));
        say(format!("    {} new positions, {:.0} s so far", data.last().unwrap().len(), start.elapsed().as_secs_f64()));
    }
    std::fs::write(format!("{out}/final.model"), model.to_text()).unwrap();
    // Experience for others to test on: the last generation's held-out games.
    let hold = targets(data.last().unwrap(), true);
    let text: String = hold.iter().map(|(s, y)| format!("{} {} {y:?}\n", s.mine, s.theirs)).collect();
    std::fs::write(format!("{out}/held-out.txt"), text).unwrap();
    say(format!("done: {} terms, {:.0} s", model.terms.len(), start.elapsed().as_secs_f64()));
}

fn show(args: &[String]) {
    let model = load(&args[0]);
    println!("bias {:.4}, {} terms", model.bias, model.terms.len());
    let mut terms: Vec<_> = model.terms.iter().collect();
    terms.sort_by(|a, b| b.weight.abs().total_cmp(&a.weight.abs()));
    for t in terms {
        println!("{:+.4}  gen {}  {:<12} {}", t.weight, t.born, t.template.picture(), t.template.show());
    }
}

fn held_out(path: &str) -> Vec<(State, f64)> {
    std::fs::read_to_string(path).expect("held-out positions").lines().filter_map(|l| {
        let mut w = l.split_whitespace();
        Some((State { mine: w.next()?.parse().ok()?, theirs: w.next()?.parse().ok()? }, w.next()?.parse().ok()?))
    }).collect()
}

/// ZERO-004: every kind of player against the same two references, with the
/// processor time each needs for a move.
fn arena(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let seed: u64 = arg(args, "seed", 1);
    let opening = if game == TTT { 2 } else { 4 };
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&game));
    println!("model: {} terms, {} placement tests per evaluation", model.terms(), model.tests());
    let refs = [Player::rollout(arg(args, "ref1", 300)), Player::rollout(arg(args, "ref2", 3000))];
    let mut players = vec![Player::Random];
    for sims in [30, 100, 300, 1000, 3000, 10000, 30000] {
        players.push(Player::rollout(sims));
    }
    players.push(Player::Greedy(model.clone()));
    for sims in [10, 30, 100, 300, 1000, 3000] {
        players.push(Player::learned(sims, Kind::Lookahead, &model));
    }
    for sims in [100, 300, 1000, 3000] {
        players.push(Player::learned(sims, Kind::Value, &model));
    }
    for sims in [30, 100, 300, 1000, 3000, 10000] {
        players.push(Player::learned(sims, Kind::Mixed, &model));
    }
    println!("| player | against {} | against {} | ms per move |", refs[0].name(), refs[1].name());
    println!("|---|---:|---:|---:|");
    for (i, p) in players.iter().enumerate() {
        let a = play_match(&game, p, &refs[0], pairs, opening, seed * 1000 + i as u64, threads);
        let b = play_match(&game, p, &refs[1], pairs, opening, seed * 2000 + i as u64, threads);
        let ms = 1000.0 * (a.cpu[0] + b.cpu[0]) / (a.moves[0] + b.moves[0]).max(1) as f64;
        println!("| {} | {} | {} | {:.3} |", p.name(), a.show(), b.show(), ms);
    }
    println!();
    println!("| learned | playouts | times the simulations | points of the learned player | learned ms per move | playouts ms per move | times the processor time |");
    println!("|---|---|---:|---:|---:|---:|---:|");
    for (kind, sims) in [(Kind::Lookahead, 100u32), (Kind::Lookahead, 300), (Kind::Lookahead, 1000), (Kind::Mixed, 100), (Kind::Mixed, 300), (Kind::Mixed, 1000)] {
        for times in [1u32, 3, 10, 30] {
            let (a, b) = (Player::learned(sims, kind, &model), Player::rollout(sims * times));
            let s = play_match(&game, &a, &b, pairs, opening, seed * 3000 + (sims * times) as u64, threads);
            println!("| {} | {} | {times} | {} | {:.3} | {:.3} | {:.2} |", a.name(), b.name(), s.show(), s.ms_per_move(0), s.ms_per_move(1), s.ms_per_move(1) / s.ms_per_move(0));
        }
    }
}

/// Remove one discovery at a time, measure, and put it back.
fn ablate(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let sims = arg(args, "sims", 300);
    let top = arg(args, "top", 6);
    let opening = if game == TTT { 2 } else { 4 };
    let model = load(&arg(args, "model", String::new()));
    let data = held_out(&arg(args, "data", String::new()));
    let base = learn::loss(&game, &model, &data, threads);
    println!("held-out positions {}, error of the whole model {base:.5}, {} terms", data.len(), model.terms.len());
    let mut rows: Vec<(f64, usize)> = (0..model.terms.len()).map(|k| {
        let mut m = model.clone();
        m.terms.remove(k);
        (learn::loss(&game, &m, &data, threads) - base, k)
    }).collect();
    rows.sort_by(|a, b| b.0.total_cmp(&a.0));
    let harmful = rows.iter().filter(|r| r.0 < 0.0).count();
    println!("removing one term raises the error for {} terms and lowers it for {harmful}", rows.len() - harmful);
    let whole = Arc::new(model.compile(&game));
    let all = if game == TTT { Some(solve_all(&game)) } else { None };
    if let Some(all) = &all {
        let (no_search, sign, with, _) = against_truth(&game, all, &model, 50, threads);
        println!("whole model against the solution: no search {no_search:.4}, value class {sign:.4}, with 50 simulations {with:.4}");
    }
    println!("| removed | weight | generation | error rises by | points against the whole model, {sims} simulations each | no search, against the solution |");
    println!("|---|---:|---:|---:|---:|---:|");
    let picks: Vec<(f64, usize)> = rows.iter().take(top).chain(rows.iter().rev().take(2)).copied().collect();
    for (delta, k) in picks {
        let mut m = model.clone();
        let term = m.terms.remove(k);
        let cut = Arc::new(m.compile(&game));
        let s = play_match(&game, &Player::learned(sims, Kind::Lookahead, &cut), &Player::learned(sims, Kind::Lookahead, &whole), pairs, opening, 500 + k as u64, threads);
        let truth = all.as_ref().map(|all| format!("{:.4}", against_truth(&game, all, &m, 50, 1).0)).unwrap_or("-".into());
        println!("| `{}` | {:+.4} | {} | {delta:+.5} | {} | {truth} |", term.template.picture(), term.weight, term.born, s.show());
    }
    // Everything that one generation added.
    println!();
    println!("| removed | terms | error rises by | points against the whole model |");
    println!("|---|---:|---:|---:|");
    let mut born: Vec<u32> = model.terms.iter().map(|t| t.born).collect();
    born.sort();
    born.dedup();
    for g in born {
        let mut m = model.clone();
        m.terms.retain(|t| t.born != g);
        let cut = Arc::new(m.compile(&game));
        let s = play_match(&game, &Player::learned(sims, Kind::Lookahead, &cut), &Player::learned(sims, Kind::Lookahead, &whole), pairs, opening, 900 + g as u64, threads);
        println!("| all of generation {g} | {} | {:+.5} | {} |", model.terms.len() - m.terms.len(), learn::loss(&game, &m, &data, threads) - base, s.show());
    }
}

/// Each generation against the first one, frozen, and against playouts.
fn ladder(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let sims = arg(args, "sims", 300);
    let dir: String = arg(args, "dir", String::new());
    let opening = if game == TTT { 2 } else { 4 };
    let frozen = Arc::new(load(&format!("{dir}/gen-1.model")).compile(&game));
    println!("| generation | terms | against generation 1, frozen | against playouts, {sims} simulations each | against playouts with 10 times the simulations |");
    println!("|---:|---:|---:|---:|---:|");
    for g in 1.. {
        let path = format!("{dir}/gen-{g}.model");
        if !std::path::Path::new(&path).exists() {
            break;
        }
        let model = Arc::new(load(&path).compile(&game));
        let me = Player::learned(sims, Kind::Lookahead, &model);
        let a = play_match(&game, &me, &Player::learned(sims, Kind::Lookahead, &frozen), pairs, opening, 40 + g, threads);
        let b = play_match(&game, &me, &Player::rollout(sims), pairs, opening, 60 + g, threads);
        let c = play_match(&game, &me, &Player::rollout(sims * 10), pairs, opening, 80 + g, threads);
        println!("| {g} | {} | {} | {} | {} |", model.terms(), a.show(), b.show(), c.show());
    }
}

/// Late positions solved exactly, and who keeps their value.
fn solved(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let want = arg(args, "positions", 300usize);
    let limit: u64 = arg(args, "limit", 3_000_000);
    let model = Arc::new(load(&arg(args, "model", String::new())).compile(&game));
    // Positions from games of weak searchers that often move at random.
    let seeds: Vec<u64> = (0..want as u64 * 2).collect();
    let found = par::map(&seeds, threads, |_, &i| {
        let mut rng = Rng::of(4242, 9, i);
        let stop = 14 + rng.below(16);
        let mut s = game.start();
        let weak = Player::rollout(100);
        for _ in 0..stop {
            if game.outcome(&s).is_some() {
                return None;
            }
            let mv = if rng.unit() < 0.25 { Player::Random.choose(&game, &s, &mut rng) } else { weak.choose(&game, &s, &mut rng) };
            s = game.play(&s, mv);
        }
        if game.outcome(&s).is_some() {
            return None;
        }
        let mut solver = Solver::new(game, limit);
        let value = solver.solve(&s)?;
        let mut keep = vec![];
        for &m in game.moves(&s).as_slice() {
            keep.push((m, -solver.solve(&game.play(&s, m))? == value));
        }
        Some((s, value, keep))
    });
    let tried = found.len();
    let positions: Vec<_> = found.into_iter().flatten().take(want).collect();
    let n = positions.len() as f64;
    let count = |v: i8| positions.iter().filter(|p| p.1 == v).count();
    println!("{} positions solved of {tried} tried (limit {limit} nodes); for the player to move {} won, {} drawn, {} lost", positions.len(), count(1), count(0), count(-1));
    let agree = positions.iter().filter(|(s, v, _)| {
        let x = model.value(s);
        (if x > 0.33 { 1 } else if x < -0.33 { -1 } else { 0 }) == *v
    }).count() as f64 / n;
    let decided: Vec<_> = positions.iter().filter(|p| p.1 != 0).collect();
    let side = decided.iter().filter(|(s, v, _)| (model.value(s) > 0.0) == (*v > 0)).count() as f64 / decided.len().max(1) as f64;
    println!("learned value: right class (won, drawn, lost) {agree:.4}; right side on the {} decided positions {side:.4}", decided.len());
    let chance = positions.iter().map(|p| p.2.iter().filter(|k| k.1).count() as f64 / p.2.len() as f64).sum::<f64>() / n;
    println!("| player | moves that keep the value |");
    println!("|---|---:|");
    println!("| random | {chance:.4} |");
    let mut players = vec![Player::Greedy(model.clone())];
    for sims in [100, 1000, 10000] {
        players.push(Player::rollout(sims));
    }
    for sims in [30, 100, 300, 1000] {
        players.push(Player::learned(sims, Kind::Lookahead, &model));
    }
    for sims in [30, 100, 300, 1000, 10000] {
        players.push(Player::learned(sims, Kind::Mixed, &model));
    }
    for p in players {
        let kept = par::map(&positions, threads, |i, (s, _, keep)| {
            let mv = p.choose(&game, s, &mut Rng::of(77, 3, i as u64));
            keep.iter().any(|k| k.0 == mv && k.1)
        }).iter().filter(|k| **k).count() as f64 / n;
        println!("| {} | {kept:.4} |", p.name());
    }
}

fn print_of(dump: &knotrail_zero::dump::SearchDump) -> u64 {
    let mut h = Rng(dump.rng ^ dump.sims);
    let mut add = |v: u64| {
        h.0 ^= v;
        h.next();
    };
    for n in &dump.nodes {
        add(n.mine);
        add(n.theirs);
        add(n.path);
        add(n.n as u64);
        for e in &n.edges {
            add(e.mv as u64);
            add(e.n as u64);
            add(e.w.to_bits());
            add(e.q0.to_bits());
            add(e.prior.to_bits());
        }
    }
    h.next()
}

/// A search that is stored in Knotrail, and taken up again by another process.
fn search(args: &[String], mode: &str) {
    use knotrail_zero::knot::{load_search, save_search};
    let game = game_of(args);
    let sims: u32 = arg(args, "sims", 20_000);
    let file: String = arg(args, "file", "work/search.knotrail".to_string());
    let path = std::path::Path::new(&file);
    let model_path: String = arg(args, "model", String::new());
    let model = if model_path.is_empty() { None } else { Some(load(&model_path).compile(&game)) };
    let leaf = match &model {
        Some(m) => Leaf::Lookahead(m),
        None => Leaf::Rollout,
    };
    let cfg = Config::new(sims);
    let start = std::time::Instant::now();
    let mut s = match mode {
        "resume" => {
            let dump = load_search(path, "search").expect("a stored search");
            println!("loaded: {} simulations, {} positions, {:.2} s", dump.sims, dump.nodes.len(), start.elapsed().as_secs_f64());
            Search::restore(game, leaf, cfg, &dump)
        }
        _ => Search::new(game, game.start(), leaf, cfg, Rng::new(arg(args, "seed", 1))),
    };
    let before = s.sims;
    let at = std::time::Instant::now();
    s.run();
    println!("searched: {} more simulations in {:.2} s", s.sims - before, at.elapsed().as_secs_f64());
    let dump = s.dump();
    if mode != "whole" {
        let at = std::time::Instant::now();
        let commit = save_search(path, "search", &dump).expect("saved");
        println!("saved: commit {} in {:.2} s, file {} bytes", &knotrail_zero::knot::hex(&commit)[..12], at.elapsed().as_secs_f64(), std::fs::metadata(path).map(|m| m.len()).unwrap_or(0));
        let back = load_search(path, "search").expect("read back");
        println!("read back equal: {}", back == dump);
    }
    println!("simulations {} positions {} best move {:?} fingerprint {:016x}", dump.sims, dump.nodes.len(), s.best(), print_of(&dump));
}

/// The history of one learner as published revisions of a Knotrail graph.
fn publish(args: &[String]) {
    use knotrail_zero::knot::{hex, Evaluator, Run};
    let game = game_of(args);
    let dir: String = arg(args, "dir", String::new());
    let file: String = arg(args, "file", format!("{dir}/evaluator.knotrail"));
    let path = std::path::Path::new(&file);
    for suffix in ["", "-wal", "-shm"] {
        let _ = std::fs::remove_file(format!("{file}{suffix}"));
    }
    let log = std::fs::read_to_string(format!("{dir}/log.txt")).unwrap_or_default();
    let mut e = Evaluator::create(path, &game).expect("a repository");
    let mut held = Model::default();
    let (mut published, mut private) = (0, 0);
    for g in 1.. {
        let (Ok(kept), Ok(candidate)) = (std::fs::read_to_string(format!("{dir}/gen-{g}.model")), std::fs::read_to_string(format!("{dir}/candidate-{g}.model"))) else { break };
        let (kept, candidate) = (Model::from_text(&kept).unwrap(), Model::from_text(&candidate).unwrap());
        let line = log.lines().find(|l| l.starts_with(&format!("generation {g}:"))).unwrap_or("");
        let gate = line.split("against the holder").nth(1).unwrap_or("").trim();
        if kept != held {
            let at = std::time::Instant::now();
            let pin = e.install(&kept, &format!("generation {g}: {} terms, against the holder {gate}", kept.terms.len())).expect("installed");
            published += 1;
            println!("generation {g}: published {} ({} terms, {:.2} s)", &hex(&pin)[..12], kept.terms.len(), at.elapsed().as_secs_f64());
            held = kept;
        } else {
            let pin = e.trial(&candidate).expect("a trial");
            private += 1;
            // The private candidate runs like any other commit.
            let mut run = Run::new(&e, pin).expect("a session");
            let s = game.start();
            let same = run.raw(&e, &s).expect("a value").to_bits() == candidate.raw(&game, &s).to_bits();
            println!("generation {g}: candidate {} tried in private and not published (runs: {same}); {gate}", &hex(&pin)[..12]);
        }
    }
    let tip = e.tip;
    drop(e);
    let mut e = Evaluator::open(path).expect("opened again");
    let back = e.model(e.tip).expect("a model");
    println!("published {published}, private {private}; after reopening the tip is the same: {}; the model read from the graph equals the learner's: {}", e.tip == tip, back == held);
    let (nodes, uses) = e.counts(e.tip).expect("counts");
    println!("graph at the tip: {nodes} occurrences, {uses} uses; file {} bytes", std::fs::metadata(path).map(|m| m.len()).unwrap_or(0));
    for r in e.history().expect("history") {
        println!("  {} {}", &hex(&r.commit)[..12], r.why);
    }
    // The graph, run by Knotrail, against the compiled evaluator.
    let compiled = back.compile(&game);
    let mut run = Run::new(&e, e.tip).expect("a session");
    let mut rng = Rng::new(31);
    let (mut same, mut positions) = (0u64, 0u64);
    let (mut t_graph, mut t_plain) = (0.0, 0.0);
    for _ in 0..arg(args, "games", 40) {
        let mut s = game.start();
        while game.outcome(&s).is_none() {
            let a = cpu();
            let v = run.raw(&e, &s).expect("a value");
            let b = cpu();
            let p = std::hint::black_box(compiled.raw(std::hint::black_box(&s)));
            let c = cpu();
            t_graph += b - a;
            t_plain += c - b;
            same += (v.to_bits() == p.to_bits()) as u64;
            positions += 1;
            let moves = game.moves(&s);
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    println!("run by Knotrail over {positions} positions of random games: {same} equal the compiled evaluator bit for bit");
    println!("operations per position: examined {:.1}, ran {:.1}, of {nodes} occurrences", run.total.examined as f64 / positions as f64, run.total.ran as f64 / positions as f64);
    println!("time per position: Knotrail session {:.1} us, compiled {:.2} us", 1e6 * t_graph / positions as f64, 1e6 * t_plain / positions as f64);
    // Remove the heaviest discovery, look, and put it back.
    if !back.terms.is_empty() {
        let k = (0..back.terms.len()).max_by(|a, b| back.terms[*a].weight.abs().total_cmp(&back.terms[*b].weight.abs())).unwrap();
        let cut = e.ablate(k).expect("ablated");
        let without = e.model(e.tip).expect("a model");
        println!("removed term {k} ({}): commit {}, {} terms", back.terms[k].template.picture(), &hex(&cut)[..12], without.terms.len());
        let restored = e.revert(cut, "restore the removed term").expect("reverted");
        println!("restored: commit {}, equal to the model before: {}", &hex(&restored)[..12], e.model(e.tip).expect("a model") == back);
    }
}

/// A cheaper graph in place of the learned one: remove the terms that are
/// missed least, fit again, and qualify the result against the whole model by
/// held-out error and by play.
fn compress(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 100);
    let sims = arg(args, "sims", 300);
    let allow: f64 = arg(args, "allow", 0.01);
    let opening = if game == TTT { 2 } else { 4 };
    let whole = load(&arg(args, "model", String::new()));
    let data = held_out(&arg(args, "data", String::new()));
    // One half chooses and fits, the other half judges.
    let a: Vec<(State, f64)> = data.iter().step_by(2).copied().collect();
    let b: Vec<(State, f64)> = data.iter().skip(1).step_by(2).copied().collect();
    let cfg = Cfg { passes: 4, rate: 0.003, ..Cfg::new(threads) };
    let base = learn::loss(&game, &whole, &b, threads);
    println!("whole model: {} terms, {} tests per evaluation, error on the judging half {base:.5}, allowed to rise by {allow}", whole.terms.len(), whole.compile(&game).tests());
    let mut current = whole.clone();
    let mut kept = whole.clone();
    loop {
        if current.terms.len() <= 1 {
            break;
        }
        let here = learn::loss(&game, &current, &a, threads);
        let options: Vec<usize> = (0..current.terms.len()).collect();
        let costs = par::map(&options, threads, |_, &k| {
            let mut m = current.clone();
            let tests = m.terms[k].template.placements(&game).len() as f64;
            m.terms.remove(k);
            // Error added for each placement test saved.
            (learn::loss(&game, &m, &a, 1) - here) / tests
        });
        let k = (0..costs.len()).min_by(|x, y| costs[*x].total_cmp(&costs[*y])).unwrap();
        current.terms.remove(k);
        let seed = current.terms.len() as u64;
        learn::fit(&game, &mut current, &a, &cfg, seed);
        let judged = learn::loss(&game, &current, &b, threads);
        if judged <= base * (1.0 + allow) {
            kept = current.clone();
        }
        if judged > base * (1.0 + 4.0 * allow) {
            break;
        }
    }
    let (full, small) = (Arc::new(whole.compile(&game)), Arc::new(kept.compile(&game)));
    println!("smaller model: {} terms, {} tests per evaluation, error on the judging half {:.5}", kept.terms.len(), small.tests(), learn::loss(&game, &kept, &b, threads));
    let s = play_match(&game, &Player::learned(sims, Kind::Lookahead, &small), &Player::learned(sims, Kind::Lookahead, &full), pairs, opening, 4141, threads);
    println!("smaller against whole, {sims} simulations each: {} | ms per move {:.3} against {:.3}", s.show(), s.ms_per_move(0), s.ms_per_move(1));
    let r = play_match(&game, &Player::learned(sims, Kind::Lookahead, &small), &Player::rollout(sims * 10), pairs, opening, 4142, threads);
    let w = play_match(&game, &Player::learned(sims, Kind::Lookahead, &full), &Player::rollout(sims * 10), pairs, opening, 4142, threads);
    println!("against playouts with {} simulations: smaller {} at {:.3} ms, whole {} at {:.3} ms, playouts {:.3} ms", sims * 10, r.show(), r.ms_per_move(0), w.show(), w.ms_per_move(0), r.ms_per_move(1));
    let out: String = arg(args, "out", String::new());
    if !out.is_empty() {
        std::fs::write(&out, kept.to_text()).unwrap();
    }
}

/// A diagnostic, not part of the loop: give the learner the exact value of
/// every position of a solved game and see how far the form of the model
/// goes. It tells a limit of the form from a limit of self-play.
fn ceiling(args: &[String]) {
    let game = TTT;
    let threads = arg(args, "threads", 8);
    let rounds: u32 = arg(args, "revisions", 16);
    let all = solve_all(&game);
    let mut open: Vec<State> = all.keys().copied().filter(|s| game.outcome(s).is_none()).collect();
    open.sort();
    let mut rng = Rng::new(arg(args, "seed", 1));
    for i in (1..open.len()).rev() {
        open.swap(i, rng.below(i + 1));
    }
    let mut data: Vec<(State, f64)> = open.iter().map(|s| (*s, 0.9 * all[s] as f64)).collect();
    if args.iter().any(|a| a == "--visited") {
        // Exact values, but only for the positions that self-play visits,
        // and as often as it visits them.
        let play = Play { games: 4800, sims: 50, kind: Kind::Rollout, warm: 3, wander: 0.1, threads, prove: false };
        let seen = self_play(&game, None, &play, 4242, 0);
        let distinct: std::collections::HashSet<State> = seen.iter().map(|s| s.s).collect();
        println!("self-play visits {} of the {} positions, {} times in all", distinct.len(), open.len(), seen.len());
        data = seen.iter().map(|s| (s.s, 0.9 * all[&s.s] as f64)).collect();
        for i in (1..data.len()).rev() {
            data.swap(i, rng.below(i + 1));
        }
    }
    let cut = data.len() / 10;
    let (hold, train) = data.split_at(cut);
    let mut cfg = Cfg::new(threads);
    cfg.span = 3;
    cfg.terms = arg(args, "terms", 400);
    cfg.gain = arg(args, "gain", 0.0005);
    cfg.better = 0.0;
    println!("exact values of {} positions to learn from, {} held out", train.len(), hold.len());
    println!("| revision | terms | error on the positions learned from | error on held-out positions | no search, moves that keep the value | value in the right class | with 50 simulations |");
    println!("|---:|---:|---:|---:|---:|---:|---:|");
    let mut model = Model::default();
    for g in 1..=rounds {
        let (next, _) = learn::revise(&game, &model, train, hold, &cfg, g, g as u64);
        model = next;
        let (no_search, class, with, _) = against_truth(&game, &all, &model, 50, threads);
        println!("| {g} | {} | {:.4} | {:.4} | {no_search:.4} | {class:.4} | {with:.4} |", model.terms.len(), learn::loss(&game, &model, train, threads), learn::loss(&game, &model, hold, threads));
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let rest = &args[1.min(args.len())..];
    match args.first().map(|s| s.as_str()) {
        Some("truth") => truth(rest),
        Some("learn") => learn_loop(rest),
        Some("show") => show(rest),
        Some("arena") => arena(rest),
        Some("ablate") => ablate(rest),
        Some("ladder") => ladder(rest),
        Some("solved") => solved(rest),
        Some("publish") => publish(rest),
        Some("compress") => compress(rest),
        Some("ceiling") => ceiling(rest),
        Some("search-whole") => search(rest, "whole"),
        Some("search-save") => search(rest, "save"),
        Some("search-resume") => search(rest, "resume"),
        _ => eprintln!("zero truth | learn --game G --seed N | show FILE"),
    }
    let _ = (C4, None::<Compiled>);
}
