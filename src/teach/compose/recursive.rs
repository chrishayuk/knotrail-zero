//! Each new link may read earlier links. A round sees only the previous
//! graph. Links are numbered after the original move terms in creation order.
use super::{
    extend, gated, masks, optimize, ranked_pairs, weights, Cfg, Composition, Fitting, Game, Lesson,
    Link, State,
};
use crate::game::Moves;
use crate::policy::Test;
use std::collections::HashSet;

impl Composition {
    /// Base terms are at depth zero. Every link adds one to its deeper input.
    pub fn depths(&self) -> Vec<usize> {
        let mut depths = vec![0usize; self.base.terms.len()];
        for l in &self.links {
            depths.push(1 + depths[l.here].max(depths[l.elsewhere]));
        }
        depths
    }

    /// Reserve one slot to exercise the fixed depth if supported. An
    /// adaptive run simply takes the highest ranked non-duplicate columns.
    pub fn grow(
        &mut self,
        game: &Game,
        train: &[Lesson],
        cfg: &Cfg,
        cap: Option<usize>,
        seed: u64,
    ) {
        let flat = Fitting::new(game, &self.base, train, cfg.threads);
        let base = self.base.terms.len();
        let f = extend(&flat, base, &self.links);
        let mut w = weights(&self.base);
        w.extend(self.links.iter().map(|l| l.weight));
        let n = w.len();
        let depths = self.depths();
        let next = 1 + depths.iter().max().unwrap();
        let limit = cap.unwrap_or(next).min(next);
        assert!(limit > 0);
        let mut candidates = ranked_pairs(&f, &w);
        let depth = |i: usize| 1 + depths[i / n].max(depths[i % n]);
        candidates.retain(|&(_, i)| depth(i) <= limit);
        let mut columns = vec![vec![0u16; f.lessons()]; n];
        let mut at = vec![0; n];
        for i in 0..f.lessons() {
            masks(&f, i, &mut at);
            for (col, &x) in columns.iter_mut().zip(&at) {
                col[i] = x;
            }
        }
        let mut seen: HashSet<Vec<u16>> = columns.iter().cloned().collect();
        let mut added = 0;
        for deep in [true, false] {
            if deep && cap.is_none() {
                continue;
            }
            for &(_, i) in &candidates {
                if added == cfg.grow {
                    break;
                }
                if deep && depth(i) != limit {
                    continue;
                }
                let (a, b) = (i / n, i % n);
                let col = columns[a]
                    .iter()
                    .zip(&columns[b])
                    .map(|(&x, &y)| gated(x, y))
                    .collect();
                if seen.insert(col) {
                    self.links.push(Link {
                        here: a,
                        elsewhere: b,
                        weight: 0.,
                    });
                    added += 1;
                    if deep {
                        break;
                    }
                }
            }
        }
        assert_eq!(
            added, cfg.grow,
            "not enough distinct supported relationships"
        );
        w.resize(n + added, 0.);
        optimize(&extend(&flat, base, &self.links), &mut w, cfg, seed);
        for (t, &x) in self.base.terms.iter_mut().zip(&w) {
            t.weight = x;
        }
        for (l, &x) in self.links.iter_mut().zip(&w[base..]) {
            l.weight = x;
        }
    }

    pub fn compile(&self, game: &Game) -> Graph {
        let mut cells = vec![vec![]; 64];
        for y in 0..game.h {
            for x in 0..game.w {
                let at = game.bit(x, y).trailing_zeros() as usize;
                for (i, t) in self.base.terms.iter().enumerate() {
                    if let Some(test) = Test::new(game, t, x as i32, y as i32) {
                        cells[at].push((i, test));
                    }
                }
            }
        }
        Graph {
            cells,
            weights: weights(&self.base),
            links: self.links.clone(),
        }
    }
}

/// Same runtime for ordinary and recursive policies in cost comparisons.
pub struct Graph {
    cells: Vec<Vec<(usize, Test)>>,
    weights: Vec<f64>,
    links: Vec<Link>,
}

pub struct Board {
    moves: Moves,
    scores: [f64; Moves::MOST],
    masks: Vec<u16>,
}

