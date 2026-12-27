//! Self-play: the only source of experience.
use crate::arena::Kind;
use crate::game::{Game, Moves, State};
use crate::mcts::{Config, Search};
use crate::model::Compiled;
use crate::policy::CompiledPolicy;
use crate::rng::Rng;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;

/// One position of a game, with what the search thought (q) and how the game
/// ended (z), both for the player to move.
#[derive(Clone, Copy, Debug)]
pub struct Sample {
    pub s: State,
    pub z: f64,
    pub q: f64,
    pub game: u32,
    /// The value was proved by the search, so z and q are both that value.
    pub exact: bool,
    /// Visits of each move, in the order of `Game::moves`. All zero for a
    /// position that was not searched itself.
    pub visits: [u32; Moves::MOST],
}

#[derive(Clone, Copy, Debug)]
pub struct Play {
    pub games: usize,
    pub sims: u32,
    pub kind: Kind,
    /// Plies in which a move is drawn in proportion to its visits.
    pub warm: usize,
    /// Chance of a random move at any ply.
    pub wander: f64,
    pub threads: usize,
    /// Let the search prove values, and learn from every proved position.
    pub prove: bool,
}

pub fn self_play(
    game: &Game,
    model: Option<&Compiled>,
    policy: Option<&CompiledPolicy>,
    play: &Play,
    seed: u64,
    first_game: u32,
) -> Vec<Sample> {
    let next = AtomicUsize::new(0);
    let out = Mutex::new(vec![]);
    std::thread::scope(|scope| {
        for _ in 0..play.threads.max(1) {
            scope.spawn(|| loop {
                let i = next.fetch_add(1, Ordering::Relaxed);
                if i >= play.games {
                    break;
                }
                let mut rng = Rng::of(seed, 3, i as u64);
                let mut s = game.start();
                let mut seen: Vec<Sample> = vec![];
                let mut extra: Vec<Sample> = vec![];
                let mut known = std::collections::HashSet::new();
                let last = loop {
                    if let Some(v) = game.outcome(&s) {
                        break v;
                    }
                    let leaf = play.kind.leaf(model, policy);
                    let mut search = Search::new(
                        *game,
                        s,
                        leaf,
                        Config {
                            prove: play.prove,
                            ..Config::new(play.sims)
                        },
                        Rng(rng.draw()),
                    );
                    search.run();
                    let (best, q) = search.best();
                    let mut visits = [0; Moves::MOST];
                    for (to, m) in visits.iter_mut().zip(search.moves()) {
                        *to = m.1;
                    }
                    let id = first_game + i as u32;
                    match search.root_proved() {
                        Some(v) if play.prove => seen.push(Sample {
                            s,
                            z: v,
                            q: v,
                            game: id,
                            exact: true,
                            visits,
                        }),
                        _ => seen.push(Sample {
                            s,
                            z: 0.0,
                            q,
                            game: id,
                            exact: false,
                            visits,
                        }),
                    }
                    if play.prove {
                        known.insert(s);
                        for (p, v) in search.proved() {
                            if known.insert(p) {
                                extra.push(Sample {
                                    s: p,
                                    z: v,
                                    q: v,
                                    game: id,
                                    exact: true,
                                    visits: [0; Moves::MOST],
                                });
                            }
                        }
                    }
                    let moves = search.moves();
                    let mv = if rng.unit() < play.wander {
                        moves[rng.below(moves.len())].0
                    } else if seen.len() <= play.warm {
                        let total: u32 = moves.iter().map(|m| m.1).sum();
                        let mut k = rng.below(total.max(1) as usize) as u32;
                        let mut pick = best;
                        for (mv, n, _) in &moves {
                            if k < *n {
                                pick = *mv;
                                break;
                            }
                            k -= n;
                        }
                        pick
                    } else {
                        best
                    };
                    s = game.play(&s, mv);
                };
                // `last` is for the player to move at the end, one ply after
                // the last position seen.
                let mut z = -last;
                for sample in seen.iter_mut().rev() {
                    if !sample.exact {
                        sample.z = z;
                    }
                    z = -z;
                }
                seen.extend(extra);
                out.lock().unwrap().extend(seen);
            });
        }
    });
    let mut all = out.into_inner().unwrap();
    all.sort_by_key(|s| (s.game, (s.s.mine | s.s.theirs).count_ones(), s.s));
    all
}
