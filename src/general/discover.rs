//! What never happens. A set of cells that one player never holds while a game
//! goes on, though every smaller part of it is often held, is worth a name.
//! The learner is not told why it never happens. It sees boards of unfinished
//! games only, and assumes that a shape means the same wherever it lies.
use super::{Cell, Rules};
use crate::rng::Rng;
use std::collections::BTreeSet;

/// Offsets (dy, dx) from the lowest row and the leftmost column.
pub type Shape = Vec<(u8, u8)>;

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub games: usize,
    /// Greatest number of cells, and the widest and highest box around them.
    pub cells: usize,
    pub span: usize,
    /// How often each part with one cell less must have been held.
    pub evidence: u32,
}
impl Default for Cfg {
    fn default() -> Cfg {
        Cfg {
            games: 1024,
            cells: 4,
            span: 4,
            evidence: 50,
        }
    }
}

/// The last unfinished board of random games.
pub fn boards<R: Rules>(g: &R, games: usize, seed: u64) -> Vec<Vec<u8>> {
    let mut moves = vec![];
    let game = |i| {
        let (mut s, mut rng) = (g.start(), Rng::of(seed, 11, i as u64));
        loop {
            g.moves(&s, &mut moves);
            let next = g.play(&s, moves[rng.below(moves.len())]);
            if g.outcome(&next).is_some() {
                let mut out = vec![0; g.cells()];
                g.look(&s, &mut out);
                return out;
            }
            s = next;
        }
    };
    (0..games).map(game).collect()
}

/// Which boards have one player on a cell, one bit for each board and player.
struct Held {
    words: usize,
    at: Vec<Vec<u64>>,
}
impl Held {
    fn new(boards: &[Vec<u8>]) -> Held {
        let words = (2 * boards.len()).div_ceil(64);
        let mut at = vec![vec![0; words]; boards[0].len()];
        for (i, b) in boards.iter().enumerate() {
            for (cell, &c) in b.iter().enumerate().filter(|x| *x.1 != 0) {
                // Mine and theirs take turns in `Rules::contents`.
                let j = 2 * i + (c as usize + 1) % 2;
                at[cell][j / 64] |= 1 << (j % 64);
            }
        }
        Held { words, at }
    }
    fn count(&self, cells: &[Cell]) -> u32 {
        (0..self.words)
            .map(|w| {
                let all = cells.iter().fold(!0, |b, &c| b & self.at[c as usize][w]);
                all.count_ones()
            })
            .sum()
    }
}

/// Every set of cells that a shape or one of its images covers on the board.
pub fn placements<R: Rules>(g: &R, shape: &Shape) -> Vec<Vec<Cell>> {
    let (w, h) = g.size();
    let high = shape.iter().map(|c| c.0 as usize).max().unwrap_or(0);
    let wide = shape.iter().map(|c| c.1 as usize).max().unwrap_or(0);
    let mut out = BTreeSet::new();
    for map in g.symmetries() {
        for y in 0..h.saturating_sub(high) {
            for x in 0..w.saturating_sub(wide) {
                let at = |c: &(u8, u8)| map[(y + c.0 as usize) * w + x + c.1 as usize];
                let mut cells: Vec<Cell> = shape.iter().map(at).collect();
                cells.sort();
                out.insert(cells);
            }
        }
    }
    out.into_iter().collect()
}

/// The shapes that are never held, smallest first. A shape that contains
/// another one is left out, and of images only the first is kept.
pub fn never<R: Rules>(g: &R, boards: &[Vec<u8>], cfg: &Cfg) -> Vec<Shape> {
    let held = Held::new(boards);
    let (w, h) = g.size();
    let mut out: Vec<Shape> = vec![];
    let mut known: BTreeSet<Vec<Cell>> = BTreeSet::new();
    for k in 1..=cfg.cells {
        let mut shape = vec![];
        let span = (cfg.span.min(w), cfg.span.min(h));
        each(k, 0, span, &mut shape, &mut |shape| {
            let base: Vec<Cell> = (shape.iter())
                .map(|c| (c.0 as usize * w + c.1 as usize) as Cell)
                .collect();
            if known.contains(&base) {
                return;
            }
            let all = placements(g, shape);
            if all.iter().any(|cells| held.count(cells) > 0) {
                return;
            }
            let without = |i: usize| -> u32 {
                let part = |cells: &Vec<Cell>| {
                    let mut c = cells.clone();
                    c.remove(i);
                    held.count(&c)
                };
                all.iter().map(part).sum()
            };
            if (0..k).all(|i| without(i) >= cfg.evidence) {
                known.extend(all);
                out.push(shape.clone());
            }
        });
    }
    out
}
/// Every set of k cells in a box that touches its lowest row and left column.
fn each(
    k: usize,
    from: usize,
    span: (usize, usize),
    shape: &mut Shape,
    visit: &mut impl FnMut(&Shape),
) {
    if shape.len() == k {
        if shape.iter().any(|c| c.0 == 0) && shape.iter().any(|c| c.1 == 0) {
            visit(shape);
        }
        return;
    }
    for i in from..span.0 * span.1 {
        shape.push(((i / span.0) as u8, (i % span.0) as u8));
        each(k, i + 1, span, shape, visit);
        shape.pop();
    }
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::*;
    use crate::game::{C4, TTT};

    fn found<R: Rules>(g: &R, seed: u64) -> Vec<Shape> {
        let cfg = Cfg::default();
        never(g, &boards(g, cfg.games, seed), &cfg)
    }
    /// Nobody tells it that lines matter, or that four does.
    #[test]
    fn it_finds_what_ends_connect_four() {
        let across = vec![(0, 0), (0, 1), (0, 2), (0, 3)];
        let slant = vec![(0, 0), (1, 1), (2, 2), (3, 3)];
        let up = vec![(0, 0), (1, 0), (2, 0), (3, 0)];
        for seed in 1..4 {
            let all = found(&C4, seed);
            assert_eq!(all, [across.clone(), up.clone(), slant.clone()]);
            assert_eq!(
                all.iter().map(|s| placements(&C4, s).len()).sum::<usize>(),
                69
            );
        }
    }
    /// The lines come first. On so small a board some sets of four are never
    /// held either: the other player would have had to have a line.
    #[test]
    fn it_finds_the_lines_of_tic_tac_toe() {
        let all = found(&TTT, 1);
        assert_eq!(
            all[..2],
            [vec![(0, 0), (0, 1), (0, 2)], vec![(0, 0), (1, 1), (2, 2)]]
        );
        assert!(all[2..].iter().all(|s| s.len() == 4));
        let cells: usize = all[..2].iter().map(|s| placements(&TTT, s).len()).sum();
        assert_eq!(cells, 8);
    }
    /// Othello does not end with a shape.
    #[test]
    fn it_finds_nothing_in_othello() {
        assert_eq!(found(&Othello, 1), Vec::<Shape>::new());
    }
}
