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
