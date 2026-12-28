//! A ladder of tactics, from the win in one move to the win that has to be
//! forced to the end. It is a measuring instrument: what a level is follows
//! from the rules by looking ahead, no player is told, and the learner never
//! sees a position of it.
use crate::arena::Player;
use crate::exam::weak_position;
use crate::game::{Game, State};
use crate::par;
use crate::rng::Rng;
use crate::solve::Solver;

/// Moves after which the positions are taken.
const FIRST_PLY: usize = 6;
const LAST_PLY: usize = 30;
/// From here on the solver is asked. Earlier it seldom ends within its limit.
const SOLVED_PLY: u32 = 16;
/// The positions of the two sets come from different games.
const OPEN_SEED: u64 = 616_161;
const SEALED_SEED: u64 = 919_191;
/// Games tried for a level before it is left with fewer positions.
const BATCH: u64 = 500;
const BATCHES: u64 = 80;
/// The random numbers of the players, and of the defender where two replies
/// hold out equally long.
const ANSWER_SEED: u64 = 78;
const ANSWER_STREAM: u64 = 5;
/// Plies in which a win counts as: at once, by a double threat, prepared.
const AT_ONCE: u32 = 1;
const BY_THREAT: u32 = 3;
const PREPARED: u32 = 5;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Set {
    /// For experiments: ways of learning are chosen by looking at it.
    Open,
    /// For the claim at the end. Nothing may be chosen by its results, and
    /// every look at it is noted in REPORT.md.
    Sealed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Level {
    /// Win with this move.
    Win,
    /// Stop a win with the next move of the opponent.
    Block,
    /// Make two threats at once, which wins two moves later.
    Double,
    /// Do not let the opponent do that.
    PreventDouble,
    /// Win in five plies, where three are not enough.
    Prepare,
    /// Win against the longest defence, where five plies are not enough. Every
    /// move of the game has to keep the win.
    Force,
}
impl Level {
    pub const ALL: [Level; 6] = [
        Level::Win,
        Level::Block,
        Level::Double,
        Level::PreventDouble,
        Level::Prepare,
        Level::Force,
    ];
    pub fn name(self) -> &'static str {
        match self {
            Level::Win => "win at once",
            Level::Block => "block a threat",
            Level::Double => "make a double threat",
            Level::PreventDouble => "prevent a double threat",
            Level::Prepare => "prepare a win in five plies",
            Level::Force => "force a longer win to the end",
        }
    }
}

/// A position of a level and the moves that master it.
#[derive(Clone, Debug)]
pub struct Task {
    pub level: Level,
    pub s: State,
    pub right: Vec<u8>,
    pub moves: usize,
}

/// Moves that make a line.
fn wins(game: &Game, s: &State) -> Vec<u8> {
    let moves = game.moves(s);
    let all = moves.as_slice().iter().copied();
    all.filter(|&m| game.outcome(&game.play(s, m)) == Some(-1.0))
        .collect()
}
/// Whether this move wins within so many plies, whatever the opponent does.
fn move_wins(game: &Game, s: &State, mv: u8, plies: u32) -> bool {
    let after = game.play(s, mv);
    match game.outcome(&after) {
        Some(v) => v < 0.0,
        None if plies <= AT_ONCE => false,
        None => (game.moves(&after).as_slice().iter()).all(|&reply| {
            let next = game.play(&after, reply);
            game.outcome(&next).is_none() && wins_in(game, &next, plies - 2)
        }),
    }
}
/// Whether the player to move can force a win within so many plies.
pub fn wins_in(game: &Game, s: &State, plies: u32) -> bool {
    if !wins(game, s).is_empty() {
        return true;
    }
    // Without a win at once, a threat of the opponent leaves only the block.
    let threats = wins(game, &s.turned());
    let moves = game.moves(s);
    plies > AT_ONCE
        && (moves.as_slice().iter())
            .filter(|m| threats.is_empty() || threats.contains(m))
            .any(|&m| move_wins(game, s, m, plies))
}
/// Whether this move makes two threats that cannot both be stopped.
fn makes_double(game: &Game, s: &State, mv: u8) -> bool {
    let after = game.play(s, mv);
    game.outcome(&after).is_none()
        && wins(game, &after).is_empty()
        && wins(game, &after.turned()).len() > 1
}

