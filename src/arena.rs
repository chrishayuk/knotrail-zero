//! Players and matches between them, with the processor time each one used.
use crate::game::{Game, State};
use crate::mcts::{Config, Leaf, Search};
use crate::model::Compiled;
use crate::rng::Rng;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

/// Processor seconds used by this thread.
pub fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    unsafe { libc::clock_gettime(libc::CLOCK_THREAD_CPUTIME_ID, &mut t) };
    t.tv_sec as f64 + t.tv_nsec as f64 * 1e-9
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Rollout,
    Value,
    Lookahead,
    Mixed,
}

#[derive(Clone)]
pub enum Player {
    Random,
    /// The move with the best learned value after it: no search.
    Greedy(Arc<Compiled>),
    Mcts {
        sims: u32,
        kind: Kind,
        model: Option<Arc<Compiled>>,
    },
}
impl Player {
    pub fn rollout(sims: u32) -> Player {
        Player::Mcts {
            sims,
            kind: Kind::Rollout,
            model: None,
        }
    }
    pub fn learned(sims: u32, kind: Kind, model: &Arc<Compiled>) -> Player {
        Player::Mcts {
            sims,
            kind,
            model: Some(model.clone()),
        }
    }
    pub fn name(&self) -> String {
        match self {
            Player::Random => "random".into(),
            Player::Greedy(_) => "learned, no search".into(),
            Player::Mcts {
                sims,
                kind: Kind::Rollout,
                ..
            } => format!("playouts {sims}"),
            Player::Mcts {
                sims,
                kind: Kind::Value,
                ..
            } => format!("learned leaf {sims}"),
            Player::Mcts {
                sims,
                kind: Kind::Lookahead,
                ..
            } => format!("learned {sims}"),
            Player::Mcts {
                sims,
                kind: Kind::Mixed,
                ..
            } => format!("learned with playouts {sims}"),
        }
    }
    pub fn choose(&self, game: &Game, s: &State, rng: &mut Rng) -> u8 {
        match self {
            Player::Random => {
                let moves = game.moves(s);
                moves.m[rng.below(moves.n as usize)]
            }
            Player::Greedy(model) => greedy(game, model, s).0,
            Player::Mcts { sims, kind, model } => {
                let leaf = match (kind, model) {
                    (Kind::Value, Some(m)) => Leaf::Value(m),
                    (Kind::Lookahead, Some(m)) => Leaf::Lookahead(m),
                    (Kind::Mixed, Some(m)) => Leaf::Mixed(m),
                    _ => Leaf::Rollout,
                };
                let mut search = Search::new(*game, *s, leaf, Config::new(*sims), Rng(rng.draw()));
                search.run();
                search.best().0
            }
        }
    }
}

