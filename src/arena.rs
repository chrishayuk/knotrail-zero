//! Players and matches between them, with the processor time each one used.
use crate::game::{Game, State};
use crate::mcts::{Config, Leaf, Search};
use crate::model::Compiled;
use crate::policy::CompiledPolicy;
use crate::rng::Rng;
use std::ops::Range;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

/// Processor seconds used by this thread.
pub fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    // WASI has no processor clock. In a browser this is the time on the wall.
    #[cfg(target_os = "wasi")]
    let clock = libc::CLOCK_MONOTONIC;
    #[cfg(not(target_os = "wasi"))]
    let clock = libc::CLOCK_THREAD_CPUTIME_ID;
    unsafe { libc::clock_gettime(clock, &mut t) };
    t.tv_sec as f64 + t.tv_nsec as f64 * 1e-9
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Rollout,
    Prior,
    Value,
    Lookahead,
    Mixed,
    /// The learned value and the learned policy, nothing played ahead.
    Policy,
    /// Looking ahead, with the learned policy to order the moves.
    Ordered,
}
impl Kind {
    /// The leaf of a search of this kind. What is not known yet is replaced
    /// by playouts, or by the kind that does without it.
    pub fn leaf<'a>(
        self,
        model: Option<&'a Compiled>,
        policy: Option<&'a CompiledPolicy>,
    ) -> Leaf<'a> {
        match (self, model, policy) {
            (Kind::Prior, _, Some(p)) => Leaf::Prior(p),
            (Kind::Prior | Kind::Rollout, _, _) | (_, None, _) => Leaf::Rollout,
            (Kind::Value, Some(m), _) => Leaf::Value(m),
            (Kind::Mixed, Some(m), _) => Leaf::Mixed(m),
            (Kind::Policy, Some(m), Some(p)) => Leaf::Policy(m, p),
            (Kind::Ordered, Some(m), Some(p)) => Leaf::Ordered(m, p),
            (Kind::Lookahead | Kind::Policy | Kind::Ordered, Some(m), _) => Leaf::Lookahead(m),
        }
    }
}

