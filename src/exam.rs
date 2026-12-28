//! Late positions with their exact value, as a test that hangs on no opponent.
//! It is a measuring instrument: nothing in the learning loop sees it.
use crate::arena::Player;
use crate::game::{Game, State};
use crate::par;
use crate::rng::Rng;
use crate::solve::Solver;
use std::ops::Range;

/// How the positions come about: games of a weak searcher that often moves at
/// random, stopped after a random number of moves.
const FIRST_PLY: usize = 14;
const PLIES: usize = 16;
const WEAK_SIMS: u32 = 100;
const RANDOM_MOVE: f64 = 0.25;
const GAME_SEED: u64 = 4242;
const GAME_STREAM: u64 = 9;
/// Games tried for each position wanted: some end early or are not solved.
const TRIES: u64 = 2;
/// Nodes that the solver usually gets for a position.
pub const SOLVER_NODES: u64 = 3_000_000;
/// The random numbers of the players who sit the exam.
const ANSWER_SEED: u64 = 77;
const ANSWER_STREAM: u64 = 3;

/// A position, its value for the player to move, and which moves keep it.
#[derive(Clone, Debug)]
pub struct Question {
    /// How the position came about.
    pub moves: Vec<u8>,
    pub s: State,
    pub value: i8,
    pub keeps: Vec<(u8, bool)>,
}
impl Question {
    /// Some move gives value away, so that a player can fail.
    pub fn is_open(&self) -> bool {
        self.keeps.iter().any(|k| !k.1)
    }
    pub fn is_kept_by(&self, mv: u8) -> bool {
        self.keeps.contains(&(mv, true))
    }
    /// What a random move scores.
    pub fn chance(&self) -> f64 {
        self.keeps.iter().filter(|k| k.1).count() as f64 / self.keeps.len() as f64
    }
}

/// The moves of game `i` of a weak searcher, stopped after some number of them
/// in `plies`, and the position they lead to. None if the game was over by then.
pub fn weak_position(
    game: &Game,
    plies: Range<usize>,
    seed: u64,
    i: u64,
) -> Option<(Vec<u8>, State)> {
    let mut rng = Rng::of(seed, GAME_STREAM, i);
    let stop = plies.start + rng.below(plies.len());
    let mut s = game.start();
    let mut moves = vec![];
    let weak = Player::rollout(WEAK_SIMS);
    for _ in 0..stop {
        if game.outcome(&s).is_some() {
            return None;
        }
        let who = if rng.unit() < RANDOM_MOVE {
            &Player::Random
        } else {
            &weak
        };
        let mv = who.choose(game, &s, &mut rng);
        s = game.play(&s, mv);
        moves.push(mv);
    }
    game.outcome(&s).is_none().then_some((moves, s))
}

fn question(game: &Game, limit: u64, i: u64, seed: u64) -> Option<Question> {
    let (moves, s) = weak_position(game, FIRST_PLY..FIRST_PLY + PLIES, seed, i)?;
    let mut solver = Solver::new(*game, limit);
    let value = solver.solve(&s)?;
    let mut keeps = vec![];
    for &m in game.moves(&s).as_slice() {
        keeps.push((m, -solver.solve(&game.play(&s, m))? == value));
    }
    Some(Question {
        moves,
        s,
        value,
        keeps,
    })
}

/// Up to `want` solved positions, and how many were tried. `limit` bounds the
/// solver, in nodes for a position. The same for every number of threads.
pub fn questions(game: &Game, want: usize, limit: u64, threads: usize) -> (Vec<Question>, usize) {
    questions_from(game, want, limit, threads, GAME_SEED)
}
/// A separate population for verification after training.
pub fn questions_from(
    game: &Game,
    want: usize,
    limit: u64,
    threads: usize,
    seed: u64,
) -> (Vec<Question>, usize) {
    let tries: Vec<u64> = (0..want as u64 * TRIES).collect();
    let found = par::map(&tries, threads, |_, &i| question(game, limit, i, seed));
    let tried = found.len();
    (found.into_iter().flatten().take(want).collect(), tried)
}

/// The move that a player chooses in every position.
pub fn choices(game: &Game, player: &Player, all: &[Question], threads: usize) -> Vec<u8> {
    par::map(all, threads, |i, q| {
        let mut rng = Rng::of(ANSWER_SEED, ANSWER_STREAM, i as u64);
        player.choose(game, &q.s, &mut rng)
    })
}
/// Which of the chosen moves keep the value of their position.
pub fn kept(all: &[Question], chosen: &[u8]) -> Vec<bool> {
    let pairs = all.iter().zip(chosen);
    pairs.map(|(q, &mv)| q.is_kept_by(mv)).collect()
}
/// Which questions a player answers with a move that keeps the value.
pub fn answers(game: &Game, player: &Player, all: &[Question], threads: usize) -> Vec<bool> {
    kept(all, &choices(game, player, all, threads))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;

    #[test]
    fn a_perfect_answer_keeps_the_value_and_threads_change_nothing() {
        const LIMIT: u64 = 200_000;
        let (all, tried) = questions(&C4, 20, LIMIT, 4);
        let (again, _) = questions(&C4, 20, LIMIT, 1);
        assert!(all.len() > 5 && tried == 40);
        for (a, b) in all.iter().zip(&again) {
            assert_eq!((a.s, a.value, &a.keeps), (b.s, b.value, &b.keeps));
            let reached = a.moves.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
            assert_eq!(reached, a.s);
            // Some move keeps what the position is worth.
            assert!(a.chance() > 0.0);
            let best = a.keeps.iter().find(|k| k.1).unwrap().0;
            assert!(a.is_kept_by(best));
            assert_eq!(a.is_open(), a.chance() < 1.0);
        }
        let random = answers(&C4, &Player::Random, &all, 3);
        assert_eq!(random, answers(&C4, &Player::Random, &all, 1));
    }
}