/// The move after which the learned value is worst for the opponent, and that
/// value for the mover. A move that ends the game counts by its result.
pub fn greedy(game: &Game, model: &Compiled, s: &State) -> (u8, f64) {
    let mut best = (0u8, f64::NEG_INFINITY);
    for &m in game.moves(s).as_slice() {
        let c = game.play(s, m);
        let v = -game.outcome(&c).unwrap_or_else(|| model.value(&c));
        if v > best.1 {
            best = (m, v);
        }
    }
    best
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Score {
    pub wins: u32,
    pub draws: u32,
    pub losses: u32,
    /// Processor seconds and moves of the first player named, then the second.
    pub cpu: [f64; 2],
    pub moves: [u64; 2],
}
impl Score {
    pub fn games(&self) -> u32 {
        self.wins + self.draws + self.losses
    }
    /// Points of the first player: a draw is half.
    pub fn points(&self) -> f64 {
        (self.wins as f64 + 0.5 * self.draws as f64) / self.games().max(1) as f64
    }
    /// Half the width of a 95% interval on the points.
    pub fn margin(&self) -> f64 {
        let n = self.games().max(1) as f64;
        let p = self.points();
        let var = (self.wins as f64 * (1.0 - p).powi(2)
            + self.draws as f64 * (0.5 - p).powi(2)
            + self.losses as f64 * p.powi(2))
            / n;
        1.96 * (var / n).sqrt()
    }
    pub fn ms_per_move(&self, who: usize) -> f64 {
        1000.0 * self.cpu[who] / self.moves[who].max(1) as f64
    }
    pub fn show(&self) -> String {
        format!(
            "{:.3} ±{:.3} (+{} ={} -{})",
            self.points(),
            self.margin(),
            self.wins,
            self.draws,
            self.losses
        )
    }
}

/// Every sequence of so many moves from the start that leaves the game open.
pub fn openings(game: &Game, plies: usize) -> Vec<Vec<u8>> {
    fn go(game: &Game, s: &State, left: usize, line: &mut Vec<u8>, out: &mut Vec<Vec<u8>>) {
        if game.outcome(s).is_some() {
            return;
        }
        if left == 0 {
            out.push(line.clone());
            return;
        }
        for &m in game.moves(s).as_slice() {
            line.push(m);
            go(game, &game.play(s, m), left - 1, line, out);
            line.pop();
        }
    }
    let mut out = vec![];
    go(game, &game.start(), plies, &mut vec![], &mut out);
    out
}

/// Games come in pairs: the same opening, once with each player first. The
/// openings of one match are all different, drawn from every sequence of
/// `opening` moves, so that two players who never draw a random number
/// still play different games. If there are fewer openings than pairs, each
/// is played once.
pub fn play_match(
    game: &Game,
    a: &Player,
    b: &Player,
    pairs: usize,
    opening: usize,
    seed: u64,
    threads: usize,
) -> Score {
    let mut lines = openings(game, opening);
    let mut shuffle = Rng::of(seed, 1, 0);
    for i in (1..lines.len()).rev() {
        lines.swap(i, shuffle.below(i + 1));
    }
    let pairs = pairs.min(lines.len());
    let lines = &lines;
    let next = AtomicUsize::new(0);
    let total = Mutex::new(Score::default());
    std::thread::scope(|scope| {
        for _ in 0..threads.max(1) {
            scope.spawn(|| {
                let mut mine = Score::default();
                loop {
                    let i = next.fetch_add(1, Ordering::Relaxed);
                    if i >= pairs * 2 {
                        break;
                    }
                    let mut rng = Rng::of(seed, 2, i as u64);
                    let a_first = i.is_multiple_of(2);
                    let mut s = game.start();
                    let mut ply = 0;
                    let result = loop {
                        if let Some(v) = game.outcome(&s) {
                            // v is for the player to move at the end.
                            let a_to_move = (ply % 2 == 0) == a_first;
                            break if a_to_move { v } else { -v };
                        }
                        let mv = if ply < opening {
                            lines[i / 2][ply]
                        } else {
                            let who = if (ply % 2 == 0) == a_first { 0 } else { 1 };
                            let start = cpu();
                            let mv = if who == 0 {
                                a.choose(game, &s, &mut rng)
                            } else {
                                b.choose(game, &s, &mut rng)
                            };
                            mine.cpu[who] += cpu() - start;
                            mine.moves[who] += 1;
                            mv
                        };
                        s = game.play(&s, mv);
                        ply += 1;
                    };
                    if result > 0.0 {
                        mine.wins += 1;
                    } else if result < 0.0 {
                        mine.losses += 1;
                    } else {
                        mine.draws += 1;
                    }
                }
                let mut t = total.lock().unwrap();
                t.wins += mine.wins;
                t.draws += mine.draws;
                t.losses += mine.losses;
                for k in 0..2 {
                    t.cpu[k] += mine.cpu[k];
                    t.moves[k] += mine.moves[k];
                }
            });
        }
    });
    total.into_inner().unwrap()
}