#[derive(Clone)]
pub enum Player {
    Random,
    /// Highest learned move score on the current board. No successor or terminal test.
    Direct(Arc<CompiledPolicy>),
    Regions(Arc<crate::policy::regions::Regions>),
    Specialists(
        Arc<crate::policy::specialists::Dictionary>,
        crate::policy::specialists::Selector,
    ),
    /// A policy that also relates the patterns at different legal moves.
    Composed(Arc<crate::teach::compose::Composition>),
    Graph(Arc<crate::teach::compose::recursive::Graph>),
    /// A decision tree over learned templates. Select one child on the
    /// current board, before spending any work on its policy.
    Conditional {
        test: Arc<CompiledPolicy>,
        yes: Arc<Player>,
        no: Arc<Player>,
    },
    /// A fitted split on the number of moves already played. Both
    /// policies are evaluated directly, and only one runs per decision.
    Phase {
        switch: u32,
        early: Arc<CompiledPolicy>,
        late: Arc<CompiledPolicy>,
    },
    /// The move with the best learned value after it: no search.
    Greedy(Arc<Compiled>),
    Mcts {
        sims: u32,
        kind: Kind,
        model: Option<Arc<Compiled>>,
        policy: Option<Arc<CompiledPolicy>>,
        /// Exploration, where it is not the usual.
        c: Option<f64>,
    },
}
impl Player {
    pub fn rollout(sims: u32) -> Player {
        Player::Mcts {
            sims,
            kind: Kind::Rollout,
            model: None,
            policy: None,
            c: None,
        }
    }
    /// With no search left, the policy alone must choose the move.
    pub fn student(sims: u32, policy: &Arc<CompiledPolicy>) -> Player {
        if sims == 0 {
            return Player::Direct(policy.clone());
        }
        Player::Mcts {
            sims,
            kind: Kind::Prior,
            model: None,
            policy: Some(policy.clone()),
            c: None,
        }
    }
    pub fn learned(sims: u32, kind: Kind, model: &Arc<Compiled>) -> Player {
        Player::Mcts {
            sims,
            kind,
            model: Some(model.clone()),
            policy: None,
            c: None,
        }
    }
    pub fn guided(
        sims: u32,
        kind: Kind,
        model: &Arc<Compiled>,
        policy: &Arc<CompiledPolicy>,
    ) -> Player {
        Player::Mcts {
            sims,
            kind,
            model: Some(model.clone()),
            policy: Some(policy.clone()),
            c: None,
        }
    }
    /// The same player with another exploration constant or budget.
    pub fn with(mut self, exploration: f64, budget: u32) -> Player {
        if let Player::Mcts { c, sims, .. } = &mut self {
            *c = Some(exploration);
            *sims = budget;
        }
        self
    }
    pub fn name(&self) -> String {
        match self {
            Player::Random => "random".into(),
            Player::Graph(_) | Player::Composed(_) => "composed policy, no search".into(),
            Player::Conditional { .. } => "conditional policy, no search".into(),
            Player::Specialists(_, _)
            | Player::Regions(_)
            | Player::Phase { .. }
            | Player::Direct(_) => "policy, no search".into(),
            Player::Greedy(_) => "learned, no search".into(),
            Player::Mcts {
                sims,
                kind: Kind::Prior,
                ..
            } => format!("move prior and playouts {sims}"),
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
            Player::Mcts {
                sims,
                kind: Kind::Policy,
                ..
            } => format!("learned value and policy {sims}"),
            Player::Mcts {
                sims,
                kind: Kind::Ordered,
                ..
            } => format!("learned, ordered by the policy {sims}"),
        }
    }
    pub fn choose(&self, game: &Game, s: &State, rng: &mut Rng) -> u8 {
        match self {
            Player::Random => {
                let moves = game.moves(s);
                moves.m[rng.below(moves.n as usize)]
            }
            Player::Conditional { test, yes, no } => {
                let active = game
                    .moves(s)
                    .as_slice()
                    .iter()
                    .any(|&m| test.raw(s, game.landing(s, m)) != 0.);
                (if active { yes } else { no }).choose(game, s, rng)
            }
            Player::Specialists(d, r) => d.choose(game, s, r.select(d, game, s)),
            Player::Regions(p) => p.choose(game, s),
            Player::Graph(graph) => graph.choose(game, s),
            Player::Composed(policy) => policy.choose(game, s),
            Player::Phase {
                switch,
                early,
                late,
            } => {
                let selected = if game.ply(s) < *switch { early } else { late };
                Player::Direct(selected.clone()).choose(game, s, rng)
            }
            Player::Direct(policy) => {
                let moves = game.moves(s);
                let mut best = (moves.m[0], f64::NEG_INFINITY);
                for &mv in moves.as_slice() {
                    let score = policy.raw(s, game.landing(s, mv));
                    if score > best.1 {
                        best = (mv, score);
                    }
                }
                best.0
            }
            Player::Greedy(model) => greedy(game, model, s).0,
            Player::Mcts {
                sims,
                kind,
                model,
                policy,
                c,
            } => {
                let leaf = kind.leaf(model.as_deref(), policy.as_deref());
                let mut cfg = Config::new(*sims);
                cfg.c = c.unwrap_or(cfg.c);
                let mut search = Search::new(*game, *s, leaf, cfg, Rng(rng.draw()));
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
    /// Standard error of the points, with every game counted as independent.
    pub fn error(&self) -> f64 {
        let n = self.games().max(1) as f64;
        let p = self.points();
        let var = (self.wins as f64 * (1.0 - p).powi(2)
            + self.draws as f64 * (0.5 - p).powi(2)
            + self.losses as f64 * p.powi(2))
            / n;
        (var / n).sqrt()
    }
    /// Half the width of a 95% interval on the points.
    pub fn margin(&self) -> f64 {
        1.96 * self.error()
    }
    pub fn add(&mut self, other: &Score) {
        self.wins += other.wins;
        self.draws += other.draws;
        self.losses += other.losses;
        for k in 0..2 {
            self.cpu[k] += other.cpu[k];
            self.moves[k] += other.moves[k];
        }
    }
    pub fn ms_per_move(&self, who: usize) -> f64 {
        1000.0 * self.cpu[who] / self.moves[who].max(1) as f64
    }
    pub fn show(&self) -> String {
        if self.games() == 0 {
            return "no games".into();
        }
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

/// Opening order for the fixture and for replay of individual games.
pub fn shuffled_openings(game: &Game, opening: usize, seed: u64) -> Vec<Vec<u8>> {
    let mut lines = openings(game, opening);
    let mut shuffle = Rng::of(seed, 1, 0);
    for i in (1..lines.len()).rev() {
        lines.swap(i, shuffle.below(i + 1));
    }
    lines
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
    let fixture = Fixture {
        game: *game,
        opening,
        seed,
        threads,
    };
    fixture.play(a, b, 0..pairs)
}

/// How the games of a match come about. The same seed gives the same
/// openings, so a match can be played in parts.
#[derive(Clone, Copy, Debug)]
pub struct Fixture {
    pub game: Game,
    /// Random moves at the start of a game.
    pub opening: usize,
    pub seed: u64,
    pub threads: usize,
}
impl Fixture {
    /// These pairs of the match.
    pub fn play(&self, a: &Player, b: &Player, pairs: Range<usize>) -> Score {
        let Fixture {
            game,
            opening,
            seed,
            threads,
        } = *self;
        let game = &game;
        let lines = shuffled_openings(game, opening, seed);
        let end = pairs.end.min(lines.len());
        let lines = &lines;
        let next = AtomicUsize::new(pairs.start * 2);
        let total = Mutex::new(Score::default());
        std::thread::scope(|scope| {
            for _ in 0..threads.max(1) {
                scope.spawn(|| {
                    let mut mine = Score::default();
                    loop {
                        let i = next.fetch_add(1, Ordering::Relaxed);
                        if i >= end * 2 {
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
                    total.lock().unwrap().add(&mine);
                });
            }
        });
        total.into_inner().unwrap()
    }
}