/// The level of a position and the moves that master it, without the last
/// level, for which the solver is needed.
fn classify(game: &Game, s: &State) -> Option<(Level, Vec<u8>)> {
    let moves = game.moves(s);
    let those = |right: &dyn Fn(u8) -> bool| -> Vec<u8> {
        let all = moves.as_slice().iter().copied();
        all.filter(|m| right(*m)).collect()
    };
    let now = wins(game, s);
    if !now.is_empty() {
        return Some((Level::Win, now));
    }
    if !wins(game, &s.turned()).is_empty() {
        let safe = those(&|m| wins(game, &game.play(s, m)).is_empty());
        return Some((Level::Block, safe));
    }
    let short = those(&|m| move_wins(game, s, m, BY_THREAT));
    if !short.is_empty() {
        let is_double = short.iter().any(|&m| makes_double(game, s, m));
        return is_double.then_some((Level::Double, short));
    }
    let long = those(&|m| move_wins(game, s, m, PREPARED));
    if !long.is_empty() {
        return Some((Level::Prepare, long));
    }
    let falls = |m: u8| {
        let after = game.play(s, m);
        let replies = game.moves(&after);
        wins(game, &after).is_empty()
            && (replies.as_slice().iter()).any(|&r| makes_double(game, &after, r))
    };
    if moves.as_slice().iter().any(|&m| falls(m)) {
        let safe = those(&|m| {
            let after = game.play(s, m);
            game.outcome(&after).is_some() || !wins_in(game, &after, BY_THREAT)
        });
        return Some((Level::PreventDouble, safe));
    }
    None
}
fn task(game: &Game, seed: u64, i: u64, limit: u64, is_wanted: &[bool]) -> Option<Task> {
    let (_, s) = weak_position(game, FIRST_PLY..LAST_PLY, seed, i)?;
    let moves = game.moves(&s).n as usize;
    let (level, right) = match classify(game, &s) {
        Some(found) => found,
        None if !is_wanted[Level::Force as usize] || game.ply(&s) < SOLVED_PLY => return None,
        None => {
            let mut solver = Solver::new(*game, limit);
            if solver.solve(&s)? != 1 {
                return None;
            }
            let mut right = vec![];
            for &m in game.moves(&s).as_slice() {
                if solver.solve(&game.play(&s, m))? == -1 {
                    right.push(m);
                }
            }
            (Level::Force, right)
        }
    };
    // A task that no move masters, or every move, tells nothing.
    (!right.is_empty() && right.len() < moves).then_some(Task {
        level,
        s,
        right,
        moves,
    })
}

/// So many different positions of each level, or as many as were found.
/// `limit` bounds the solver, in nodes for a position.
pub fn tasks(game: &Game, set: Set, each: usize, limit: u64, threads: usize) -> Vec<Task> {
    let seed = match set {
        Set::Open => OPEN_SEED,
        Set::Sealed => SEALED_SEED,
    };
    tasks_from(game, seed, each, limit, threads)
}
/// Additional populations are for replication, separate from the sealed set.
pub fn tasks_from(game: &Game, seed: u64, each: usize, limit: u64, threads: usize) -> Vec<Task> {
    let mut out: Vec<Task> = vec![];
    let mut seen = std::collections::HashSet::new();
    let mut count = [0; Level::ALL.len()];
    for batch in 0..BATCHES {
        let tries: Vec<u64> = (batch * BATCH..(batch + 1) * BATCH).collect();
        let is_wanted = count.map(|n| n < each);
        for t in par::map(&tries, threads, |_, &i| {
            task(game, seed, i, limit, &is_wanted)
        }) {
            let Some(t) = t else { continue };
            let n = &mut count[t.level as usize];
            if *n < each && seen.insert(t.s) {
                *n += 1;
                out.push(t);
            }
        }
        if count.iter().all(|n| *n == each) {
            break;
        }
    }
    out
}

