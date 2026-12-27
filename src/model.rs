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
            filled: std::array::from_fn(|_| vec![vec![]; u64::BITS as usize]),
        };
        for t in &self.terms {
            let term = c.weights.len() as u16;
            for cells in t.template.placements(game) {
                let mut test = Test::default();
                for cell in &cells {
                    test.look(game.bit(cell.x, cell.y), cell.mask);
                }
                for cell in &cells {
                    let bit = game.bit(cell.x, cell.y);
                    for (side, stone) in [MINE, THEIRS].into_iter().enumerate() {
                        let (was, is) = (cell.mask & EMPTY != 0, cell.mask & stone != 0);
                        if was != is {
                            c.filled[side][bit.trailing_zeros() as usize].push(Change {
                                rest: test.without(bit),
                                term,
                                appears: is,
                            });
                        }
                    }
                }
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

/// What must not be on the cells of one placement.
#[derive(Clone, Copy, Debug, Default)]
struct Test {
    not_mine: u64,
    not_theirs: u64,
    not_empty: u64,
}
impl Test {
    fn look(&mut self, bit: u64, mask: u8) {
        for (content, not) in [
            (MINE, &mut self.not_mine),
            (THEIRS, &mut self.not_theirs),
            (EMPTY, &mut self.not_empty),
        ] {
            if mask & content == 0 {
                *not |= bit;
            }
        }
    }
    fn without(mut self, bit: u64) -> Test {
        self.not_mine &= !bit;
        self.not_theirs &= !bit;
        self.not_empty &= !bit;
        self
    }
    #[inline]
    fn passes(&self, s: &State) -> bool {
        let empty = !(s.mine | s.theirs);
        (s.mine & self.not_mine) | (s.theirs & self.not_theirs) | (empty & self.not_empty) == 0
    }
}
/// A placement whose match depends on whether a cell is empty or holds a
/// stone of one side: it changes when that cell is filled, if the rest fits.
#[derive(Clone, Copy, Debug)]
struct Change {
    rest: Test,
    term: u16,
    /// Whether the match appears or disappears with the stone.
    appears: bool,
}

/// Whose stone fills a cell, as seen by the player to move.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Side {
    Mine = 0,
    Theirs = 1,
}

/// A model made ready for one board: three bit tests per placement. It gives
/// the very bits of `Model::raw`.
#[derive(Clone, Debug)]
pub struct Compiled {
    pub bias: f64,
    pub weights: Vec<f64>,
    ends: Vec<u32>,
    tests: Vec<Test>,
    /// By side and bit of the board: what a stone there can change.
    filled: [Vec<Vec<Change>>; 2],
}
impl Compiled {
    /// Bring the matches of every term up to date after a stone was put on
    /// an empty cell. `s` may be the position before or after it.
    #[inline]
    pub fn fill(&self, counts: &mut [u8], s: &State, landing: u64, side: Side) {
        for c in &self.filled[side as usize][landing.trailing_zeros() as usize] {
            // Not a branch: whether the rest fits is hard to foresee.
            let n = c.rest.passes(s) as u8;
            let to = &mut counts[c.term as usize];
            *to = if c.appears { *to + n } else { *to - n };
        }
    }
    /// The sum for given matches.
    #[inline]
    pub fn sum(&self, counts: &[u8]) -> f64 {
        let mut sum = self.bias;
        for (w, n) in self.weights.iter().zip(counts) {
            sum += w * *n as f64;
        }
        sum
    }
    /// The sum for the position after a move, seen by the other player,
    /// without testing every placement again. `turned` holds the matches of
    /// the position before the move with the sides exchanged, `landing` is
    /// the bit that the move fills. The result has the very bits of `raw` on
    /// the new position.
    #[inline]
    pub fn raw_after(
        &self,
        turned: &[u8],
        before: &State,
        landing: u64,
        scratch: &mut [u8],
    ) -> f64 {
        scratch.copy_from_slice(turned);
        self.fill(scratch, &before.turned(), landing, Side::Theirs);
        self.sum(scratch)
    }
    pub fn terms(&self) -> usize {
        self.weights.len()
    }
    /// Placement tests in one evaluation.
    pub fn tests(&self) -> usize {
        self.tests.len()
    }
    /// Matches of every term. A board has fewer places than a u8 can count.
    #[inline]
    pub fn counts(&self, s: &State, out: &mut [u8]) {
        let mut from = 0;
        for (to, &end) in out.iter_mut().zip(&self.ends) {
            let tests = &self.tests[from..end as usize];
            *to = tests.iter().map(|t| t.passes(s) as u8).sum();
            from = end as usize;
        }
    }
    #[inline]
    pub fn raw(&self, s: &State) -> f64 {
        let mut sum = self.bias;
        let mut from = 0;
        for (w, &end) in self.weights.iter().zip(&self.ends) {
            let tests = &self.tests[from..end as usize];
            let n: u32 = tests.iter().map(|t| t.passes(s) as u32).sum();
            sum += w * n as f64;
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

    /// What the search does: carry the matches of both sides along a game.
    #[test]
    fn matches_carried_along_equal_matches_counted_again() {
        let mut rng = Rng::new(17);
        for game in [TTT, C4] {
            let model = random_model(&mut rng, 30).compile(&game);
            let count = |s: &State| {
                let mut out = vec![0; model.terms()];
                model.counts(s, &mut out);
                out
            };
            for _ in 0..40 {
                let mut s = game.start();
                let (mut own, mut turned) = (count(&s), count(&s.turned()));
                while game.outcome(&s).is_none() {
                    let moves = game.moves(&s);
                    let mv = moves.m[rng.below(moves.n as usize)];
                    let landing = game.landing(&s, mv);
                    s = game.play(&s, mv);
                    std::mem::swap(&mut own, &mut turned);
                    model.fill(&mut own, &s, landing, Side::Theirs);
                    model.fill(&mut turned, &s.turned(), landing, Side::Mine);
                    assert_eq!((&own, &turned), (&count(&s), &count(&s.turned())));
                }
            }
        }
    }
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
                        (vec![0u8; compiled.terms()], vec![0u8; compiled.terms()]);
                    while game.outcome(&s).is_none() {
                        assert_eq!(model.raw(&game, &s).to_bits(), compiled.raw(&s).to_bits());
                        let moves = game.moves(&s);
                        compiled.counts(&s.turned(), &mut turned);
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
