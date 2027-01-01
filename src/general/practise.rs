//! Practice without search. A player plays games against earlier versions of
//! itself, each move drawn by its votes, and the votes of what led to a win
//! grow. The patterns stay as they are. Nothing but the result teaches here.
use super::grow::{self, Decided};
use super::mind::{Mind, Ready, View};
use super::{Cell, Rules};
use crate::par;
use crate::policy::softmax;
use crate::rng::Rng;
use std::collections::HashSet;

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub steps: usize,
    /// Games in one step, two from each opening with the sides exchanged.
    pub games: usize,
    pub rate: f64,
    /// Openings have from no random move up to so many.
    pub opening: usize,
    /// An opponent is added after so many steps.
    pub every: usize,
    /// New patterns are looked for from so many others each time, in so many
    /// games of practice. None, and only the votes change.
    pub parents: usize,
    pub look: usize,
    pub sure: f64,
    pub threads: usize,
}
impl Cfg {
    pub fn new(threads: usize) -> Cfg {
        Cfg {
            steps: 400,
            games: 2048,
            rate: 0.002,
            opening: 12,
            every: 40,
            parents: 0,
            look: 40_000,
            sure: 25.0,
            threads,
        }
    }
}
/// A decision of the learner: the board in an image, the cells of the moves, the
/// chances, and which move was drawn.
struct Choice {
    view: View,
    cells: Vec<Option<Cell>>,
    chance: Vec<f64>,
    drawn: usize,
}
fn decide<R: Rules>(g: &R, who: &Ready, s: &R::State, rng: &mut Rng) -> (u16, Choice) {
    let (mut moves, mut v, mut view) = (vec![], View::default(), View::default());
    g.moves(s, &mut moves);
    let image = rng.below(who.eye.images.len());
    who.eye.see(g, s, &mut v);
    who.eye.turn(&v, image, &mut view);
    let to = |&m: &u16| g.place(s, m).to.map(|c| who.eye.images[image][c as usize]);
    let cells: Vec<Option<Cell>> = moves.iter().map(to).collect();
    let mut chance: Vec<f64> = (cells.iter())
        .map(|c| c.map_or(0.0, |c| who.score(&view, c)))
        .collect();
    softmax(&mut chance);
    let (mut left, mut drawn) = (rng.unit(), chance.len() - 1);
    for (i, p) in chance.iter().enumerate() {
        left -= p;
        if left < 0.0 {
            drawn = i;
            break;
        }
    }
    let m = moves[drawn];
    (
        m,
        Choice {
            view,
            cells,
            chance,
            drawn,
        },
    )
}
/// One game: the decisions of the learner and its result, None if the game came
/// to a reserved position.
fn game<R: Rules>(
    g: &R,
    me: &Ready,
    other: &Ready,
    mut s: R::State,
    mut mine: bool,
    reserve: &HashSet<R::State>,
    rng: &mut Rng,
) -> Option<(Vec<Choice>, f64)> {
    let (mut all, mut left) = (vec![], 4 * g.cells());
    loop {
        if reserve.contains(&s) {
            return None;
        }
        if let Some(v) = g.outcome(&s) {
            return Some((all, if mine { v } else { -v }));
        }
        left -= 1;
        if left == 0 {
            return Some((all, 0.0));
        }
        let (m, choice) = decide(g, if mine { me } else { other }, &s, rng);
        if mine && choice.chance.len() > 1 {
            all.push(choice);
        }
        (s, mine) = (g.play(&s, m), !mine);
    }
}
fn opening<R: Rules>(g: &R, most: usize, rng: &mut Rng) -> R::State {
    let (mut s, mut moves) = (g.start(), vec![]);
    for _ in 0..rng.below(most + 1) {
        g.moves(&s, &mut moves);
        let next = g.play(&s, moves[rng.below(moves.len())]);
        if g.outcome(&next).is_some() {
            break;
        }
        s = next;
    }
    s
}
/// The decisions of many games, as evidence for new patterns.
fn evidence<R: Rules>(
    g: &R,
    me: &Ready,
    others: &[Ready],
    cfg: &Cfg,
    reserve: &HashSet<R::State>,
    seed: u64,
) -> Vec<Decided> {
    let ids: Vec<u64> = (0..cfg.look as u64).collect();
    par::map(&ids, cfg.threads, |_, &i| {
        let mut rng = Rng::of(seed, 52, i);
        let other = &others[rng.below(others.len())];
        let s = opening(g, cfg.opening, &mut rng);
        let Some((all, v)) = game(g, me, other, s, i % 2 == 0, reserve, &mut rng) else {
            return vec![];
        };
        all.into_iter()
            .map(|c| {
                let of = |(k, (cell, p)): (usize, (&Option<Cell>, &f64))| {
                    let more = v * ((k == c.drawn) as u8 as f64 - p);
                    cell.map(|cell| (cell, more as f32, (p * (1.0 - p)).max(1e-4) as f32))
                };
                let moves = c
                    .cells
                    .iter()
                    .zip(&c.chance)
                    .enumerate()
                    .filter_map(of)
                    .collect();
                Decided {
                    view: c.view,
                    moves,
                }
            })
            .collect::<Vec<_>>()
    })
    .into_iter()
    .flatten()
    .collect()
}
/// Into how many pieces the games of a step are split, whatever the threads.
const PARTS: usize = 32;