/// The reply after which the win takes longest.
fn longest(game: &Game, s: &State, rng: &mut Rng) -> u8 {
    let moves = game.moves(s);
    let far = |&m: &u8| {
        let next = game.play(s, m);
        // A reply that ends the game in a win or a draw is the best there is.
        if game.outcome(&next).is_some() {
            return PREPARED + 2;
        }
        let known = [AT_ONCE, BY_THREAT, PREPARED];
        (known.into_iter())
            .find(|&n| wins_in(game, &next, n))
            .unwrap_or(PREPARED + 1)
    };
    let best = moves.as_slice().iter().map(far).max().unwrap_or(0);
    let equal: Vec<u8> = (moves.as_slice().iter().copied())
        .filter(|m| far(m) == best)
        .collect();
    equal[rng.below(equal.len())]
}
/// Play a won position to the end. None if the solver gave up.
fn forces(game: &Game, player: &Player, s: &State, limit: u64, rng: &mut Rng) -> Option<bool> {
    force_line(game, s, limit, rng, |s, rng| player.choose(game, s, rng))
}

/// Replay an open task with the same defender stream as right_moves. The
/// callback records every decision, including ones after the first move.
pub fn trace_force(
    game: &Game,
    s: &State,
    limit: u64,
    index: usize,
    mut choose: impl FnMut(&State) -> u8,
) -> Option<bool> {
    force_line(
        game,
        s,
        limit,
        &mut Rng::of(ANSWER_SEED, ANSWER_STREAM, index as u64),
        |s, _| choose(s),
    )
}
fn force_line(
    game: &Game,
    s: &State,
    limit: u64,
    rng: &mut Rng,
    mut choose: impl FnMut(&State, &mut Rng) -> u8,
) -> Option<bool> {
    let mut solver = Solver::new(*game, limit);
    let mut s = *s;
    loop {
        s = game.play(&s, choose(&s, rng));
        if let Some(v) = game.outcome(&s) {
            return Some(v < 0.0);
        }
        if solver.solve(&s)? != -1 {
            return Some(false);
        }
        s = game.play(&s, longest(game, &s, rng));
        if game.outcome(&s).is_some() {
            return Some(false);
        }
    }
}
/// What a player made of a task.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Answer {
    Right,
    /// Not the move of this level, but the win is still there: only slower.
    Slower,
    Wrong,
    /// The solver could not say.
    Unknown,
}
impl Answer {
    fn of(right: Option<bool>, otherwise: Answer) -> Answer {
        match right {
            Some(true) => Answer::Right,
            Some(false) => otherwise,
            None => Answer::Unknown,
        }
    }
}
/// Whether the task is mastered. For a miss at a specified depth we do
/// not need to solve the rest of the game to distinguish a slower win.
pub fn right_moves(
    game: &Game,
    player: &Player,
    tasks: &[Task],
    limit: u64,
    threads: usize,
) -> Vec<bool> {
    par::map(tasks, threads, |i, t| {
        let mut rng = Rng::of(ANSWER_SEED, ANSWER_STREAM, i as u64);
        match t.level {
            Level::Force => forces(game, player, &t.s, limit, &mut rng) == Some(true),
            _ => t.right.contains(&player.choose(game, &t.s, &mut rng)),
        }
    })
}

