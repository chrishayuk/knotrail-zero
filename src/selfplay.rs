//! Self-play: the only source of experience.
use crate::arena::Kind;
use crate::game::{Game, Moves, State};
use crate::mcts::{Config, Noise, Search};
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

/// Who searches: what is known, and how the search uses it.
#[derive(Clone, Copy)]
pub struct Side<'a> {
    pub kind: Kind,
    pub model: Option<&'a Compiled>,
    pub policy: Option<&'a CompiledPolicy>,
}

/// Earlier players as opponents.
#[derive(Clone, Copy)]
pub struct Past<'a> {
    pub players: &'a [Side<'a>],
    /// Share of the games in which one of them has one side.
    pub share: f64,
}
impl Past<'_> {
    pub const NONE: Past<'static> = Past {
        players: &[],
        share: 0.0,
    };
}
/// Keeps the choice of the opponent apart from the numbers of the game.
const PAST_STREAM: u64 = 4;

#[derive(Clone, Copy, Debug)]
pub struct Play {
    pub games: usize,
    pub sims: u32,
    /// Plies in which a move is drawn in proportion to its visits.
    pub warm: usize,
    /// Chance of a random move at any ply.
    pub wander: f64,
    pub threads: usize,
    /// Let the search prove values, and learn from every proved position.
    pub prove: bool,
    pub noise: Option<Noise>,
}

/// The earlier player of this game, if it has one, and whether it moves at the
/// even plies (0) or the odd ones (1).
fn opponent<'a>(past: &Past<'a>, seed: u64, i: u64) -> Option<(Side<'a>, usize)> {
    if past.players.is_empty() || past.share == 0.0 {
        return None;
    }
    let mut rng = Rng::of(seed, PAST_STREAM, i);
    (rng.unit() < past.share).then(|| (past.players[rng.below(past.players.len())], rng.below(2)))
}

/// Games of `me` against itself, and some against earlier players. Only the
/// positions that `me` searched are kept.
///
/// The first games begin at `starts`, one each, and the others at the empty
/// board.
pub fn self_play(
    game: &Game,
    me: Side,
    past: Past,
    starts: &[State],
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
                let other = opponent(&past, seed, i as u64);
                let mut s = starts.get(i).copied().unwrap_or(game.start());
                let mut seen: Vec<Sample> = vec![];
                let mut mine: Vec<bool> = vec![];
                let mut extra: Vec<Sample> = vec![];
                let mut known = std::collections::HashSet::new();
                let last = loop {
                    if let Some(v) = game.outcome(&s) {
                        break v;
                    }
                    let (side, is_me) = match other {
                        Some((other, parity)) if seen.len() % 2 == parity => (other, false),
                        _ => (me, true),
                    };
                    let leaf = side.kind.leaf(side.model, side.policy);
                    let mut search = Search::new(
                        *game,
                        s,
                        leaf,
                        Config {
                            prove: play.prove,
                            noise: play.noise,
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
                    mine.push(is_me);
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
                let kept = seen.into_iter().zip(mine).filter(|k| k.1).map(|k| k.0);
                out.lock().unwrap().extend(kept.chain(extra));
            });
        }
    });
    let mut all = out.into_inner().unwrap();
    all.sort_by_key(|s| (s.game, (s.s.mine | s.s.theirs).count_ones(), s.s));
    all
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::TTT;

    const PLAY: Play = Play {
        games: 40,
        sims: 20,
        warm: 2,
        wander: 0.1,
        threads: 3,
        prove: false,
        noise: None,
    };
    const ME: Side = Side {
        kind: Kind::Rollout,
        model: None,
        policy: None,
    };
    #[test]
    fn a_game_against_an_earlier_player_keeps_one_side_with_its_result() {
        let past = Past {
            players: &[ME],
            share: 1.0,
        };
        // The earlier player is the same one here, so the games are the same
        // and only half of the positions are kept.
        let all = self_play(&TTT, ME, Past::NONE, &[], &PLAY, 5, 0);
        let kept = self_play(&TTT, ME, past, &[], &PLAY, 5, 0);
        assert!(!kept.is_empty() && kept.len() < all.len());
        for s in &kept {
            let same = all.iter().find(|a| (a.game, a.s) == (s.game, s.s)).unwrap();
            assert_eq!((same.z, same.q, same.visits), (s.z, s.q, s.visits));
        }
        for game in 0..PLAY.games as u32 {
            let plies = kept
                .iter()
                .filter(|s| s.game == game)
                .map(|s| TTT.ply(&s.s) % 2);
            let sides: std::collections::HashSet<u32> = plies.collect();
            assert!(sides.len() <= 1);
        }
        // Without a share nothing changes.
        let none = Past { share: 0.0, ..past };
        assert_eq!(self_play(&TTT, ME, none, &[], &PLAY, 5, 0).len(), all.len());
    }
    #[test]
    fn games_begin_where_they_are_told_and_keep_their_results() {
        let start = [0, 4, 8].iter().fold(TTT.start(), |s, &m| TTT.play(&s, m));
        let some = self_play(&TTT, ME, Past::NONE, &[start; 5], &PLAY, 5, 0);
        let all = self_play(&TTT, ME, Past::NONE, &[], &PLAY, 5, 0);
        let first = |x: &[Sample], game: u32| x.iter().find(|s| s.game == game).unwrap().s;
        for game in 0..PLAY.games as u32 {
            let wanted = if game < 5 { start } else { TTT.start() };
            assert_eq!(first(&some, game), wanted);
        }
        // Results alternate between the sides, whoever begins.
        for w in some.windows(2).filter(|w| w[0].game == w[1].game) {
            assert_eq!(w[0].z, -w[1].z);
        }
        // The other games are those that were played without any starts.
        let rest = |x: &[Sample]| -> Vec<(u32, State)> {
            x.iter()
                .filter(|s| s.game >= 5)
                .map(|s| (s.game, s.s))
                .collect()
        };
        assert_eq!(rest(&some), rest(&all));
    }
}
