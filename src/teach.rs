//! The learner of the move policy. Its teacher is the search: where the search
//! looked most, the policy should look first. It revises weights by gradient
//! steps on the cross entropy, and structure by growing a template one cell
//! at a time where that explains most of the error that is left. As with the
//! evaluation, held-out games decide what stays.
pub mod compose;
pub mod sets;
use crate::game::{Game, State, EMPTY, MINE, OFF, THEIRS};
use crate::model::{Pred, Template, Term};
use crate::policy::{cell_of, softmax, Policy};
use crate::rng::Rng;
use std::collections::HashSet;

/// A position and the share of the visits that each move got, in the order of
/// `Game::moves`.
#[derive(Clone, Debug)]
pub struct Lesson {
    pub s: State,
    pub share: Vec<f64>,
}

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    /// How far from the move a cell may be.
    pub reach: i32,
    /// Greatest number of cells of a template.
    pub cells: usize,
    /// Rounds of growth, and templates added in each.
    pub rounds: usize,
    pub grow: usize,
    /// Passes over the lessons when fitting, positions in one step, step size.
    pub passes: usize,
    pub batch: usize,
    pub rate: f64,
    /// Pull of every weight towards nothing.
    pub decay: f64,
    /// A round must lower the held-out cross entropy by this much.
    pub better: f64,
    /// Lessons used to score candidates.
    pub scored: usize,
    /// Parents kept from one level to the next, and children of one parent.
    pub beam: usize,
    pub children: usize,
    /// Each cell of a template multiplies its score by this.
    pub thrift: f64,
    pub threads: usize,
}
impl Cfg {
    pub fn new(threads: usize) -> Cfg {
        Cfg {
            reach: 3,
            cells: 5,
            rounds: 16,
            grow: 8,
            passes: 4,
            batch: 64,
            rate: 0.02,
            decay: 1e-5,
            better: 0.0005,
            scored: 12_000,
            beam: 24,
            children: 3,
            thrift: 0.97,
            threads,
        }
    }
}
/// Adam's usual constants.
const BETA_1: f64 = 0.9;
const BETA_2: f64 = 0.999;
const TINY: f64 = 1e-8;
/// Under this much variance for each lesson a feature says nothing.
const LEAST_VARIANCE: f64 = 1e-5;
/// Two templates that fit the same moves in this share of the cases where
/// either fits say the same.
const ALIKE: f64 = 0.9;
const CONTENTS: [u8; 4] = [EMPTY, MINE, THEIRS, OFF];

/// The moves of all lessons one after another, each with the terms that fit.
struct Fitting {
    /// Where the moves of each lesson begin, and the end of the last.
    starts: Vec<u32>,
    share: Vec<f64>,
    /// Where the fitting terms of each move begin, and the end of the last.
    begins: Vec<u32>,
    terms: Vec<u16>,
}
impl Fitting {
    fn new(game: &Game, policy: &Policy, lessons: &[Lesson], threads: usize) -> Fitting {
        // One policy for each term would be slow: weights of powers of two
        // are not needed either, the definition is quick enough here.
        let found = crate::par::map(lessons, threads, |_, l| {
            let moves = game.moves(&l.s);
            (moves.as_slice().iter())
                .map(|&m| {
                    let (x, y) = cell_of(game, game.landing(&l.s, m));
                    (policy.terms.iter().enumerate())
                        .filter(|(_, t)| crate::policy::fits(game, &t.template, &l.s, x, y))
                        .map(|(i, _)| i as u16)
                        .collect::<Vec<u16>>()
                })
                .collect::<Vec<_>>()
        });
        let mut out = Fitting {
            starts: vec![0],
            share: vec![],
            begins: vec![0],
            terms: vec![],
        };
        for (moves, l) in found.into_iter().zip(lessons) {
            for terms in moves {
                out.terms.extend(terms);
                out.begins.push(out.terms.len() as u32);
            }
            out.share.extend(&l.share);
            out.starts.push(out.share.len() as u32);
        }
        out
    }
    fn lessons(&self) -> usize {
        self.starts.len() - 1
    }
    fn moves(&self, lesson: usize) -> std::ops::Range<usize> {
        self.starts[lesson] as usize..self.starts[lesson + 1] as usize
    }
    fn terms(&self, mv: usize) -> &[u16] {
        &self.terms[self.begins[mv] as usize..self.begins[mv + 1] as usize]
    }
    fn chances(&self, weights: &[f64], lesson: usize, out: &mut Vec<f64>) {
        out.clear();
        for m in self.moves(lesson) {
            out.push(self.terms(m).iter().map(|&t| weights[t as usize]).sum());
        }
        softmax(out);
    }
    /// Mean cross entropy, above the least possible for these shares.
    fn loss(&self, weights: &[f64]) -> f64 {
        let (mut total, mut p) = (0.0, vec![]);
        for i in 0..self.lessons() {
            self.chances(weights, i, &mut p);
            for (m, p) in self.moves(i).zip(&p) {
                let share = self.share[m];
                if share > 0.0 {
                    total += share * (share / p).ln();
                }
            }
        }
        total / self.lessons().max(1) as f64
    }
}

