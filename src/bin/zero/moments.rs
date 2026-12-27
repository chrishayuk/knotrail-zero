//! Moments where one learned term decides a game.
use crate::args::*;
use knotrail_zero::arena::{Kind, Player};
use knotrail_zero::game::{Game, State, C4};
use knotrail_zero::model::Compiled;
use knotrail_zero::par;
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::Solver;
use std::sync::Arc;

/// Search budgets at which a moment has to happen as well.
const BUDGETS: [u32; 4] = [100, 200, 500, 1000];
/// Stones from which positions are looked at. The solver cannot do earlier ones.
const FIRST_PLY: usize = 14;
/// Random moves that begin a game, so that games differ.
const RANDOM_PLIES: usize = 5;
/// Plies that a forced loss is looked for.
const FORCED: u32 = 9;
const SOLVER_LIMIT: u64 = 4_000_000;

/// Budgets that agree, plies to the forced loss, term, move with it and
/// without it, the values of both, and the moves so far.
type Found = (usize, Option<u32>, usize, u8, u8, i8, i8, Vec<u8>);
/// A position, the moves so far and the exact value of every move.
type Solved = (State, Vec<u8>, Vec<(u8, i8)>);
/// What one position showed.
struct Row {
    keeps: bool,
    harm: Vec<usize>,
    help: u32,
    firm_help: u32,
    found: Vec<Found>,
}

