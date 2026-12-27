//! The learned evaluation, as plain data. A model is a bias and a list of
//! terms. A term is a template with a weight. A template is a small set of
//! cells, each with the contents it accepts, and it is tried at every place on
//! the board. The value of a position for the player to move is
//!
//! ```text
//! tanh(bias + sum over terms, in order, of weight * matches)
//! ```
//!
//! where matches is the number of placements at which every cell holds an
//! accepted content. Nothing in here knows a game: a line of three, a threat
//! or a block is a template that the learner has to find.
use crate::game::{Game, State, EMPTY, MINE, OFF, THEIRS};

/// One cell of a template: an offset from the anchor and the accepted
/// contents, a union of EMPTY, MINE, THEIRS and OFF (outside the board).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Pred {
    pub dy: i8,
    pub dx: i8,
    pub mask: u8,
}

/// Cells in order of (dy, dx), the first at (0, 0).
#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Default)]
pub struct Template {
    pub preds: Vec<Pred>,
}

/// A cell of one placement that lies on the board.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Placed {
    pub x: usize,
    pub y: usize,
    pub mask: u8,
}

impl Template {
    /// Sort the cells and move the first to (0, 0).
    pub fn canonical(mut preds: Vec<Pred>) -> Template {
        preds.sort();
        if let Some(first) = preds.first().copied() {
            for p in &mut preds {
                p.dy -= first.dy;
                p.dx -= first.dx;
            }
        }
        Template { preds }
    }
    /// Every placement on a board, in order of anchor (y, then x). A placement
    /// counts if at least one cell is on the board and every cell outside it
    /// accepts OFF. Each lists its cells on the board, in template order.
    pub fn placements(&self, game: &Game) -> Vec<Vec<Placed>> {
        let mut out = vec![];
        if self.preds.is_empty() {
            return out;
        }
        let (w, h) = (game.w as i32, game.h as i32);
        let lo_y = -self.preds.iter().map(|p| p.dy as i32).max().unwrap();
        let hi_y = h - 1 - self.preds.iter().map(|p| p.dy as i32).min().unwrap();
        let lo_x = -self.preds.iter().map(|p| p.dx as i32).max().unwrap();
        let hi_x = w - 1 - self.preds.iter().map(|p| p.dx as i32).min().unwrap();
        for ay in lo_y..=hi_y {
            'anchor: for ax in lo_x..=hi_x {
                let mut cells = vec![];
                for p in &self.preds {
                    let (x, y) = (ax + p.dx as i32, ay + p.dy as i32);
                    if x < 0 || y < 0 || x >= w || y >= h {
                        if p.mask & OFF == 0 {
                            continue 'anchor;
                        }
                    } else {
                        cells.push(Placed {
                            x: x as usize,
                            y: y as usize,
                            mask: p.mask,
                        });
                    }
                }
                if !cells.is_empty() {
                    out.push(cells);
                }
            }
        }
        out
    }
    /// For people: `[mine](0,0) [empty](0,1)`, offsets as (dx, dy).
    pub fn show(&self) -> String {
        let name = |mask: u8| {
            let mut parts = vec![];
            for (bit, word) in [
                (MINE, "mine"),
                (THEIRS, "theirs"),
                (EMPTY, "empty"),
                (OFF, "off"),
            ] {
                if mask & bit != 0 {
                    parts.push(word);
                }
            }
            parts.join("|")
        };
        let cells: Vec<String> = self
            .preds
            .iter()
            .map(|p| format!("{}@({},{})", name(p.mask), p.dx, p.dy))
            .collect();
        cells.join(" ")
    }
    /// A small picture: m mine, t theirs, e empty, # off, other sets as digits.
    pub fn picture(&self) -> String {
        if self.preds.is_empty() {
            return String::new();
        }
        let min_x = self.preds.iter().map(|p| p.dx).min().unwrap();
        let max_x = self.preds.iter().map(|p| p.dx).max().unwrap();
        let max_y = self.preds.iter().map(|p| p.dy).max().unwrap();
        let mut rows = vec![];
        for dy in (0..=max_y).rev() {
            let mut row = String::new();
            for dx in min_x..=max_x {
                row.push(
                    match self
                        .preds
                        .iter()
                        .find(|p| p.dx == dx && p.dy == dy)
                        .map(|p| p.mask)
                    {
                        None => ' ',
                        Some(MINE) => 'm',
                        Some(THEIRS) => 't',
                        Some(EMPTY) => 'e',
                        Some(OFF) => '#',
                        Some(m) if m == MINE | THEIRS => 's',
                        Some(m) if m == MINE | THEIRS | OFF => 'f',
                        Some(m) if m == MINE | EMPTY => 'M',
                        Some(m) if m == THEIRS | EMPTY => 'T',
                        Some(m) => char::from_digit(m as u32, 16).unwrap_or('?'),
                    },
                );
            }
            rows.push(row);
        }
        rows.join("/")
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Term {
    pub template: Template,
    pub weight: f64,
    /// The generation that added it.
    pub born: u32,
}

#[derive(Clone, Debug, PartialEq, Default)]
pub struct Model {
    pub bias: f64,
    pub terms: Vec<Term>,
}

impl Model {
    /// Matches of one template: the definition, written for clarity.
    pub fn matches(game: &Game, t: &Template, s: &State) -> u32 {
        let mut n = 0;
        for cells in t.placements(game) {
            if cells
                .iter()
                .all(|c| game.content(s, c.x as i32, c.y as i32) & c.mask != 0)
            {
                n += 1;
            }
        }
        n
    }
    /// The sum before tanh: the definition that everything else must equal.
    pub fn raw(&self, game: &Game, s: &State) -> f64 {
        let mut sum = self.bias;
        for t in &self.terms {
            sum += t.weight * Model::matches(game, &t.template, s) as f64;
        }
        sum
    }
    pub fn value(&self, game: &Game, s: &State) -> f64 {
        self.raw(game, s).tanh()
    }
    pub fn compile(&self, game: &Game) -> Compiled {
        let mut c = Compiled {
            bias: self.bias,
            weights: vec![],
            ends: vec![],
            tests: vec![],
            term_of: vec![],
            by_bit: vec![vec![]; 64],
        };
        for t in &self.terms {
            for cells in t.template.placements(game) {
                let mut test = Test {
                    not_mine: 0,
                    not_theirs: 0,
                    not_empty: 0,
                };
                for cell in cells {
                    let b = game.bit(cell.x, cell.y);
                    if cell.mask & MINE == 0 {
                        test.not_mine |= b;
                    }
                    if cell.mask & THEIRS == 0 {
                        test.not_theirs |= b;
                    }
                    if cell.mask & EMPTY == 0 {
                        test.not_empty |= b;
                    }
                }
                let mut bits = test.not_mine | test.not_theirs | test.not_empty;
                while bits != 0 {
                    c.by_bit[bits.trailing_zeros() as usize].push(c.tests.len() as u32);
                    bits &= bits - 1;
                }
                c.term_of.push(c.weights.len() as u32);
                c.tests.push(test);
            }
            c.weights.push(t.weight);
            c.ends.push(c.tests.len() as u32);
        }
        c
    }
    /// One line per term, for files and reports.
    pub fn to_text(&self) -> String {
        let mut out = format!("bias {:?}\n", self.bias);
        for t in &self.terms {
            let cells: Vec<String> = t
                .template
                .preds
                .iter()
                .map(|p| format!("{},{},{}", p.dy, p.dx, p.mask))
                .collect();
            out.push_str(&format!(
                "term {:?} {} {}\n",
                t.weight,
                t.born,
                cells.join(" ")
            ));
        }
        out
    }
    pub fn from_text(text: &str) -> Option<Model> {
        let mut m = Model::default();
        for line in text.lines() {
            let mut words = line.split_whitespace();
            match words.next()? {
                "bias" => m.bias = words.next()?.parse().ok()?,
                "term" => {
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
                    m.terms.push(Term {
                        template: Template { preds },
                        weight,
                        born,
                    });
                }
                _ => return None,
            }
        }
        Some(m)
    }
}

#[derive(Clone, Copy, Debug)]
struct Test {
    not_mine: u64,
    not_theirs: u64,
    not_empty: u64,
}

/// A model made ready for one board: three bit tests per placement. It gives
/// the very bits of `Model::raw`.
#[derive(Clone, Debug)]
pub struct Compiled {
    pub bias: f64,
    pub weights: Vec<f64>,
    ends: Vec<u32>,
    tests: Vec<Test>,
    /// The term of each test, and for each bit of the board the tests that
    /// look at it.
    term_of: Vec<u32>,
    by_bit: Vec<Vec<u32>>,
}
impl Test {
    #[inline]
    fn passes(&self, mine: u64, theirs: u64) -> bool {
        (mine & self.not_mine) | (theirs & self.not_theirs) | (!(mine | theirs) & self.not_empty)
            == 0
    }
}
impl Compiled {
    /// The sum for the position after a move, seen by the other player,
    /// without testing every placement again. `turned` holds the counts of
    /// the position before the move with the sides exchanged, `landing` is
    /// the bit that the move fills. Only tests that look at that bit can
    /// change. The result has the very bits of `raw` on the new position.
    #[inline]
    pub fn raw_after(
        &self,
        turned: &[u32],
        before: &State,
        landing: u64,
        scratch: &mut [u32],
    ) -> f64 {
        scratch.copy_from_slice(turned);
        let (mine, theirs) = (before.theirs, before.mine);
        for &i in &self.by_bit[landing.trailing_zeros() as usize] {
            let t = &self.tests[i as usize];
            let (was, is) = (t.passes(mine, theirs), t.passes(mine, theirs | landing));
            if was != is {
                let n = &mut scratch[self.term_of[i as usize] as usize];
                *n = if is { *n + 1 } else { *n - 1 };
            }
        }
        let mut sum = self.bias;
        for (w, n) in self.weights.iter().zip(scratch.iter()) {
            sum += w * *n as f64;
        }
        sum
    }
    pub fn terms(&self) -> usize {
        self.weights.len()
    }
    /// Placement tests in one evaluation.
    pub fn tests(&self) -> usize {
        self.tests.len()
    }
    #[inline]
    pub fn counts(&self, s: &State, out: &mut [u32]) {
        let empty = !(s.mine | s.theirs);
        let mut from = 0;
        for (i, &end) in self.ends.iter().enumerate() {
            let mut n = 0;
            for t in &self.tests[from..end as usize] {
                n += ((s.mine & t.not_mine) | (s.theirs & t.not_theirs) | (empty & t.not_empty)
                    == 0) as u32;
            }
            out[i] = n;
            from = end as usize;
        }
    }
    #[inline]
    pub fn raw(&self, s: &State) -> f64 {
        let empty = !(s.mine | s.theirs);
        let mut sum = self.bias;
        let mut from = 0;
        for (i, &end) in self.ends.iter().enumerate() {
            let mut n = 0u32;
            for t in &self.tests[from..end as usize] {
                n += ((s.mine & t.not_mine) | (s.theirs & t.not_theirs) | (empty & t.not_empty)
                    == 0) as u32;
            }
            sum += self.weights[i] * n as f64;
            from = end as usize;
        }
        sum
    }
    #[inline]
    pub fn value(&self, s: &State) -> f64 {
        self.raw(s).tanh()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, TTT};
    use crate::rng::Rng;

    fn random_model(rng: &mut Rng, terms: usize) -> Model {
        let mut m = Model {
            bias: rng.unit() - 0.5,
            terms: vec![],
        };
        for i in 0..terms {
            let n = 1 + rng.below(4);
            let mut preds: Vec<Pred> = vec![];
            while preds.len() < n {
                let p = Pred {
                    dy: rng.below(4) as i8,
                    dx: rng.below(4) as i8 - 1,
                    mask: 1 + rng.below(14) as u8,
                };
                if !preds.iter().any(|q| q.dy == p.dy && q.dx == p.dx) {
                    preds.push(p);
                }
            }
            m.terms.push(Term {
                template: Template::canonical(preds),
                weight: rng.unit() - 0.5,
                born: i as u32,
            });
        }
        m
    }
    #[test]
    fn compiled_equals_the_definition_bit_for_bit() {
        let mut rng = Rng::new(7);
        for game in [TTT, C4] {
            for _ in 0..20 {
                let model = random_model(&mut rng, 12);
                let compiled = model.compile(&game);
                assert_eq!(Model::from_text(&model.to_text()).as_ref(), Some(&model));
                for _ in 0..30 {
                    let mut s = game.start();
                    let (mut turned, mut scratch) =
                        (vec![0u32; compiled.terms()], vec![0u32; compiled.terms()]);
                    while game.outcome(&s).is_none() {
                        assert_eq!(model.raw(&game, &s).to_bits(), compiled.raw(&s).to_bits());
                        let moves = game.moves(&s);
                        compiled.counts(
                            &State {
                                mine: s.theirs,
                                theirs: s.mine,
                            },
                            &mut turned,
                        );
                        for &m in moves.as_slice() {
                            let after =
                                compiled.raw_after(&turned, &s, game.landing(&s, m), &mut scratch);
                            assert_eq!(
                                after.to_bits(),
                                model.raw(&game, &game.play(&s, m)).to_bits()
                            );
                        }
                        s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
                    }
                }
            }
        }
    }
}