fn weights(policy: &Policy) -> Vec<f64> {
    policy.terms.iter().map(|t| t.weight).collect()
}

/// How far the policy is from the shares of the search, and how often its
/// first move is the search's first move.
pub fn judge(game: &Game, policy: &Policy, lessons: &[Lesson], threads: usize) -> (f64, f64) {
    let f = Fitting::new(game, policy, lessons, threads);
    let w = weights(policy);
    let (mut hits, mut p) = (0, vec![]);
    for i in 0..f.lessons() {
        f.chances(&w, i, &mut p);
        hits += (first(&p) == first(&f.share[f.moves(i)])) as usize;
    }
    (f.loss(&w), hits as f64 / f.lessons().max(1) as f64)
}
/// The place of the greatest number, the first of equals.
pub fn first(x: &[f64]) -> usize {
    (0..x.len()).fold(0, |best, i| if x[i] > x[best] { i } else { best })
}

/// Refit a fixed vocabulary, without growing or dropping terms.
pub fn fit(game: &Game, policy: &mut Policy, lessons: &[Lesson], cfg: &Cfg, seed: u64) {
    let f = Fitting::new(game, policy, lessons, cfg.threads);
    let mut w = weights(policy);
    optimize(&f, &mut w, cfg, seed);
    for (t, w) in policy.terms.iter_mut().zip(w) {
        t.weight = w;
    }
}

fn optimize(f: &Fitting, w: &mut [f64], cfg: &Cfg, seed: u64) {
    optimize_masked(f, w, cfg, seed, &[])
}
/// Keep a selected subset fixed throughout fitting. Their scores enter
/// the softmax, so the other terms can compensate during the update.
pub fn fit_except(
    game: &Game,
    policy: &mut Policy,
    ls: &[Lesson],
    cfg: &Cfg,
    seed: u64,
    frozen: &[bool],
) {
    assert_eq!(policy.terms.len(), frozen.len());
    let f = Fitting::new(game, policy, ls, cfg.threads);
    let mut w = weights(policy);
    optimize_masked(&f, &mut w, cfg, seed, frozen);
    for (t, a) in policy.terms.iter_mut().zip(w) {
        t.weight = a
    }
}
fn optimize_masked(f: &Fitting, w: &mut [f64], cfg: &Cfg, seed: u64, frozen: &[bool]) {
    let n = w.len();
    let (mut m, mut v, mut grad) = (vec![0.0; n], vec![0.0; n], vec![0.0; n]);
    let mut order: Vec<u32> = (0..f.lessons() as u32).collect();
    let mut rng = Rng::new(seed);
    let (mut step, mut p) = (0, vec![]);
    for pass in 0..cfg.passes {
        for i in (1..order.len()).rev() {
            order.swap(i, rng.below(i + 1));
        }
        let rate = cfg.rate * (1.0 - pass as f64 / cfg.passes as f64);
        for batch in order.chunks(cfg.batch) {
            grad.fill(0.0);
            for &i in batch {
                f.chances(w, i as usize, &mut p);
                for (mv, p) in f.moves(i as usize).zip(&p) {
                    let d = p - f.share[mv];
                    for &t in f.terms(mv) {
                        grad[t as usize] += d;
                    }
                }
            }
            step += 1;
            let (c1, c2) = (1.0 - BETA_1.powi(step), 1.0 - BETA_2.powi(step));
            for k in 0..n {
                if frozen.get(k) == Some(&true) {
                    continue;
                }
                let g = grad[k] / batch.len() as f64 + cfg.decay * w[k];
                m[k] = BETA_1 * m[k] + (1.0 - BETA_1) * g;
                v[k] = BETA_2 * v[k] + (1.0 - BETA_2) * g * g;
                w[k] -= rate * (m[k] / c1) / ((v[k] / c2).sqrt() + TINY);
            }
        }
    }
}

/// What a lesson asks for that the policy does not yet give.
struct Open {
    s: State,
    /// For each move its cell, its chance now, and what is missing.
    moves: Vec<(i32, i32, f64, f64)>,
}

#[derive(Clone, Debug)]
struct Candidate {
    template: Template,
    gain: f64,
}

