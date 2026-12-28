//! The learned move policy, as plain data. It has the form of the learned
//! evaluation: a list of templates with weights. Here a template is not tried
//! everywhere but at one place, with its origin on the cell that a move
//! fills. The chance of a move is
//!
//! ```text
//! exp(sum of the weights of the templates that fit) / the same over all moves
//! ```
//!
//! Nothing in here knows a game. That a move wins, blocks or prepares
//! something is for the learner to find.
pub mod regions;
use crate::game::{Game, State, EMPTY, MINE, OFF, THEIRS};
use crate::model::{Pred, Template, Term};

/// Offsets are from the cell of the move, which itself is no part of a
/// template: it is always empty.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct Policy {
    pub terms: Vec<Term>,
}

/// Whether a template fits at the cell (x, y): the definition.
pub fn fits(game: &Game, t: &Template, s: &State, x: i32, y: i32) -> bool {
    t.preds
        .iter()
        .all(|p| game.content(s, x + p.dx as i32, y + p.dy as i32) & p.mask != 0)
}

/// The cell of a bit of the board.
pub fn cell_of(game: &Game, bit: u64) -> (i32, i32) {
    let at = bit.trailing_zeros() as usize;
    ((at % game.stride()) as i32, (at / game.stride()) as i32)
}

/// How the line of a term begins, so that it can share a file with a model.
pub const WORD: &str = "move-term";

impl Policy {
    /// The sum for one move: the definition that everything else must equal.
    pub fn raw(&self, game: &Game, s: &State, mv: u8) -> f64 {
        let (x, y) = cell_of(game, game.landing(s, mv));
        self.terms
            .iter()
            .filter(|t| fits(game, &t.template, s, x, y))
            .map(|t| t.weight)
            .sum()
    }
    pub fn compile(&self, game: &Game) -> CompiledPolicy {
        let mut at = vec![vec![]; u64::BITS as usize];
        for y in 0..game.h {
            for x in 0..game.w {
                at[game.bit(x, y).trailing_zeros() as usize] = self
                    .terms
                    .iter()
                    .filter_map(|t| Test::new(game, t, x as i32, y as i32))
                    .collect();
            }
        }
        CompiledPolicy {
            terms: self.terms.len(),
            at,
        }
    }
    /// One line per term, for files.
    pub fn to_text(&self) -> String {
        let line = |t: &Term| {
            let cells: Vec<String> = (t.template.preds.iter())
                .map(|p| format!("{},{},{}", p.dy, p.dx, p.mask))
                .collect();
            format!("{WORD} {:?} {} {}\n", t.weight, t.born, cells.join(" "))
        };
        self.terms.iter().map(line).collect()
    }
    pub fn from_text(text: &str) -> Option<Policy> {
        let mut out = Policy::default();
        for line in text.lines() {
            let mut words = line.split_whitespace();
            if words.next()? != WORD {
                return None;
            }
            let weight = words.next()?.parse().ok()?;
            let born = words.next()?.parse().ok()?;
            let mut preds = vec![];
            for w in words {
                let mut n = w.split(',');
                preds.push(Pred {
                    dy: n.next()?.parse().ok()?,
                    dx: n.next()?.parse().ok()?,
                    mask: n.next()?.parse().ok()?,
                });
            }
            out.terms.push(Term {
                template: Template { preds },
                weight,
                born,
            });
        }
        Some(out)
    }
}

#[derive(Clone, Copy, Debug)]
pub(crate) struct Test {
    not_mine: u64,
    not_theirs: u64,
    not_empty: u64,
    weight: f64,
}
impl Test {
    #[inline]
    pub(crate) fn passes(&self, s: &State) -> bool {
        let empty = !(s.mine | s.theirs);
        (s.mine & self.not_mine) | (s.theirs & self.not_theirs) | (empty & self.not_empty) == 0
    }

    /// None where the template cannot fit, because a cell outside the board
    /// has to be inside.
    pub(crate) fn new(game: &Game, term: &Term, x: i32, y: i32) -> Option<Test> {
        let mut test = Test {
            not_mine: 0,
            not_theirs: 0,
            not_empty: 0,
            weight: term.weight,
        };
        for p in &term.template.preds {
            let (cx, cy) = (x + p.dx as i32, y + p.dy as i32);
            if cx < 0 || cy < 0 || cx >= game.w as i32 || cy >= game.h as i32 {
                if p.mask & OFF == 0 {
                    return None;
                }
                continue;
            }
            let bit = game.bit(cx as usize, cy as usize);
            for (content, not) in [
                (MINE, &mut test.not_mine),
                (THEIRS, &mut test.not_theirs),
                (EMPTY, &mut test.not_empty),
            ] {
                if p.mask & content == 0 {
                    *not |= bit;
                }
            }
        }
        Some(test)
    }
}

/// A policy made ready for one board: for each cell the tests that a move
/// there has to do. It gives the very bits of `Policy::raw`.
#[derive(Clone, Debug)]
pub struct CompiledPolicy {
    terms: usize,
    at: Vec<Vec<Test>>,
}
impl CompiledPolicy {
    /// Logical compiled payload excluding allocator and spare capacity.
    pub fn bytes(&self) -> usize {
        std::mem::size_of::<Self>()
            + self
                .at
                .iter()
                .map(|r| std::mem::size_of::<Vec<Test>>() + std::mem::size_of_val(r.as_slice()))
                .sum::<usize>()
    }
    pub fn terms(&self) -> usize {
        self.terms
    }
    /// The sum for the move that fills `landing`.
    #[inline]
    pub fn raw(&self, s: &State, landing: u64) -> f64 {
        let mut sum = 0.0;
        for t in &self.at[landing.trailing_zeros() as usize] {
            if t.passes(s) {
                sum += t.weight;
            }
        }
        sum
    }
}

/// Turn sums into chances, in place.
#[inline]
pub fn softmax(sums: &mut [f64]) {
    let most = sums.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let mut total = 0.0;
    for x in sums.iter_mut() {
        *x = (*x - most).exp();
        total += *x;
    }
    for x in sums.iter_mut() {
        *x /= total;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, TTT};
    use crate::rng::Rng;

    #[test]
    fn compiled_equals_the_definition_bit_for_bit() {
        let mut rng = Rng::new(11);
        for game in [TTT, C4] {
            let terms = (0..40)
                .map(|i| Term {
                    template: Template {
                        preds: (0..1 + rng.below(4))
                            .map(|_| Pred {
                                dy: rng.below(7) as i8 - 3,
                                dx: rng.below(7) as i8 - 3,
                                mask: 1 + rng.below(14) as u8,
                            })
                            .collect(),
                    },
                    weight: rng.unit() - 0.5,
                    born: i,
                })
                .collect();
            let policy = Policy { terms };
            assert_eq!(Policy::from_text(&policy.to_text()).as_ref(), Some(&policy));
            let compiled = policy.compile(&game);
            for _ in 0..100 {
                let mut s = game.start();
                while game.outcome(&s).is_none() {
                    let moves = game.moves(&s);
                    for &m in moves.as_slice() {
                        assert_eq!(
                            policy.raw(&game, &s, m).to_bits(),
                            compiled.raw(&s, game.landing(&s, m)).to_bits()
                        );
                    }
                    s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
                }
            }
        }
    }
}
pub mod specialists;
