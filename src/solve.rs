//! Ground truth. Small games are solved completely. Larger ones are solved
//! from late positions by alpha-beta with a table, to win, draw or loss.
//! This is a measuring instrument: the learner never sees it.
use crate::game::{Game, State};
use std::collections::HashMap;

/// The value of every position that can be reached, for the player to move.
pub fn solve_all(game: &Game) -> HashMap<State, i8> {
    fn go(game: &Game, s: State, table: &mut HashMap<State, i8>) -> i8 {
        if let Some(&v) = table.get(&s) {
            return v;
        }
        let v = match game.outcome(&s) {
            Some(v) => v as i8,
            None => game
                .moves(&s)
                .as_slice()
                .iter()
                .map(|&m| -go(game, game.play(&s, m), table))
                .max()
                .unwrap(),
        };
        table.insert(s, v);
        v
    }
    let mut table = HashMap::new();
    go(game, game.start(), &mut table);
    table
}

pub struct Solver {
    pub game: Game,
    table: HashMap<State, (i8, i8)>,
    pub nodes: u64,
    pub limit: u64,
    order: Vec<u8>,
}
impl Solver {
    pub fn new(game: Game, limit: u64) -> Self {
        // Columns from the middle outwards: only an ordering for speed.
        let mut order: Vec<u8> = (0..if game.gravity {
            game.w
        } else {
            game.w * game.h
        } as u8)
            .collect();
        let mid = (order.len() as i32 - 1) / 2;
        order.sort_by_key(|&m| (m as i32 - mid).abs());
        Solver {
            game,
            table: HashMap::new(),
            nodes: 0,
            limit,
            order,
        }
    }
    /// 1, 0 or -1 for the player to move, or None if the work limit ran out.
    pub fn solve(&mut self, s: &State) -> Option<i8> {
        self.nodes = 0;
        self.search(*s, -1, 1)
    }
    fn search(&mut self, s: State, mut alpha: i8, mut beta: i8) -> Option<i8> {
        if let Some(v) = self.game.outcome(&s) {
            return Some(v as i8);
        }
        self.nodes += 1;
        if self.nodes > self.limit {
            return None;
        }
        let (lo, hi) = self.table.get(&s).copied().unwrap_or((-1, 1));
        if lo == hi {
            return Some(lo);
        }
        alpha = alpha.max(lo);
        beta = beta.min(hi);
        if alpha >= beta {
            return Some(alpha);
        }
        let legal = self.game.moves(&s);
        let mut children = vec![];
        for &m in &self.order {
            if legal.as_slice().contains(&m) {
                let c = self.game.play(&s, m);
                if self.game.has_line(c.theirs) {
                    self.table.insert(s, (1, 1));
                    return Some(1);
                }
                children.push(c);
            }
        }
        let (first, mut best) = (alpha, -1i8);
        for c in children {
            let v = -self.search(c, -beta, -alpha)?;
            best = best.max(v);
            alpha = alpha.max(v);
            if alpha >= beta {
                break;
            }
        }
        let bounds = if best <= first && best < beta && best > -1 {
            (lo, best.min(hi))
        } else if best >= beta {
            (best.max(lo), hi)
        } else if best <= first {
            (lo, best.min(hi))
        } else {
            (best, best)
        };
        self.table.insert(s, bounds);
        Some(best)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::TTT;

    #[test]
    fn tic_tac_toe_is_a_draw_and_the_solver_agrees_everywhere() {
        let all = solve_all(&TTT);
        assert_eq!(all.len(), 5478);
        assert_eq!(all[&TTT.start()], 0);
        let mut solver = Solver::new(TTT, u64::MAX);
        for (s, v) in &all {
            assert_eq!(solver.solve(s), Some(*v));
        }
    }
}