/// Score every way to add one cell to a parent. The gain is what one Newton
/// step on the weight of the new template would take off the cross entropy.
fn grow_one(game: &Game, parent: &Template, open: &[Open], cfg: &Cfg) -> Vec<Candidate> {
    let mut offsets = vec![];
    for dy in -cfg.reach..=cfg.reach {
        for dx in -cfg.reach..=cfg.reach {
            let taken = (parent.preds.iter()).any(|p| (p.dy as i32, p.dx as i32) == (dy, dx));
            if (dy, dx) != (0, 0) && !taken {
                offsets.push((dy, dx));
            }
        }
    }
    // For each offset and content: what is missing, the chance, and over the
    // lessons the product of the chances of two contents.
    let mut miss = vec![[0.0f64; 4]; offsets.len()];
    let mut chance = vec![[0.0f64; 4]; offsets.len()];
    let mut both = vec![[[0.0f64; 4]; 4]; offsets.len()];
    let mut here = vec![[0.0f64; 4]; offsets.len()];
    for o in open {
        let mut any = false;
        for &(x, y, p, r) in &o.moves {
            if !crate::policy::fits(game, parent, &o.s, x, y) {
                continue;
            }
            any = true;
            for (k, &(dy, dx)) in offsets.iter().enumerate() {
                let c = game.content(&o.s, x + dx, y + dy).trailing_zeros() as usize;
                miss[k][c] += r;
                chance[k][c] += p;
                here[k][c] += p;
            }
        }
        if any {
            for (here, both) in here.iter_mut().zip(&mut both) {
                for a in 0..4 {
                    for b in 0..4 {
                        both[a][b] += here[a] * here[b];
                    }
                }
                *here = [0.0; 4];
            }
        }
    }
    let n = open.len() as f64;
    let every = CONTENTS.iter().fold(0, |a, b| a | b);
    let mut out = vec![];
    for (k, &(dy, dx)) in offsets.iter().enumerate() {
        let mut best: Option<(u8, f64)> = None;
        for mask in 1..every {
            let has = |c: usize| mask & (1 << c) != 0;
            let (mut g, mut var) = (0.0, 0.0);
            for a in (0..4).filter(|&a| has(a)) {
                g += miss[k][a];
                var += chance[k][a];
                for b in (0..4).filter(|&b| has(b)) {
                    var -= both[k][a][b];
                }
            }
            if var > LEAST_VARIANCE * n {
                let gain = g * g / (2.0 * var * n);
                if best.is_none_or(|b| gain > b.1) {
                    best = Some((mask, gain));
                }
            }
        }
        if let Some((mask, gain)) = best {
            let mut preds = parent.preds.clone();
            preds.push(Pred {
                dy: dy as i8,
                dx: dx as i8,
                mask,
            });
            // Not moved to (0, 0): the origin is the cell of the move.
            preds.sort();
            out.push(Candidate {
                template: Template { preds },
                gain,
            });
        }
    }
    rank(&mut out, 1.0);
    out
}
/// The best first. A larger template has to earn its cells.
fn rank(list: &mut [Candidate], thrift: f64) {
    let score = |c: &Candidate| c.gain * thrift.powi(c.template.preds.len() as i32);
    list.sort_by(|a, b| (score(b).total_cmp(&score(a))).then_with(|| a.template.cmp(&b.template)));
}

fn induce(game: &Game, policy: &Policy, lessons: &[Lesson], cfg: &Cfg) -> Vec<Template> {
    let lessons = &lessons[..lessons.len().min(cfg.scored)];
    let f = Fitting::new(game, policy, lessons, cfg.threads);
    let (w, mut p) = (weights(policy), vec![]);
    let mut open = vec![];
    for (i, l) in lessons.iter().enumerate() {
        f.chances(&w, i, &mut p);
        let moves = (game.moves(&l.s).as_slice().iter().zip(&p).zip(&l.share))
            .map(|((&m, &p), &share)| {
                let (x, y) = cell_of(game, game.landing(&l.s, m));
                (x, y, p, share - p)
            })
            .collect();
        open.push(Open { s: l.s, moves });
    }
    let mut seen: HashSet<Template> = policy.terms.iter().map(|t| t.template.clone()).collect();
    let mut parents = vec![Template::default()];
    parents.extend(seen.iter().filter(|t| t.preds.len() < cfg.cells).cloned());
    parents.sort();
    let mut all: Vec<Candidate> = vec![];
    for _ in 0..cfg.cells {
        let grown = crate::par::map(&parents, cfg.threads, |_, t| grow_one(game, t, &open, cfg));
        let mut next: Vec<Candidate> = vec![];
        for list in grown {
            let mut taken = 0;
            for c in list {
                if seen.insert(c.template.clone()) {
                    if taken < cfg.children && c.template.preds.len() < cfg.cells {
                        next.push(c.clone());
                        taken += 1;
                    }
                    all.push(c);
                }
            }
        }
        rank(&mut next, 1.0);
        next.truncate(cfg.beam);
        parents = next.into_iter().map(|c| c.template).collect();
    }
    rank(&mut all, cfg.thrift);
    // Leave out what fits the same moves as one already chosen.
    let fits = |t: &Template| -> Vec<bool> {
        (open.iter())
            .flat_map(|o| o.moves.iter().map(|m| (&o.s, m.0, m.1)))
            .map(|(s, x, y)| crate::policy::fits(game, t, s, x, y))
            .collect()
    };
    let mut chosen: Vec<(Template, Vec<bool>)> = vec![];
    for c in all {
        if chosen.len() == cfg.grow {
            break;
        }
        let row = fits(&c.template);
        let alike = chosen.iter().any(|(_, other)| {
            let count = |f: fn(bool, bool) -> bool| {
                other.iter().zip(&row).filter(|(a, b)| f(**a, **b)).count() as f64
            };
            count(|a, b| a && b) > ALIKE * count(|a, b| a || b)
        });
        if !alike {
            chosen.push((c.template, row));
        }
    }
    chosen.into_iter().map(|c| c.0).collect()
}

