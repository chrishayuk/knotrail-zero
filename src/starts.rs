//! Where games of self-play begin, other than at the empty board. A player that
//! has learned to avoid a kind of position no longer meets it, and forgets
//! what to do there. No start comes with an answer: the games say how it goes.
//!
//! Every start follows from the earlier players and the seed, so that a loop
//! that is opened again finds the same ones.
use crate::arena::greedy;
use crate::game::{Game, State};
use crate::model::Compiled;
use crate::rng::Rng;

/// Moves before a start.
const LEAST: usize = 2;
const MOST: usize = 26;
/// Chance of a random move on the way, where earlier players lead.
const RANDOM_MOVE: f64 = 0.25;
/// Positions among which the one with the largest disagreement is taken.
const CHOICE: usize = 8;
const STREAM: u64 = 6;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// After random legal moves.
    Random,
    /// After moves that an earlier player likes, and some random ones.
    Past,
    /// Of several of those, the one that two earlier players value most
    /// differently.
    Disputed,
    /// A third of each.
    Mixed,
}
impl Kind {
    pub fn by_name(name: &str) -> Option<Kind> {
        let all = [
            ("random", Kind::Random),
            ("past", Kind::Past),
            ("disputed", Kind::Disputed),
            ("mixed", Kind::Mixed),
        ];
        all.into_iter().find(|k| k.0 == name).map(|k| k.1)
    }
}

/// One open position. `leader` chooses the moves that are not random.
fn walk(game: &Game, leader: Option<&Compiled>, rng: &mut Rng) -> State {
    loop {
        let mut s = game.start();
        let plies = LEAST + rng.below(MOST - LEAST);
        for _ in 0..plies {
            let mv = match leader {
                Some(model) if rng.unit() >= RANDOM_MOVE => greedy(game, model, &s).0,
                _ => {
                    let moves = game.moves(&s);
                    moves.m[rng.below(moves.n as usize)]
                }
            };
            s = game.play(&s, mv);
            if game.outcome(&s).is_some() {
                break;
            }
        }
        if game.outcome(&s).is_none() {
            return s;
        }
    }
}

/// So many starts. While there are no earlier players all are random.
pub fn starts(game: &Game, kind: Kind, past: &[&Compiled], count: usize, seed: u64) -> Vec<State> {
    (0..count)
        .map(|i| {
            let mut rng = Rng::of(seed, STREAM, i as u64);
            let kind = match kind {
                Kind::Mixed => [Kind::Random, Kind::Past, Kind::Disputed][i % 3],
                kind => kind,
            };
            if past.is_empty() || kind == Kind::Random {
                return walk(game, None, &mut rng);
            }
            let one = |rng: &mut Rng| past[rng.below(past.len())];
            if kind == Kind::Past {
                let leader = one(&mut rng);
                return walk(game, Some(leader), &mut rng);
            }
            let (a, b) = (one(&mut rng), one(&mut rng));
            let mut best = (f64::NEG_INFINITY, game.start());
            for _ in 0..CHOICE {
                let leader = one(&mut rng);
                let s = walk(game, Some(leader), &mut rng);
                let dispute = (a.value(&s) - b.value(&s)).abs();
                if dispute > best.0 {
                    best = (dispute, s);
                }
            }
            best.1
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, TTT};
    use crate::mind::Mind;

    #[test]
    fn starts_are_open_varied_and_the_same_for_a_seed() {
        let texts = [
            include_str!("../bench/c4-seed-1.model"),
            include_str!("../bench/c4-seed-2.model"),
        ];
        let models = texts.map(|t| Mind::from_text(t).unwrap().model.compile(&C4));
        let past: Vec<&Compiled> = models.iter().collect();
        for kind in [Kind::Random, Kind::Past, Kind::Disputed, Kind::Mixed] {
            let all = starts(&C4, kind, &past, 60, 3);
            assert_eq!(all, starts(&C4, kind, &past, 60, 3));
            assert_ne!(all, starts(&C4, kind, &past, 60, 4));
            assert!(all.iter().all(|s| C4.outcome(s).is_none()));
            let distinct: std::collections::HashSet<_> = all.iter().collect();
            assert!(distinct.len() > 50, "{kind:?} {}", distinct.len());
        }
        let dispute = |kind| -> f64 {
            let all = starts(&C4, kind, &past, 60, 3);
            all.iter()
                .map(|s| (past[0].value(s) - past[1].value(s)).abs())
                .sum()
        };
        assert!(dispute(Kind::Disputed) > dispute(Kind::Past));
        // A small board and no earlier players.
        assert_eq!(starts(&TTT, Kind::Mixed, &[], 20, 1).len(), 20);
    }
}
