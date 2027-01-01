//! The games so far.
use super::{Cell, Move, Place, Rules};
use crate::game::{Game, State};

const STONES: [&str; 3] = ["empty", "mine", "theirs"];

/// Where (x, y) goes, given the last column.
type Turn = fn(usize, usize, usize) -> (usize, usize);
/// The cell maps of a board, from functions of (x, y).
fn maps(w: usize, h: usize, all: &[Turn]) -> Vec<Vec<Cell>> {
    let cells = || (0..h).flat_map(move |y| (0..w).map(move |x| (x, y)));
    (all.iter())
        .map(|f| {
            (cells().map(|(x, y)| f(x, y, w - 1)))
                .map(|(x, y)| (y * w + x) as Cell)
                .collect()
        })
        .collect()
}
fn stones(s: &State, bit: impl Fn(usize) -> u64, out: &mut [u8]) {
    for (i, c) in out.iter_mut().enumerate() {
        let b = bit(i);
        *c = (s.mine & b != 0) as u8 + 2 * (s.theirs & b != 0) as u8;
    }
}

/// K in a row: the rules of `crate::game`.
impl Rules for Game {
    type State = State;
    fn name(&self) -> &str {
        self.name
    }
    fn size(&self) -> (usize, usize) {
        (self.w, self.h)
    }
    fn contents(&self) -> &[&str] {
        &STONES
    }
    fn start(&self) -> State {
        Game::start(self)
    }
    fn moves(&self, s: &State, out: &mut Vec<Move>) {
        out.clear();
        if Game::outcome(self, s).is_none() {
            out.extend(Game::moves(self, s).as_slice().iter().map(|&m| m as Move));
        }
    }
    fn play(&self, s: &State, m: Move) -> State {
        Game::play(self, s, m as u8)
    }
    fn outcome(&self, s: &State) -> Option<f64> {
        Game::outcome(self, s)
    }
    fn look(&self, s: &State, out: &mut [u8]) {
        stones(s, |i| self.bit(i % self.w, i / self.w), out);
    }
    fn place(&self, s: &State, m: Move) -> Place {
        let at = self.landing(s, m as u8).trailing_zeros() as usize;
        let cell = at / self.stride() * self.w + at % self.stride();
        Place {
            from: None,
            to: Some(cell as Cell),
        }
    }
    fn symmetries(&self) -> Vec<Vec<Cell>> {
        if self.gravity {
            maps(self.w, self.h, &[|x, y, _| (x, y), |x, y, e| (e - x, y)])
        } else {
            square(self.w)
        }
    }
}
/// The eight symmetries of a square.
fn square(w: usize) -> Vec<Vec<Cell>> {
    maps(
        w,
        w,
        &[
            |x, y, _| (x, y),
            |x, y, e| (e - x, y),
            |x, y, e| (x, e - y),
            |x, y, e| (e - x, e - y),
            |x, y, _| (y, x),
            |x, y, e| (e - y, x),
            |x, y, e| (y, e - x),
            |x, y, e| (e - y, e - x),
        ],
    )
}

/// Othello on 8 by 8. Bit 0 is A1, and `PASS` is the move of a player who has
/// no other.
#[derive(Clone, Copy, Debug)]
pub struct Othello;
pub const PASS: Move = 64;
const WEST: u64 = 0x0101_0101_0101_0101;
const WAYS: [i32; 8] = [-9, -8, -7, -1, 1, 7, 8, 9];

