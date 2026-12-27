//! Self-play: the only source of experience.
use crate::arena::Kind;
use crate::game::{Game, State};
use crate::mcts::{Config, Leaf, Search};
use crate::model::Compiled;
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
}

pub fn self_play(game: &Game, model: Option<&Compiled>, play: &Play, seed: u64, first_game: u32) -> Vec<Sample> {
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
                let last = loop {
                    if let Some(v) = game.outcome(&s) {
                        break v;
                    }
                    let leaf = match (play.kind, model) {
                        (Kind::Value, Some(m)) => Leaf::Value(m),
                        (Kind::Lookahead, Some(m)) => Leaf::Lookahead(m),
                        (Kind::Mixed, Some(m)) => Leaf::Mixed(m),
                        _ => Leaf::Rollout,
                    };
                    let mut search = Search::new(*game, s, leaf, Config::new(play.sims), Rng(rng.next()));
                    search.run();
                    let (best, q) = search.best();
                    seen.push(Sample { s, z: 0.0, q, game: first_game + i as u32 });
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
                    sample.z = z;
                    z = -z;
                }
                out.lock().unwrap().extend(seen);
            });
        }
    });
    let mut all = out.into_inner().unwrap();
    all.sort_by_key(|s| (s.game, (s.s.mine | s.s.theirs).count_ones()));
    all
}
