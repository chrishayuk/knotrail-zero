//! Standalone alpha-beta opponent. Convert once from the host's row-major
//! board. This engine uses seven bits per column and no Zero evaluation.
use super::*;
const ORDER: [u8; 7] = [3, 2, 4, 1, 5, 0, 6];
const WIN: i32 = 10_000;
#[derive(Clone, Copy, Default)]
struct Board {
    us: u64,
    them: u64,
}
fn four(b: u64) -> bool {
    [1, 6, 7, 8].into_iter().any(|d| {
        let y = b & (b >> d);
        y & (y >> (2 * d)) != 0
    })
}
impl Board {
    fn from(x: State) -> Self {
        let convert = |b: u64| {
            let mut q = 0;
            for col in 0..7 {
                for row in 0..6 {
                    if b & C4.bit(col, row) != 0 {
                        q |= 1 << (7 * col + row)
                    }
                }
            }
            q
        };
        Self {
            us: convert(x.mine),
            them: convert(x.theirs),
        }
    }
    fn play(self, m: u8) -> Option<Self> {
        let occupied = self.us | self.them;
        let landing = (occupied + (1u64 << (7 * m))) & (63u64 << (7 * m));
        (landing != 0).then_some(Self {
            us: self.them,
            them: self.us | landing,
        })
    }
    fn evaluate(self) -> i32 {
        // Number of open runs at the horizon, in either direction.
        let potential = |b: u64, opp: u64| {
            let mut score = 0;
            for step in [1, 6, 7, 8] {
                let empty = 0x0000_fdfb_f7ef_dfbf_u64 & !opp;
                let open = empty & (empty >> step) & (empty >> (2 * step)) & (empty >> (3 * step));
                let a = b;
                let c = b >> step;
                let d = b >> (2 * step);
                let e = b >> (3 * step);
                let three = ((a & c) & (d | e)) | ((d & e) & (a | c));
                let two = (a & c) | (d & e) | ((a | c) & (d | e));
                score += (open & (a | c | d | e)).count_ones()
                    + 4 * (open & two).count_ones()
                    + 32 * (open & three).count_ones();
            }
            score as i32
        };
        potential(self.us, self.them) - potential(self.them, self.us)
    }
    fn search(self, depth: u32, mut alpha: i32, beta: i32) -> i32 {
        if four(self.them) {
            return -WIN;
        }
        if (self.us | self.them).count_ones() == 42 {
            return 0;
        }
        if depth == 0 {
            return self.evaluate();
        }
        for m in ORDER {
            if let Some(child) = self.play(m) {
                let v = -child.search(depth - 1, -beta, -alpha);
                alpha = alpha.max(v);
                if alpha >= beta {
                    break;
                }
            }
        }
        alpha
    }
}
pub(super) fn choose(x: State) -> u8 {
    let b = Board::from(x);
    let mut best = (-WIN - 1, 0);
    for m in ORDER {
        if let Some(child) = b.play(m) {
            let score = -child.search(5, -WIN - 1, -best.0);
            if score > best.0 {
                best = (score, m)
            }
            if score == WIN {
                break;
            }
        }
    }
    best.1
}
pub(super) fn exact(x: State) -> i8 {
    let depth = 42 - C4.ply(&x);
    assert!(depth <= 14);
    Board::from(x).search(depth, -1, 1).signum() as i8
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn independent_transitions_match_game() {
        assert_eq!(
            (0..7).fold(0u64, |a, i| a | (63 << (7 * i))),
            0x0000_fdfb_f7ef_dfbf
        );
        let mut r = Rng::new(244041);
        for _ in 0..64 {
            let mut x = C4.start();
            while C4.outcome(&x).is_none() {
                let ms = C4.moves(&x);
                for m in 0..7 {
                    let child = Board::from(x).play(m);
                    assert_eq!(child.is_some(), ms.as_slice().contains(&m));
                    if let Some(q) = child {
                        let z = C4.play(&x, m);
                        let expect = Board::from(z);
                        assert_eq!((q.us, q.them), (expect.us, expect.them));
                        assert_eq!(four(q.them), C4.outcome(&z) == Some(-1.))
                    }
                }
                x = C4.play(&x, ms.as_slice()[r.below(ms.as_slice().len())])
            }
        }
    }
}
