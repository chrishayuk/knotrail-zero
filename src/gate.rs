//! Whether a candidate replaces the holder. The usual gate plays a fixed number
//! of games and compares the points with a bar. The adaptive one plays until
//! the answer is clear, and says so when it stays open.
use crate::arena::{Fixture, Player, Score};

/// Half the width of the interval, in standard errors, at each of LOOKS looks.
/// It is wider than the usual 1.96, since every look is another chance to be
/// wrong. With this one, found by simulation for looks at doubling numbers of
/// games, all of them together give a wrong verdict in 5 of 100 matches of
/// equal players.
const BOUND: f64 = 2.49;
const LOOKS: u32 = 5;
/// Points of a player as strong as the other.
const EVEN: f64 = 0.5;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    Accepted,
    Rejected,
    /// As many games as allowed did not decide it. The loop goes on with the
    /// holder, and the candidate is kept apart from those that are worse.
    Open,
}
impl Verdict {
    pub fn is_accepted(self) -> bool {
        self == Verdict::Accepted
    }
    pub fn word(self) -> &'static str {
        match self {
            Verdict::Accepted => "ACCEPTED",
            Verdict::Rejected => "rejected",
            Verdict::Open => "open",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Gate {
    /// So many pairs of games, and the points that are enough.
    Fixed { pairs: usize, bar: f64 },
    /// So many pairs at most. The first look comes after a sixteenth of them,
    /// and each look after that at twice as many.
    Adaptive { pairs: usize },
    /// No games: every candidate replaces the holder, as in AlphaZero.
    Always,
}
impl Gate {
    pub fn judge(
        &self,
        fixture: &Fixture,
        candidate: &Player,
        holder: &Player,
    ) -> (Score, Verdict) {
        match *self {
            Gate::Always => (Score::default(), Verdict::Accepted),
            Gate::Fixed { pairs, bar } => {
                let score = fixture.play(candidate, holder, 0..pairs);
                let verdict = if score.points() >= bar {
                    Verdict::Accepted
                } else {
                    Verdict::Rejected
                };
                (score, verdict)
            }
            Gate::Adaptive { pairs } => {
                let mut score = Score::default();
                let mut played = 0;
                for look in 1..=LOOKS {
                    let until = (pairs >> (LOOKS - look)).max(1);
                    score.add(&fixture.play(candidate, holder, played..until));
                    played = until;
                    let far = score.points() - EVEN;
                    if far.abs() > BOUND * score.error() {
                        let verdict = if far > 0.0 {
                            Verdict::Accepted
                        } else {
                            Verdict::Rejected
                        };
                        return (score, verdict);
                    }
                }
                (score, Verdict::Open)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;
    use crate::mind::Mind;

    fn fixture(seed: u64) -> Fixture {
        Fixture {
            game: C4,
            opening: 4,
            seed,
            threads: 4,
        }
    }
    #[test]
    fn a_clear_case_needs_few_games_and_a_close_one_gets_them_all() {
        let gate = Gate::Adaptive { pairs: 160 };
        let (strong, weak) = (Player::rollout(100), Player::rollout(5));
        let (score, verdict) = gate.judge(&fixture(1), &strong, &weak);
        assert_eq!((score.games(), verdict), (20, Verdict::Accepted));
        let (score, verdict) = gate.judge(&fixture(1), &weak, &strong);
        assert_eq!((score.games(), verdict), (20, Verdict::Rejected));
        // A learned player never draws a random number, so against itself it is
        // even in every pair.
        let mind = Mind::from_text(include_str!("../bench/c4-seed-1.model")).unwrap();
        let same = mind.player(&C4, 5);
        let (score, verdict) = gate.judge(&fixture(1), &same, &same);
        assert_eq!(score.points(), EVEN);
        assert_eq!((score.games(), verdict), (320, Verdict::Open));
    }
    /// The looks add up to one match: no opening is played twice.
    #[test]
    fn a_match_in_parts_is_the_whole_match() {
        let (a, b) = (Player::rollout(20), Player::rollout(10));
        let whole = fixture(7).play(&a, &b, 0..40);
        let mut parts = fixture(7).play(&a, &b, 0..15);
        parts.add(&fixture(7).play(&a, &b, 15..40));
        let count = |s: &Score| (s.wins, s.draws, s.losses, s.moves);
        assert_eq!(count(&parts), count(&whole));
    }
    /// The rate of wrong verdicts between equal players, where every game is a
    /// throw of a coin.
    #[test]
    fn equal_players_are_seldom_told_apart() {
        let mut rng = crate::rng::Rng::new(5);
        let (runs, most) = (4000, 2000usize);
        let mut wrong = 0;
        for _ in 0..runs {
            let (mut wins, mut games) = (0u32, 0u32);
            for look in 1..=LOOKS {
                let until = (most >> (LOOKS - look)) as u32;
                while games < until {
                    wins += (rng.unit() < 0.5) as u32;
                    games += 1;
                }
                let score = Score {
                    wins,
                    losses: games - wins,
                    ..Score::default()
                };
                if (score.points() - EVEN).abs() > BOUND * score.error() {
                    wrong += 1;
                    break;
                }
            }
        }
        let rate = wrong as f64 / runs as f64;
        assert!((0.02..0.065).contains(&rate), "{rate}");
    }
}