impl Graph {
    pub fn prepare(&self, game: &Game, s: &State) -> Board {
        let moves = game.moves(s);
        let mut scores = [0.; Moves::MOST];
        let mut masks = vec![0; self.weights.len() + self.links.len()];
        for (k, &m) in moves.as_slice().iter().enumerate() {
            let cell = game.landing(s, m).trailing_zeros() as usize;
            for &(index, test) in &self.cells[cell] {
                if test.passes(s) {
                    scores[k] += self.weights[index];
                    masks[index] |= 1 << k;
                }
            }
        }
        Board {
            moves,
            scores,
            masks,
        }
    }

    /// Suppressed links produce neither a score nor an input for later links.
    /// Every link's mask is overwritten even when the board is reused.
    pub fn decide(&self, b: &mut Board, remove: impl Fn(usize) -> bool) -> u8 {
        let mut scores = b.scores;
        for (i, l) in self.links.iter().enumerate() {
            let mut m = if remove(i) {
                0
            } else {
                gated(b.masks[l.here], b.masks[l.elsewhere])
            };
            b.masks[self.weights.len() + i] = m;
            while m != 0 {
                scores[m.trailing_zeros() as usize] += l.weight;
                m &= m - 1;
            }
        }
        b.moves.m[super::first(&scores[..b.moves.n as usize])]
    }

    pub fn choose(&self, game: &Game, s: &State) -> u8 {
        self.decide(&mut self.prepare(game, s), |_| false)
    }
}

impl Board {
    /// Read only after decide, with the index in the full graph.
    pub fn active(&self, index: usize) -> bool {
        self.masks[index] != 0
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, OFF};
    use crate::model::{Pred, Template, Term};
    use crate::policy::Policy;
    use crate::teach::compose::Link;

    fn chain() -> Composition {
        // The two edge detectors have no weight of their own. The weight
        // that prefers the right edge lives only at the end of the chain.
        let edge = |dx| Term {
            template: Template {
                preds: vec![Pred {
                    dx,
                    dy: 0,
                    mask: OFF,
                }],
            },
            weight: 0.0,
            born: 1,
        };
        let mut links = vec![Link {
            here: 0,
            elsewhere: 1,
            weight: 0.,
        }];
        for i in 1..8 {
            links.push(Link {
                here: i % 2,
                elsewhere: 1 + i,
                weight: if i == 7 { 2. } else { 0. },
            });
        }
        Composition {
            base: Policy {
                terms: vec![edge(-1), edge(1)],
            },
            links,
        }
    }

    #[test]
    fn an_unweighted_ancestor_can_be_essential_and_restored() {
        let m = chain();
        assert_eq!(m.depths(), vec![0, 0, 1, 2, 3, 4, 5, 6, 7, 8]);
        let graph = m.compile(&C4);
        let mut board = graph.prepare(&C4, &C4.start());
        for cut in 0..8 {
            assert_eq!(graph.decide(&mut board, |i| i == cut), 0);
            assert!(!board.active(9));
            assert_eq!(graph.decide(&mut board, |_| false), 6);
            assert!(board.active(9));
        }
        assert_eq!(m.choose(&C4, &C4.start()), 6);
        let saved = m.to_text();
        assert_eq!(Composition::from_text(&saved), Some(m));
        assert!(
            Composition::from_text(&saved.replace("elsewhere 0 1 ", "elsewhere 0 2 ")).is_none()
        );
    }

    #[test]
    fn recursive_training_and_play_have_the_same_inputs() {
        let m = chain();
        let data = vec![Lesson {
            s: C4.start(),
            share: vec![1. / 7.; 7],
        }];
        let f = Fitting::new(&C4, &m.base, &data, 1);
        let full = extend(&f, 2, &m.links);
        assert_eq!(full.terms(0), &[0, 2, 4, 6, 8]);
        assert_eq!(full.terms(6), &[1, 3, 5, 7, 9]);
        let mut scores = vec![];
        let mut w = vec![0.; 10];
        w[9] = 2.;
        full.chances(&w, 0, &mut scores);
        let mut expected = m.scores(&C4, &C4.start());
        crate::policy::softmax(&mut expected);
        assert_eq!(scores, expected);
    }
}