/// Plies until the player to move wins by force, up to a depth. None if not.
pub fn wins_in(game: &Game, s: &State, depth: u32) -> Option<u32> {
    fn loses(game: &Game, s: &State, depth: u32) -> bool {
        match game.outcome(s) {
            Some(v) => v < 0.0,
            None => {
                depth > 0
                    && game
                        .moves(s)
                        .as_slice()
                        .iter()
                        .all(|&m| wins(game, &game.play(s, m), depth - 1))
            }
        }
    }
    fn wins(game: &Game, s: &State, depth: u32) -> bool {
        game.outcome(s).is_none()
            && depth > 0
            && game
                .moves(s)
                .as_slice()
                .iter()
                .any(|&m| loses(game, &game.play(s, m), depth - 1))
    }
    (1..=depth).step_by(2).find(|&d| wins(game, s, d))
}
/// Moments where one learned term decides: the whole model keeps the value of
/// the position, the model without the term gives it away, by the exact
/// solution. The opposite is counted too, or the count would say nothing.
pub fn moments(args: &[String]) {
    let game = C4;
    let threads = arg(args, "threads", 8);
    let sims: u32 = arg(args, "sims", 300);
    let model = load(&arg(args, "model", String::new()));
    let whole = Arc::new(model.compile(&game));
    let seed: u64 = arg(args, "seed", 1);
    // The name that the Arena gives this training run.
    let model_seed: usize = arg(args, "run", 1);
    let games: Vec<usize> = (0..arg(args, "games", 60)).collect();
    // Positions of games against playouts, the learned player to move.
    let lines = par::map(&games, threads, |i, _| {
        let mut rng = Rng::of(seed, 41, i as u64);
        let players = [
            Player::learned(sims, Kind::Lookahead, &whole),
            Player::rollout(sims),
        ];
        let (mut s, mut line, mut out) = (game.start(), vec![], vec![]);
        while game.outcome(&s).is_none() {
            let moves = game.moves(&s);
            let ply = line.len();
            let mine = (ply + i) % 2 == 0;
            if mine && ply >= FIRST_PLY && moves.n > 1 {
                out.push((s, line.clone()));
            }
            let mv = if ply < RANDOM_PLIES {
                moves.m[rng.below(moves.n as usize)]
            } else {
                players[!mine as usize].choose(&game, &s, &mut rng)
            };
            line.push(mv);
            s = game.play(&s, mv);
        }
        out
    });
    let mut seen = std::collections::HashSet::new();
    let all: Vec<(State, Vec<u8>)> = lines
        .into_iter()
        .flatten()
        .filter(|p| seen.insert(p.0))
        .collect();
    // Exact values of every move, where the solver manages it.
    let solved = par::map(&all, threads, |_, (s, _)| {
        let mut solver = Solver::new(game, SOLVER_LIMIT);
        let values: Option<Vec<(u8, i8)>> = game
            .moves(s)
            .as_slice()
            .iter()
            .map(|&m| solver.solve(&game.play(s, m)).map(|v| (m, -v)))
            .collect();
        values.filter(|v| v.iter().any(|x| x.1 != v[0].1))
    });
    let open: Vec<Solved> = all
        .iter()
        .zip(solved)
        .filter_map(|(p, v)| v.map(|v| (p.0, p.1.clone(), v)))
        .collect();
    let without: Vec<Arc<Compiled>> = (0..model.terms.len())
        .map(|i| {
            let mut m = model.clone();
            m.terms.remove(i);
            Arc::new(m.compile(&game))
        })
        .collect();
    let choose = |m: &Arc<Compiled>, s: &State, n: u32| {
        Player::learned(n, Kind::Lookahead, m).choose(&game, s, &mut Rng::new(1))
    };
    let rows = par::map(&open, threads, |_, (s, line, values)| {
        let value = |mv: u8| values.iter().find(|v| v.0 == mv).unwrap().1;
        let best = values.iter().map(|v| v.1).max().unwrap();
        let good = choose(&whole, s, sims);
        let keeps = value(good) == best;
        let (mut harm, mut help, mut firm_help, mut found) = (vec![], 0u32, 0u32, vec![]);
        for (i, m) in without.iter().enumerate() {
            let bad = choose(m, s, sims);
            match (keeps, value(bad) == best) {
                (true, false) => {
                    harm.push(i);
                    // It must not hang on the number of simulations.
                    let firm = BUDGETS
                        .iter()
                        .filter(|&&n| {
                            value(choose(&whole, s, n)) == best && value(choose(m, s, n)) < best
                        })
                        .count();
                    let quick = wins_in(&game, &game.play(s, bad), FORCED);
                    found.push((firm, quick, i, good, bad, best, value(bad), line.clone()));
                }
                (false, true) => {
                    help += 1;
                    firm_help += BUDGETS.iter().all(|&n| {
                        value(choose(&whole, s, n)) < best && value(choose(m, s, n)) == best
                    }) as u32;
                }
                _ => {}
            }
        }
        Row {
            keeps,
            harm,
            help,
            firm_help,
            found,
        }
    });
    let n = open.len();
    let kept = rows.iter().filter(|r| r.keeps).count();
    let pairs = n * without.len();
    println!("# {} positions with the learned player to move, 14 stones or more; {n} solved where moves differ in value", all.len());
    println!("# the whole model keeps the value in {kept} of {n}");
    println!(
        "# taking out one term, {pairs} pairs: gives the value away in {}, saves it in {}",
        rows.iter().map(|r| r.harm.len()).sum::<usize>(),
        rows.iter().map(|r| r.help as usize).sum::<usize>()
    );
    let mut per = vec![0; without.len()];
    rows.iter().flat_map(|r| &r.harm).for_each(|&i| per[i] += 1);
    let mut order: Vec<usize> = (0..per.len()).collect();
    order.sort_by_key(|&i| std::cmp::Reverse(per[i]));
    for &i in order.iter().take(5) {
        println!(
            "# term {i} `{}` weight {:+.4}: {} mistakes without it",
            model.terms[i].template.show(),
            model.terms[i].weight,
            per[i]
        );
    }
    let firm_help: u32 = rows.iter().map(|r| r.firm_help).sum();
    let mut found: Vec<Found> = rows.into_iter().flat_map(|r| r.found).collect();
    let firm = found.iter().filter(|f| f.0 == BUDGETS.len()).count();
    println!("# the same with every budget of {BUDGETS:?} simulations: gives the value away in {firm}, saves it in {firm_help}");
    found.retain(|f| f.0 == BUDGETS.len());
    found.sort_by_key(|f| (f.1.unwrap_or(99), f.6, f.2));
    println!("# training run, removed term, move with it, move without it, value of each, plies to the forced loss (0: more than 9), moves so far");
    for (_, quick, i, good, bad, v, w, line) in found.iter().take(arg(args, "show", 25)) {
        println!(
            "{model_seed} {i} {good} {bad} {v} {w} {} {}",
            quick.unwrap_or(0),
            line.iter().map(|m| m.to_string()).collect::<String>()
        );
    }
}
