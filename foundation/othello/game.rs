//! Frozen 8 by 8 Othello adapter. Bit zero is A1.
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
    pub const MOST: usize = 64;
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

const WEST: u64 = 0x0101010101010101;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Board(u64, u64);
fn step(x: u64, d: i32) -> u64 {
    let mask = match d {
        1 | 9 | -7 => !(WEST << 7),
        -1 | -9 | 7 => !WEST,
        _ => !0,
    };
    if d > 0 {
        (x & mask) << d
    } else {
        (x & mask) >> -d
    }
}
const DIR: [i32; 8] = [-9, -8, -7, -1, 1, 7, 8, 9];
impl Board {
    fn start() -> Self {
        Self((1 << 28) | (1 << 35), (1 << 27) | (1 << 36))
    }
    fn swap(self) -> Self {
        Self(self.1, self.0)
    }
    fn legal(self) -> u64 {
        let mut out = 0;
        for d in DIR {
            let mut line = step(self.0, d) & self.1;
            for _ in 0..5 {
                line |= step(line, d) & self.1;
            }
            out |= step(line, d);
        }
        out & !(self.0 | self.1)
    }
    fn play(self, b: u64) -> Self {
        assert!(b.count_ones() == 1 && b & (self.0 | self.1) == 0);
        let mut captures = 0;
        for d in DIR {
            let mut p = step(b, d);
            let mut taken = 0;
            while p & self.1 != 0 {
                taken |= p;
                p = step(p, d);
            }
            if p & self.0 != 0 {
                captures |= taken
            }
        }
        assert_ne!(captures, 0);
        Self(self.1 ^ captures, self.0 | b | captures)
    }
    fn result(self) -> Option<i32> {
        (self.legal() == 0 && self.swap().legal() == 0)
            .then(|| (self.0.count_ones() as i32 - self.1.count_ones() as i32).signum())
    }
}
fn bits(mut v: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if v == 0 {
            return None;
        }
        let b = v.isolate_lowest_one();
        v ^= b;
        Some(b)
    })
}
// Replaces only the engine-facing Game implementation in the temporary crate.
impl Game {
    pub fn stride(&self) -> usize {
        8
    }
    pub fn bit(&self, x: usize, y: usize) -> u64 {
        1 << (8 * y + x)
    }
    pub fn cells(&self) -> usize {
        64
    }
    pub fn start(&self) -> State {
        let Board(mine, theirs) = Board::start();
        State { mine, theirs }
    }
    pub fn ply(&self, s: &State) -> u32 {
        (s.mine | s.theirs).count_ones() - 4
    }
    pub fn content(&self, s: &State, x: i32, y: i32) -> u8 {
        if !(0..8).contains(&x) || !(0..8).contains(&y) {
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
    pub fn moves(&self, s: &State) -> Moves {
        let board = Board(s.mine, s.theirs);
        let mut out = Moves {
            n: 0,
            m: [0; Moves::MOST],
        };
        for b in bits(board.legal()) {
            out.m[out.n as usize] = b.trailing_zeros() as u8;
            out.n += 1
        }
        if out.n == 0 && board.swap().legal() != 0 {
            out.m[0] = 64;
            out.n = 1
        }
        out
    }
    pub fn landing(&self, _: &State, a: u8) -> u64 {
        assert!(a < 64);
        1 << a
    }
    pub fn play(&self, s: &State, a: u8) -> State {
        let old = Board(s.mine, s.theirs);
        let Board(mine, theirs) = if a == 64 {
            assert!(old.legal() == 0 && old.swap().legal() != 0);
            old.swap()
        } else {
            old.play(1 << a)
        };
        State { mine, theirs }
    }
    pub fn outcome(&self, s: &State) -> Option<f64> {
        Board(s.mine, s.theirs).result().map(f64::from)
    }
}
pub const ENV: Game = Game {
    name: "othello",
    w: 8,
    h: 8,
    k: 0,
    gravity: false,
};