/// How a player does on each task.
pub fn masters(
    game: &Game,
    player: &Player,
    tasks: &[Task],
    limit: u64,
    threads: usize,
) -> Vec<Answer> {
    par::map(tasks, threads, |i, t| {
        let mut rng = Rng::of(ANSWER_SEED, ANSWER_STREAM, i as u64);
        match t.level {
            Level::Force => Answer::of(forces(game, player, &t.s, limit, &mut rng), Answer::Wrong),
            _ => {
                let mv = player.choose(game, &t.s, &mut rng);
                if t.right.contains(&mv) {
                    return Answer::Right;
                }
                if matches!(t.level, Level::Block | Level::PreventDouble) {
                    return Answer::Wrong;
                }
                // The position is won. Does it stay so?
                let after = game.play(&t.s, mv);
                match game.outcome(&after) {
                    Some(_) => Answer::Wrong,
                    None => match Solver::new(*game, limit).solve(&after) {
                        Some(-1) => Answer::Slower,
                        Some(_) => Answer::Wrong,
                        None => Answer::Unknown,
                    },
                }
            }
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;

    const LIMIT: u64 = 300_000;

    fn after(moves: &[u8]) -> State {
        moves.iter().fold(C4.start(), |s, &m| C4.play(&s, m))
    }
    #[test]
    fn known_positions_have_their_level() {
        // Three in the bottom row, open on one side only.
        let three = after(&[0, 0, 1, 1, 2, 2]);
        assert_eq!(classify(&C4, &three), Some((Level::Win, vec![3])));
        let theirs = after(&[0, 6, 1, 6, 2]);
        assert_eq!(classify(&C4, &theirs), Some((Level::Block, vec![3])));
        // Two in the middle of an empty bottom row: a third one is open on
        // both sides.
        let two = after(&[2, 2, 3, 3]);
        let (level, right) = classify(&C4, &two).unwrap();
        assert_eq!(level, Level::Double);
        assert!(right.contains(&4) && !right.contains(&0), "{right:?}");
        let (level, right) = classify(&C4, &after(&[2, 2, 3])).unwrap();
        assert_eq!(level, Level::PreventDouble);
        assert!(right.contains(&4) && !right.contains(&6), "{right:?}");
    }
    /// The solver, which knows nothing of levels, agrees with every one.
    #[test]
    fn the_solver_agrees_with_the_levels() {
        let all = tasks(&C4, Set::Open, 12, LIMIT, 4);
        for level in Level::ALL {
            assert!(all.iter().any(|t| t.level == level), "{level:?}");
        }
        let mut checked = 0;
        for t in &all {
            let mut solver = Solver::new(C4, LIMIT);
            let is_win = |s: &State, solver: &mut Solver| solver.solve(s).map(|v| v == 1);
            match t.level {
                Level::Block | Level::PreventDouble => {
                    // What is not right loses.
                    for &m in C4.moves(&t.s).as_slice() {
                        if !t.right.contains(&m) {
                            if let Some(lost) = is_win(&C4.play(&t.s, m), &mut solver) {
                                assert!(lost, "{t:?} {m}");
                                checked += 1;
                            }
                        }
                    }
                }
                _ => {
                    if let Some(won) = is_win(&t.s, &mut solver) {
                        assert!(won, "{t:?}");
                        checked += 1;
                    }
                }
            }
        }
        assert!(checked > all.len() / 2);
        // The same tasks and answers on any number of threads.
        let again = tasks(&C4, Set::Open, 12, LIMIT, 1);
        let states = |x: &[Task]| x.iter().map(|t| (t.s, t.right.clone())).collect::<Vec<_>>();
        assert_eq!(states(&all), states(&again));
        // The sealed set shares no game with the open one.
        assert_ne!(states(&all), states(&tasks(&C4, Set::Sealed, 12, LIMIT, 4)));
        let weak = Player::rollout(30);
        assert_eq!(
            masters(&C4, &weak, &all, LIMIT, 4),
            masters(&C4, &weak, &all, LIMIT, 1)
        );
        let full = masters(&C4, &weak, &all, LIMIT, 2);
        assert_eq!(
            right_moves(&C4, &weak, &all, LIMIT, 3),
            full.iter().map(|a| *a == Answer::Right).collect::<Vec<_>>()
        );
        // A searcher with a large budget wins at once wherever it can.
        let strong = Player::rollout(3000);
        let easy: Vec<Task> = (all.into_iter())
            .filter(|t| t.level == Level::Win)
            .collect();
        assert!(masters(&C4, &strong, &easy, LIMIT, 4)
            .iter()
            .all(|a| *a == Answer::Right));
    }
}
