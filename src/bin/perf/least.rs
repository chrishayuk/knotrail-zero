//! The least possible work, counted in plain Rust without the engine.
use knotrail_zero::game::{Game, State};
use knotrail_zero::model::{Model, Placed};

/// What the least possible work is, counted without Knotrail.
pub struct Least {
    pub matches: Vec<(usize, Vec<Placed>)>,
    pub weights: Vec<f64>,
}
impl Least {
    pub fn new(game: &Game, model: &Model) -> Self {
        let matches = model
            .terms
            .iter()
            .enumerate()
            .flat_map(|(i, t)| t.template.placements(game).into_iter().map(move |p| (i, p)))
            .collect();
        Least {
            matches,
            weights: model.terms.iter().map(|t| t.weight).collect(),
        }
    }
    /// Cells that differ, and operations with an input whose value differs.
    pub fn between(&self, game: &Game, a: &State, b: &State) -> (u64, u64) {
        let at = |s: &State, p: &Placed| game.content(s, p.x as i32, p.y as i32);
        let mut cells = 0;
        for y in 0..game.h as i32 {
            for x in 0..game.w as i32 {
                cells += (game.content(a, x, y) != game.content(b, x, y)) as u64;
            }
        }
        let holds = |s: &State, m: &[Placed]| m.iter().all(|p| at(s, p) & p.mask != 0);
        let mut work = cells;
        let (mut touched, mut change) = (
            vec![false; self.weights.len()],
            vec![0i32; self.weights.len()],
        );
        for (term, m) in &self.matches {
            if m.iter().any(|p| at(a, p) != at(b, p)) {
                work += 1;
                let (x, y) = (holds(a, m), holds(b, m));
                touched[*term] |= x != y;
                change[*term] += y as i32 - x as i32;
            }
        }
        work += touched.iter().filter(|t| **t).count() as u64;
        work += change
            .iter()
            .zip(&self.weights)
            .any(|(c, w)| *c != 0 && *w != 0.0) as u64;
        (cells, work)
    }
}