/// Practise, and tell after each new opponent: the step, the share of the points
/// against all opponents since the last, and the player.
pub fn practise<R: Rules>(
    g: &R,
    mind: &Mind,
    cfg: &Cfg,
    reserve: &HashSet<R::State>,
    seed: u64,
    mut tell: impl FnMut(usize, f64, &Mind),
) -> Mind {
    let mut me = Ready::new(g, mind);
    let (mut slope, mut power) = (vec![], vec![]);
    let mut others = vec![Ready::new(g, mind)];
    let (mut out, mut points) = (mind.clone(), (0.0, 0.0));
    let ids: Vec<u64> = (0..cfg.games as u64 / 2).collect();
    for step in 1..=cfg.steps {
        // By the number of a pattern, since the order changes with new ones.
        let n = out.patterns.len();
        slope.resize(n, 0f64);
        power.resize(n, 0f64);
        let parts: Vec<&[u64]> = ids.chunks(ids.len().div_ceil(PARTS)).collect();
        let found = par::map(&parts, cfg.threads, |_, part| {
            let (mut up, mut sum, mut count) = (vec![0f64; n], 0.0, 0.0);
            for &i in *part {
                let mut rng = Rng::of(seed * 100_000 + step as u64, 51, i);
                let other = &others[rng.below(others.len())];
                let s = opening(g, cfg.opening, &mut rng);
                let both = [true, false]
                    .map(|first| game(g, &me, other, s.clone(), first, reserve, &mut rng));
                let [Some(a), Some(b)] = both else { continue };
                sum += (a.1 + b.1) / 2.0;
                count += 1.0;
                for (all, v) in [a, b] {
                    for c in all {
                        for (k, (cell, p)) in c.cells.iter().zip(&c.chance).enumerate() {
                            let Some(cell) = cell else { continue };
                            let more = v * ((k == c.drawn) as u8 as f64 - p);
                            me.each(&c.view, *cell, |k| up[k] += more);
                        }
                    }
                }
            }
            (up, sum, count)
        });
        for f in &found {
            points = (points.0 + f.1, points.1 + f.2);
        }
        let (a, b) = (
            1.0 - 0.9f64.powi(step as i32),
            1.0 - 0.999f64.powi(step as i32),
        );
        let rate = cfg.rate * (1.0 - (step - 1) as f64 / cfg.steps as f64);
        for (k, &id) in me.order.iter().enumerate() {
            let (slope, power) = (&mut slope[id as usize], &mut power[id as usize]);
            let e = found.iter().map(|f| f.0[k]).sum::<f64>() / cfg.games as f64;
            *slope = 0.9 * *slope + 0.1 * e;
            *power = 0.999 * *power + 0.001 * e * e;
            me.weights[k] += rate * (*slope / a) / ((*power / b).sqrt() + 1e-8);
        }
        if step % cfg.every == 0 || step == cfg.steps {
            for (k, &id) in me.order.iter().enumerate() {
                out.patterns[id as usize].weight = me.weights[k];
            }
            tell(step, 0.5 + 0.5 * points.0 / f64::max(points.1, 1.0), &out);
            points = (0.0, 0.0);
            others.push(Ready::new(g, &out));
            // New patterns need time to get their votes.
            if cfg.parents > 0 && step * 5 <= cfg.steps * 4 {
                let seed = seed * 100_000 + step as u64;
                let all = evidence(g, &me, &others, cfg, reserve, seed);
                let how = grow::Cfg::new(cfg.threads);
                let new = grow::sprout(g, &out, all, cfg.parents, cfg.sure, &how, seed);
                out.patterns.extend(new);
                me = Ready::new(g, &out);
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::super::mind::{Ask, Pattern, CONTENT};
    use super::*;
    use crate::game::TTT;

    /// Patterns without votes, one for each answer about a cell nearby.
    fn blank<R: Rules>(g: &R) -> Mind {
        let mut mind = Mind::default();
        for layer in [CONTENT] {
            for (dy, dx) in Ready::new(g, &mind).eye.offsets() {
                for c in 0..=g.contents().len() {
                    mind.patterns.push(Pattern {
                        parent: None,
                        ask: Ask {
                            layer,
                            dy,
                            dx,
                            mask: 1 << c,
                        },
                        weight: 0.0,
                        born: 1,
                    });
                }
            }
        }
        mind
    }
    fn gets_better<R: Rules>(g: &R, opening: usize) {
        let first = blank(g);
        let cfg = |threads| Cfg {
            steps: 60,
            games: 256,
            rate: 0.02,
            opening,
            every: 20,
            parents: 30,
            look: 1000,
            sure: 25.0,
            threads,
        };
        let run = |t| practise(g, &first, &cfg(t), &HashSet::new(), 1, |_, _, _| ());
        let m = run(4);
        assert_eq!(m, run(2), "the threads must not matter");
        let (a, b) = (Ready::new(g, &m), Ready::new(g, &first));
        let (points, _) = super::super::play::duel(g, &a, &b, 200, 2, &HashSet::new(), 5, 4);
        assert!(points > 0.55, "{} {points}", g.name());
    }
    #[test]
    fn practice_alone_makes_a_player_better_in_two_games() {
        gets_better(&TTT, 2);
        gets_better(&Othello, 8);
    }
}