#[derive(Clone, Debug, Default)]
pub struct Progress {
    pub terms: usize,
    /// Cross entropy above the least possible, on held-out games.
    pub held_out: f64,
}

/// One ordinary growth and fit step, with no validation or gate.
pub fn grow_fixed(
    game: &Game,
    policy: &mut Policy,
    lessons: &[Lesson],
    cfg: &Cfg,
    generation: u32,
    seed: u64,
) {
    for template in induce(game, policy, lessons, cfg) {
        policy.terms.push(Term {
            template,
            weight: 0.,
            born: generation,
        });
    }
    fit(game, policy, lessons, cfg, seed);
}

/// One revision: fit the weights to the new lessons, then grow in rounds for
/// as long as held-out games agree.
pub fn revise(
    game: &Game,
    policy: &Policy,
    lessons: &[Lesson],
    held_out: &[Lesson],
    cfg: &Cfg,
    generation: u32,
    seed: u64,
) -> (Policy, Vec<Progress>) {
    let mut current = policy.clone();
    fit(game, &mut current, lessons, cfg, seed);
    let mut best = judge(game, &current, held_out, cfg.threads).0;
    let mut progress = vec![Progress {
        terms: current.terms.len(),
        held_out: best,
    }];
    for round in 0..cfg.rounds {
        let mut trial = current.clone();
        grow_fixed(
            game,
            &mut trial,
            lessons,
            cfg,
            generation,
            seed + 1 + round as u64,
        );
        let after = judge(game, &trial, held_out, cfg.threads).0;
        if after > best - cfg.better {
            break;
        }
        (best, current) = (after, trial);
        progress.push(Progress {
            terms: current.terms.len(),
            held_out: best,
        });
    }
    (current, progress)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::TTT;

    /// A teacher that always prefers the move next to its own stone on the
    /// left. The learner has to find that out from shares alone.
    #[test]
    fn it_finds_the_rule_of_a_teacher() {
        let (mut lessons, mut rng) = (vec![], Rng::new(3));
        while lessons.len() < 600 {
            let mut s = TTT.start();
            for _ in 0..1 + rng.below(5) {
                let moves = TTT.moves(&s);
                s = TTT.play(&s, moves.m[rng.below(moves.n as usize)]);
                if TTT.outcome(&s).is_some() {
                    break;
                }
            }
            if TTT.outcome(&s).is_some() {
                continue;
            }
            let mut share: Vec<f64> = (TTT.moves(&s).as_slice().iter())
                .map(|&m| {
                    let (x, y) = cell_of(&TTT, TTT.landing(&s, m));
                    if TTT.content(&s, x - 1, y) == MINE {
                        9.0
                    } else {
                        1.0
                    }
                })
                .collect();
            let total: f64 = share.iter().sum();
            share.iter_mut().for_each(|x| *x /= total);
            lessons.push(Lesson { s, share });
        }
        let (held_out, train) = lessons.split_at(100);
        let cfg = Cfg {
            grow: 2,
            rounds: 3,
            passes: 20,
            ..Cfg::new(2)
        };
        let before = judge(&TTT, &Policy::default(), held_out, 2).0;
        let (policy, _) = revise(&TTT, &Policy::default(), train, held_out, &cfg, 1, 1);
        let after = judge(&TTT, &policy, held_out, 2).0;
        assert!(after < before / 50.0, "{before} -> {after}");
        let wanted = Pred {
            dy: 0,
            dx: -1,
            mask: MINE,
        };
        assert!(policy.terms.iter().any(|t| t.template.preds == [wanted]));
    }
}
