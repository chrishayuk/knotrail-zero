//! Rules. A game here is "k in a row on a w by h board", with or without
//! gravity: tic-tac-toe is (3, 3, 3, no) and Connect Four is (7, 6, 4, yes).
//! This file is all that a game gives the learner: legal moves, transitions,
//! the outcome, and what is on each cell.
//!
//! A state is always seen by the player to move: `mine` and `theirs`.
//! Cell (x, y) is bit y * (w + 1) + x, so a spare column parts the rows and no
//! line wraps around an edge. With gravity, y = 0 is the bottom row.

pub const EMPTY: u8 = 1;
pub const MINE: u8 = 2;
pub const THEIRS: u8 = 4;
pub const OFF: u8 = 8;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default, PartialOrd, Ord)]
pub struct State {
    pub mine: u64,
    pub theirs: u64,
}

impl State {
    /// The same stones with the sides exchanged.
    #[inline]
    pub fn turned(&self) -> State {
        State {
            mine: self.theirs,
            theirs: self.mine,
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Moves {
    pub n: u8,
    pub m: [u8; Moves::MOST],
}
impl Moves {
    /// No game here has more moves than this at once.
    pub const MOST: usize = 15;
    pub fn as_slice(&self) -> &[u8] {
        &self.m[..self.n as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Game {
    pub name: &'static str,
    pub w: usize,
    pub h: usize,
    pub k: usize,
    pub gravity: bool,
}

pub const TTT: Game = Game {
    name: "tic-tac-toe",
    w: 3,
    h: 3,
    k: 3,
    gravity: false,
};
pub const C4: Game = Game {
    name: "connect-four",
    w: 7,
    h: 6,
    k: 4,
    gravity: true,
};

impl Game {
    pub fn by_name(name: &str) -> Option<Game> {
        [TTT, C4].into_iter().find(|g| g.name == name)
    }
    #[inline]
    pub fn stride(&self) -> usize {
        self.w + 1
    }
    #[inline]
    pub fn bit(&self, x: usize, y: usize) -> u64 {
        1u64 << (y * (self.w + 1) + x)
    }
    pub fn cells(&self) -> usize {
        self.w * self.h
    }
    pub fn start(&self) -> State {
        State::default()
    }
    /// Stones on the board.
    pub fn ply(&self, s: &State) -> u32 {
        (s.mine | s.theirs).count_ones()
    }
    /// EMPTY, MINE or THEIRS for a cell of the board, OFF outside it.
    pub fn content(&self, s: &State, x: i32, y: i32) -> u8 {
        if x < 0 || y < 0 || x >= self.w as i32 || y >= self.h as i32 {
            return OFF;
        }
        let b = self.bit(x as usize, y as usize);
        if s.mine & b != 0 {
            MINE
        } else if s.theirs & b != 0 {
            THEIRS
        } else {
            EMPTY
        }
    }
    /// Legal moves. With gravity a move is a column, otherwise y * w + x.
    #[inline]
    pub fn moves(&self, s: &State) -> Moves {
        let occ = s.mine | s.theirs;
        let mut out = Moves {
            n: 0,
            m: [0; Moves::MOST],
        };
        if self.gravity {
            let top = (self.h - 1) * (self.w + 1);
            for x in 0..self.w {
                if occ & (1u64 << (top + x)) == 0 {
                    out.m[out.n as usize] = x as u8;
                    out.n += 1;
                }
            }
        } else {
            for y in 0..self.h {
                for x in 0..self.w {
                    if occ & self.bit(x, y) == 0 {
                        out.m[out.n as usize] = (y * self.w + x) as u8;
                        out.n += 1;
                    }
                }
            }
        }
        out
    }
    /// The bit that a move fills.
    #[inline]
    pub fn landing(&self, s: &State, mv: u8) -> u64 {
        if self.gravity {
            let occ = s.mine | s.theirs;
            let mut b = 1u64 << mv;
            while occ & b != 0 {
                b <<= self.w + 1;
            }
            b
        } else {
            let (x, y) = (mv as usize % self.w, mv as usize / self.w);
            self.bit(x, y)
        }
    }
    /// The state after a move, seen by the other player.
    #[inline]
    pub fn play(&self, s: &State, mv: u8) -> State {
        State {
            mine: s.theirs,
            theirs: s.mine | self.landing(s, mv),
        }
    }
    #[inline]
    pub fn has_line(&self, b: u64) -> bool {
        let st = self.w + 1;
        for d in [1, st, st + 1, st - 1] {
            let mut m = b;
            for _ in 1..self.k {
                m &= m >> d;
            }
            if m != 0 {
                return true;
            }
        }
        false
    }
    /// None while the game goes on. Otherwise the result for the player to
    /// move: -1 if the other player has just made a line, 0 for a full board.
    #[inline]
    pub fn outcome(&self, s: &State) -> Option<f64> {
        if self.has_line(s.theirs) {
            Some(-1.0)
        } else if (s.mine | s.theirs).count_ones() as usize == self.w * self.h {
            Some(0.0)
        } else {
            None
        }
    }
    /// The board as text, X for the player to move.
    pub fn show(&self, s: &State) -> String {
        let mut out = String::new();
        for y in (0..self.h).rev() {
            for x in 0..self.w {
                out.push(match self.content(s, x as i32, y as i32) {
                    MINE => 'X',
                    THEIRS => 'O',
                    _ => '.',
                });
            }
            out.push('\n');
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashSet;

    fn positions_by_ply(g: &Game, plies: usize) -> Vec<usize> {
        // Distinct boards, with who is to move known from the ply.
        let mut layer: HashSet<State> = [g.start()].into_iter().collect();
        let mut out = vec![1];
        for _ in 0..plies {
            let mut next = HashSet::new();
            for s in &layer {
                if g.outcome(s).is_some() {
                    continue;
                }
                for &m in g.moves(s).as_slice() {
                    next.insert(g.play(s, m));
                }
            }
            out.push(next.len());
            layer = next;
        }
        out
    }
    #[test]
    fn tic_tac_toe_has_5478_positions() {
        let n = positions_by_ply(&TTT, 9);
        assert_eq!(n, vec![1, 9, 72, 252, 756, 1260, 1520, 1140, 390, 78]);
        assert_eq!(n.iter().sum::<usize>(), 5478);
    }
    #[test]
    fn connect_four_positions_match_the_known_counts() {
        // OEIS A212693.
        assert_eq!(
            positions_by_ply(&C4, 8),
            vec![1, 7, 49, 238, 1120, 4263, 16422, 54859, 184275]
        );
    }
    #[test]
    fn tic_tac_toe_has_255168_games() {
        fn games(g: &Game, s: &State) -> u64 {
            if g.outcome(s).is_some() {
                return 1;
            }
            g.moves(s)
                .as_slice()
                .iter()
                .map(|&m| games(g, &g.play(s, m)))
                .sum()
        }
        assert_eq!(games(&TTT, &TTT.start()), 255_168);
    }
}