fn step(b: u64, d: i32) -> u64 {
    let b = match d {
        1 | 9 | -7 => b & !(WEST << 7),
        -1 | -9 | 7 => b & !WEST,
        _ => b,
    };
    if d > 0 {
        b << d
    } else {
        b >> -d
    }
}
fn legal(mine: u64, theirs: u64) -> u64 {
    let mut out = 0;
    for d in WAYS {
        let mut line = step(mine, d) & theirs;
        for _ in 0..5 {
            line |= step(line, d) & theirs;
        }
        out |= step(line, d);
    }
    out & !(mine | theirs)
}
fn taken(mine: u64, theirs: u64, at: u64) -> u64 {
    let mut out = 0;
    for d in WAYS {
        let (mut p, mut line) = (step(at, d), 0);
        while p & theirs != 0 {
            line |= p;
            p = step(p, d);
        }
        if p & mine != 0 {
            out |= line;
        }
    }
    out
}
impl Rules for Othello {
    type State = State;
    fn name(&self) -> &str {
        "othello"
    }
    fn size(&self) -> (usize, usize) {
        (8, 8)
    }
    fn contents(&self) -> &[&str] {
        &STONES
    }
    fn start(&self) -> State {
        State {
            mine: 1 << 28 | 1 << 35,
            theirs: 1 << 27 | 1 << 36,
        }
    }
    fn moves(&self, s: &State, out: &mut Vec<Move>) {
        out.clear();
        let mut all = legal(s.mine, s.theirs);
        if all == 0 && legal(s.theirs, s.mine) != 0 {
            out.push(PASS);
        }
        while all != 0 {
            out.push(all.trailing_zeros() as Move);
            all &= all - 1;
        }
    }
    fn play(&self, s: &State, m: Move) -> State {
        if m == PASS {
            return s.turned();
        }
        let flips = taken(s.mine, s.theirs, 1 << m);
        State {
            mine: s.theirs & !flips,
            theirs: s.mine | flips | 1 << m,
        }
    }
    fn outcome(&self, s: &State) -> Option<f64> {
        let over = legal(s.mine, s.theirs) == 0 && legal(s.theirs, s.mine) == 0;
        let lead = s.mine.count_ones() as i32 - s.theirs.count_ones() as i32;
        over.then(|| lead.signum() as f64)
    }
    fn waiting(&self, s: &State) -> Option<State> {
        Some(s.turned())
    }
    fn look(&self, s: &State, out: &mut [u8]) {
        stones(s, |i| 1 << i, out);
    }
    fn place(&self, _: &State, m: Move) -> Place {
        Place {
            from: None,
            to: (m != PASS).then_some(m),
        }
    }
    fn symmetries(&self) -> Vec<Vec<Cell>> {
        square(8)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, TTT};
    use crate::rng::Rng;

    fn paths<R: Rules>(g: &R, s: &R::State, depth: usize) -> u64 {
        if depth == 0 {
            return 1;
        }
        let mut moves = vec![];
        g.moves(s, &mut moves);
        (moves.iter())
            .map(|&m| paths(g, &g.play(s, m), depth - 1))
            .sum()
    }
    #[test]
    fn the_numbers_of_move_sequences_are_the_known_ones() {
        let count = |n| paths(&Othello, &Othello.start(), n);
        let known = [4, 12, 56, 244, 1396, 8200, 55092, 390216];
        assert_eq!([1, 2, 3, 4, 5, 6, 7, 8].map(count), known);
        assert_eq!(paths(&C4, &Game::start(&C4), 7), 823_536);
    }
    /// A symmetry turns the board and the legal moves alike.
    fn symmetric<R: Rules>(g: &R) {
        let (mut rng, mut moves) = (Rng::new(5), vec![]);
        for map in g.symmetries() {
            let mut seen = map.clone();
            seen.sort();
            assert!(seen.iter().enumerate().all(|(i, &c)| i == c as usize));
            // Play a game, and its image by the cells of the moves.
            let (mut a, mut b) = (g.start(), g.start());
            // An image may begin with the other diagonal of the start.
            let image = |s: &R::State| {
                let (mut from, mut to) = (vec![0; g.cells()], vec![0; g.cells()]);
                g.look(s, &mut from);
                (from.iter().zip(&map)).for_each(|(c, &at)| to[at as usize] = *c);
                to
            };
            let look = |s: &R::State| {
                let mut out = vec![0; g.cells()];
                g.look(s, &mut out);
                out
            };
            if image(&a) != look(&b) {
                continue;
            }
            while g.outcome(&a).is_none() {
                g.moves(&a, &mut moves);
                let m = moves[rng.below(moves.len())];
                let to = g.place(&a, m).to.map(|c| map[c as usize]);
                g.moves(&b, &mut moves);
                let other = moves.iter().find(|&&m| g.place(&b, m).to == to);
                (a, b) = (g.play(&a, m), g.play(&b, *other.unwrap()));
                assert_eq!(image(&a), look(&b));
            }
            assert_eq!(g.outcome(&a), g.outcome(&b));
        }
    }
    #[test]
    fn symmetries_keep_the_rules() {
        symmetric(&TTT);
        symmetric(&C4);
        symmetric(&Othello);
    }
}
