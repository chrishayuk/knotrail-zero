//! The learner. Its teacher is its own search: where that looked most, the
//! patterns should look first. In each round it takes patterns where much is
//! still unexplained and adds the question to them that explains most of it.
//! Lessons of other games decide what stays.
use super::mind::{Ask, Eye, Mind, Pattern, Ready, View};
use super::{Cell, Move, Rules};
use crate::par;
use crate::policy::softmax;
use crate::rng::Rng;
use std::collections::HashMap;

/// A position, its moves, and the share of the search that each of them got.
#[derive(Clone, Debug)]
pub struct Lesson<S> {
    pub s: S,
    pub moves: Vec<Move>,
    pub share: Vec<f32>,
}
#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub rounds: usize,
    /// Patterns that are extended in a round, and the most questions of one.
    pub parents: usize,
    pub depth: usize,
    /// New patterns of one parent in a round.
    pub children: usize,
    /// Lessons that a round looks at.
    pub sample: usize,
    /// The part of the best weight that a new pattern gets.
    pub rate: f64,
    /// Counts against weights that rest on little.
    pub caution: f64,
    /// Rounds between two looks at the other games.
    pub block: usize,
    /// How many blocks in a row may bring nothing before it stops.
    pub patience: usize,
    /// All votes are set again together after every block.
    pub tune: Option<Tune>,
    /// Whether a question can be about how full the shapes are.
    pub counts: bool,
    /// Whether a question can be about who can move to a cell, and its place.
    pub places: bool,
    pub threads: usize,
}
impl Cfg {
    pub fn new(threads: usize) -> Cfg {
        Cfg {
            rounds: 400,
            parents: 24,
            depth: 8,
            children: 2,
            sample: 20_000,
            rate: 0.7,
            caution: 3.0,
            block: 40,
            patience: 2,
            tune: Some(Tune::default()),
            counts: true,
            places: false,
            threads,
        }
    }
}
/// Lessons as the questions see them, each in an image drawn by lot.
struct Seen {
    views: Vec<View>,
    /// Where the moves of each lesson begin, and the end of the last.
    starts: Vec<u32>,
    lesson: Vec<u32>,
    cell: Vec<Cell>,
    share: Vec<f32>,
}
impl Seen {
    fn new<R: Rules>(
        g: &R,
        eye: &Eye,
        all: &[Lesson<R::State>],
        seed: u64,
        threads: usize,
    ) -> Seen {
        let seen = par::map(all, threads, |i, l| {
            let image = Rng::of(seed, 21, i as u64).below(eye.images.len());
            let (mut v, mut out) = (View::default(), View::default());
            eye.see(g, &l.s, &mut v);
            eye.turn(&v, image, &mut out);
            let at = |&m: &Move| g.place(&l.s, m).to.map(|c| eye.images[image][c as usize]);
            (out, l.moves.iter().map(at).collect::<Option<Vec<_>>>())
        });
        let mut out = Seen {
            views: vec![],
            starts: vec![0],
            lesson: vec![],
            cell: vec![],
            share: vec![],
        };
        for ((v, cells), l) in seen.into_iter().zip(all) {
            // Nothing is to be learned from a pass.
            let Some(cells) = cells.filter(|c| c.len() > 1) else {
                continue;
            };
            out.lesson.extend(vec![out.views.len() as u32; cells.len()]);
            out.views.push(v);
            out.cell.extend(cells);
            out.share.extend(&l.share);
            out.starts.push(out.cell.len() as u32);
        }
        out
    }
    fn lessons(&self) -> usize {
        self.views.len()
    }
    fn moves(&self, i: usize) -> std::ops::Range<usize> {
        self.starts[i] as usize..self.starts[i + 1] as usize
    }
    fn sums(&self, ready: &Ready, threads: usize) -> Vec<f64> {
        let all: Vec<u32> = (0..self.lessons() as u32).collect();
        par::map(&all, threads, |_, &i| {
            (self.moves(i as usize))
                .map(|m| ready.score(&self.views[i as usize], self.cell[m]))
                .collect::<Vec<_>>()
        })
        .concat()
    }
    /// Cross entropy above the least possible, for each lesson.
    fn loss(&self, sums: &[f64]) -> f64 {
        let mut total = 0.0;
        for i in 0..self.lessons() {
            let mut p = sums[self.moves(i)].to_vec();
            softmax(&mut p);
            for (m, p) in self.moves(i).zip(p) {
                let t = self.share[m] as f64;
                if t > 0.0 {
                    total += t * (t / p.max(1e-12)).ln();
                }
            }
        }
        total / self.lessons() as f64
    }
}

/// Into how many pieces the lessons are split. It is not the number of threads,
/// since sums in another order are not the same bits.
const PIECES: usize = 48;

#[derive(Clone, Copy, Default)]
struct Sum {
    miss: f64,
    spread: f64,
}
/// The questions that explain most of what is missing where a pattern fits.
fn questions(
    eye: &Eye,
    d: &Seen,
    at: &[u32],
    miss: &[f32],
    spread: &[f32],
    cfg: &Cfg,
) -> Vec<(f64, Ask, f64)> {
    let mut out = vec![];
    let mut places: Vec<(u8, i8, i8)> = vec![];
    for layer in eye.layers(cfg.counts, cfg.places) {
        places.extend(eye.offsets().into_iter().map(|(dy, dx)| (layer, dy, dx)));
    }
    places.extend(eye.wholes().into_iter().map(|layer| (layer, 0, 0)));
    for (layer, dy, dx) in places {
        let index: Vec<u32> = (0..eye.images[0].len())
            .map(|c| eye.index(layer, dy, dx, c as Cell) as u32)
            .collect();
        let n = eye.answers(layer);
        let mut bins = [Sum::default(); 32];
        for &i in at {
            let i = i as usize;
            let c = d.views[d.lesson[i] as usize].0[index[d.cell[i] as usize] as usize];
            bins[c as usize].miss += miss[i] as f64;
            bins[c as usize].spread += spread[i] as f64;
        }
        // The best set of answers is at one end of their order by what is
        // missing for what there is.
        let mut by: Vec<usize> = (0..n).filter(|&c| bins[c].spread > 0.0).collect();
        if by.len() < 2 {
            continue;
        }
        by.sort_by(|&a, &b| {
            (bins[a].miss / bins[a].spread).total_cmp(&(bins[b].miss / bins[b].spread))
        });
        let mut best = (0.0, 0, 0.0);
        for up in [false, true] {
            let (mut sum, mut mask) = (Sum::default(), 0);
            for k in 0..by.len() - 1 {
                let c = if up { by[by.len() - 1 - k] } else { by[k] };
                sum.miss += bins[c].miss;
                sum.spread += bins[c].spread;
                mask |= 1 << c;
                let gain = sum.miss * sum.miss / (sum.spread + cfg.caution);
                if gain > best.0 {
                    best = (gain, mask, sum.miss / (sum.spread + cfg.caution));
                }
            }
        }
        if best.1 != 0 {
            let (gain, mask, weight) = best;
            out.push((
                gain,
                Ask {
                    layer,
                    dy,
                    dx,
                    mask,
                },
                weight,
            ));
        }
    }
    out.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    out
}

#[derive(Clone, Debug)]
pub struct Progress {
    pub patterns: usize,
    /// Error on the lessons, and on those of other games.
    pub known: f64,
    pub other: f64,
}
/// One revision of a mind.
#[allow(clippy::too_many_arguments)]
pub fn revise<R: Rules>(
    g: &R,
    mind: &Mind,
    lessons: &[Lesson<R::State>],
    others: &[Lesson<R::State>],
    cfg: &Cfg,
    generation: u32,
    seed: u64,
    mut tell: impl FnMut(&Progress, &Mind),
) -> Mind {
    let eye = Eye::new(g, mind);
    let (d, o) = (
        Seen::new(g, &eye, lessons, seed, cfg.threads),
        Seen::new(g, &eye, others, seed + 1, cfg.threads),
    );
    let mut now = mind.clone();
    let mut have: HashMap<(Option<u32>, Ask), u32> = (now.patterns.iter().enumerate())
        .map(|(i, p)| ((p.parent, p.ask), i as u32))
        .collect();
    let ready = Ready::new(g, &now);
    let mut sums = d.sums(&ready, cfg.threads);
    let mut best = (o.loss(&o.sums(&ready, cfg.threads)), now.clone());
    let mut rng = Rng::of(seed, 22, 0);
    let mut idle = 0;
    for round in 1..=cfg.rounds {
        let ready = Ready::new(g, &now);
        // A part of the lessons, other ones in every round.
        let n = d.lessons().min(cfg.sample);
        let first = rng.below(d.lessons());
        let part: Vec<u32> = (0..n).map(|i| ((first + i) % d.lessons()) as u32).collect();
        let (mut miss, mut spread) = (vec![0f32; d.cell.len()], vec![0f32; d.cell.len()]);
        for &i in &part {
            let mut p = sums[d.moves(i as usize)].to_vec();
            softmax(&mut p);
            for (m, p) in d.moves(i as usize).zip(p) {
                miss[m] = d.share[m] - p as f32;
                spread[m] = (p * (1.0 - p)).max(1e-4) as f32;
            }
        }
        // Where much is unexplained.
        let pieces: Vec<&[u32]> = part.chunks(n.div_ceil(PIECES)).collect();
        let heat = par::map(&pieces, cfg.threads, |_, part| {
            let mut heat = vec![0f64; now.patterns.len()];
            for &i in *part {
                for m in d.moves(i as usize) {
                    let e = (miss[m] * miss[m]) as f64;
                    ready.each(&d.views[i as usize], d.cell[m], |k| heat[k] += e);
                }
            }
            heat
        });
        let mut pick: Vec<(f64, Option<u32>)> = vec![(f64::INFINITY, None)];
        for (k, &id) in ready.order.iter().enumerate() {
            let e: f64 = heat.iter().map(|h| h[k]).sum();
            if e > 0.0 && now.depth(id) < cfg.depth {
                // A draw without replacement, in proportion to the heat.
                pick.push((rng.unit().max(1e-300).ln() / e, Some(id)));
            }
        }
        pick.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
        pick.truncate(cfg.parents);
        let mut slot = vec![usize::MAX; now.patterns.len()];
        for (j, p) in pick.iter().enumerate() {
            if let Some(id) = p.1 {
                slot[id as usize] = j;
            }
        }
        let fits = par::map(&pieces, cfg.threads, |_, part| {
            let mut at = vec![vec![]; pick.len()];
            for &i in *part {
                for m in d.moves(i as usize) {
                    at[0].push(m as u32);
                    ready.each(&d.views[i as usize], d.cell[m], |k| {
                        let j = slot[ready.order[k] as usize];
                        if j != usize::MAX {
                            at[j].push(m as u32);
                        }
                    });
                }
            }
            at
        });
        let ids: Vec<usize> = (0..pick.len()).collect();
        let found = par::map(&ids, cfg.threads, |_, &j| {
            let at: Vec<u32> = fits.iter().flat_map(|f| f[j].iter().copied()).collect();
            let mut all = questions(&eye, &d, &at, &miss, &spread, cfg);
            all.truncate(cfg.children);
            all
        });
        let mut added = vec![];
        for (j, all) in found.into_iter().enumerate() {
            for (_, ask, weight) in all {
                let next = now.patterns.len() as u32;
                let id = *have.entry((pick[j].1, ask)).or_insert(next);
                if id == next {
                    now.patterns.push(Pattern {
                        parent: pick[j].1,
                        ask,
                        weight: 0.0,
                        born: generation,
                    });
                }
                now.patterns[id as usize].weight += weight;
                added.push((id as usize, weight));
            }
        }
        // Each was weighed as if it were the only one. Together they say some
        // things twice, so all are made smaller by what is best for the sum.
        let next = d.sums(&Ready::new(g, &now), cfg.threads);
        let (mut gain, mut cost) = (0.0, 0.0);
        for &i in &part {
            let all = d.moves(i as usize);
            let mut p = sums[all.clone()].to_vec();
            softmax(&mut p);
            let (mut mean, mut square) = (0.0, 0.0);
            for (m, p) in all.zip(p) {
                let change = next[m] - sums[m];
                gain += miss[m] as f64 * change;
                mean += p * change;
                square += p * change * change;
            }
            cost += square - mean * mean;
        }
        let size = (cfg.rate * (gain / cost.max(1e-9))).clamp(0.0, 1.0);
        for (id, weight) in added {
            now.patterns[id].weight -= (1.0 - size) * weight;
        }
        for (old, new) in sums.iter_mut().zip(next) {
            *old += size * (new - *old);
        }
        if round % cfg.block == 0 || round == cfg.rounds {
            let mut ready = Ready::new(g, &now);
            if let Some(t) = &cfg.tune {
                settle(&mut ready, &d, t, seed + round as u64, cfg.threads);
                for (k, &id) in ready.order.iter().enumerate() {
                    now.patterns[id as usize].weight = ready.weights[k];
                }
                sums = d.sums(&ready, cfg.threads);
            }
            let other = o.loss(&o.sums(&ready, cfg.threads));
            let p = Progress {
                patterns: now.patterns.len(),
                known: d.loss(&sums),
                other,
            };
            tell(&p, &now);
            if other < best.0 {
                best = (other, now.clone());
                idle = 0;
            } else {
                idle += 1;
                if idle == cfg.patience {
                    break;
                }
            }
        }
    }
    best.1
}

/// A decision that was made in a game: the board in an image, and for each move
/// its cell, what happened above what was expected, and how uncertain it was.
pub(super) struct Decided {
    pub view: View,
    pub moves: Vec<(Cell, f32, f32)>,
}
/// Patterns that grow from those of `mind`, where results show what the votes do
/// not explain. They have no vote yet. `sure` is how clear it must be, as the
/// square of the distance from nothing in standard deviations.
pub(super) fn sprout<R: Rules>(
    g: &R,
    mind: &Mind,
    all: Vec<Decided>,
    parents: usize,
    sure: f64,
    cfg: &Cfg,
    seed: u64,
) -> Vec<Pattern> {
    let ready = Ready::new(g, mind);
    let (mut d, mut miss, mut spread) = (
        Seen {
            views: vec![],
            starts: vec![0],
            lesson: vec![],
            cell: vec![],
            share: vec![],
        },
        vec![],
        vec![],
    );
    for c in all {
        for (cell, m, s) in c.moves {
            d.lesson.push(d.views.len() as u32);
            d.cell.push(cell);
            miss.push(m);
            spread.push(s);
        }
        d.views.push(c.view);
        d.starts.push(d.cell.len() as u32);
    }
    let ids: Vec<u32> = (0..d.lessons() as u32).collect();
    let pieces: Vec<&[u32]> = ids.chunks(ids.len().div_ceil(PIECES).max(1)).collect();
    let visit = |part: &[u32], f: &mut dyn FnMut(usize, usize)| {
        for &i in part {
            for m in d.moves(i as usize) {
                ready.each(&d.views[i as usize], d.cell[m], |k| f(k, m));
            }
        }
    };
    let heat = par::map(&pieces, cfg.threads, |_, part| {
        let mut heat = vec![0f64; mind.patterns.len()];
        visit(part, &mut |k, m| heat[k] += spread[m] as f64);
        heat
    });
    let mut rng = Rng::of(seed, 24, 0);
    let mut pick: Vec<(f64, Option<u32>)> = vec![(f64::INFINITY, None)];
    for (k, &id) in ready.order.iter().enumerate() {
        let e: f64 = heat.iter().map(|h| h[k]).sum();
        // Too little to be sure of anything is not looked at.
        if e > 4.0 * sure && mind.depth(id) < cfg.depth {
            pick.push((rng.unit().max(1e-300).ln() / e.sqrt(), Some(id)));
        }
    }
    pick.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    pick.truncate(parents);
    let mut slot = vec![usize::MAX; mind.patterns.len()];
    for (j, p) in pick.iter().enumerate() {
        if let Some(id) = p.1 {
            slot[id as usize] = j;
        }
    }
    let fits = par::map(&pieces, cfg.threads, |_, part| {
        let mut at = vec![vec![]; pick.len()];
        at[0].extend(
            part.iter()
                .flat_map(|&i| d.moves(i as usize))
                .map(|m| m as u32),
        );
        visit(part, &mut |k, m| {
            let j = slot[ready.order[k] as usize];
            if j != usize::MAX {
                at[j].push(m as u32);
            }
        });
        at
    });
    let ids: Vec<usize> = (0..pick.len()).collect();
    let found = par::map(&ids, cfg.threads, |_, &j| {
        let at: Vec<u32> = fits.iter().flat_map(|f| f[j].iter().copied()).collect();
        let mut all = questions(&ready.eye, &d, &at, &miss, &spread, cfg);
        all.retain(|q| q.0 > sure);
        all.truncate(cfg.children);
        all
    });
    let have: std::collections::HashSet<_> =
        mind.patterns.iter().map(|p| (p.parent, p.ask)).collect();
    let born = mind.patterns.iter().map(|p| p.born).max().unwrap_or(0);
    (pick.iter().zip(found))
        .flat_map(|(p, all)| all.into_iter().map(move |q| (p.1, q.1)))
        .filter(|q| !have.contains(q))
        .map(|(parent, ask)| Pattern {
            parent,
            ask,
            weight: 0.0,
            born,
        })
        .collect()
}

/// All votes times one number, the one that makes the chances of the moves fit
/// the lessons best. The order of the moves stays, and so does how it plays.
/// Practice makes votes large, and a search needs to know how sure they are.
pub fn calm<R: Rules>(
    g: &R,
    mind: &Mind,
    lessons: &[Lesson<R::State>],
    seed: u64,
    threads: usize,
) -> (Mind, f64) {
    let ready = Ready::new(g, mind);
    let d = Seen::new(g, &ready.eye, lessons, seed, threads);
    let sums = d.sums(&ready, threads);
    let loss = |x: f64| d.loss(&sums.iter().map(|s| s * x.exp()).collect::<Vec<_>>());
    // The error has one lowest point in this number.
    let (mut low, mut high) = (-8.0, 2.0);
    for _ in 0..30 {
        let (a, b) = (low + (high - low) / 3.0, high - (high - low) / 3.0);
        if loss(a) < loss(b) {
            high = b;
        } else {
            low = a;
        }
    }
    let size = f64::exp((low + high) / 2.0);
    let mut out = mind.clone();
    out.patterns.iter_mut().for_each(|p| p.weight *= size);
    (out, size)
}
/// How all the votes are set again together.
#[derive(Clone, Copy, Debug)]
pub struct Tune {
    /// How often to go through the lessons.
    pub passes: usize,
    /// The first size of a step. Later ones shrink to nothing.
    pub rate: f64,
    /// How strongly a vote is held near zero.
    pub hold: f64,
}
impl Default for Tune {
    fn default() -> Tune {
        Tune {
            passes: 3,
            rate: 0.01,
            hold: 0.001,
        }
    }
}
/// Lessons in one step, and into how many pieces they are split.
const BATCH: usize = 1024;
const PARTS: usize = 16;

/// The same patterns with other votes: all are moved together, downhill.
fn settle(ready: &mut Ready, d: &Seen, t: &Tune, seed: u64, threads: usize) {
    let n = ready.weights.len();
    let (mut slope, mut power) = (vec![0f64; n], vec![0f64; n]);
    let mut all: Vec<u32> = (0..d.lessons() as u32).collect();
    let steps = t.passes * all.len().div_ceil(BATCH);
    let (mut step, mut rng) = (0, Rng::of(seed, 23, 0));
    for _ in 0..t.passes {
        for i in (1..all.len()).rev() {
            all.swap(i, rng.below(i + 1));
        }
        for batch in all.chunks(BATCH) {
            let parts: Vec<&[u32]> = batch.chunks(batch.len().div_ceil(PARTS)).collect();
            let down = par::map(&parts, threads, |_, part| {
                let mut down = vec![0f64; n];
                for &i in *part {
                    let v = &d.views[i as usize];
                    let moves = d.moves(i as usize);
                    let mut p: Vec<f64> =
                        moves.clone().map(|m| ready.score(v, d.cell[m])).collect();
                    softmax(&mut p);
                    for (m, p) in moves.zip(p) {
                        let miss = d.share[m] as f64 - p;
                        ready.each(v, d.cell[m], |k| down[k] += miss);
                    }
                }
                down
            });
            step += 1;
            let rate = t.rate * (1.0 - (step - 1) as f64 / steps as f64);
            let (a, b) = (1.0 - 0.9f64.powi(step), 1.0 - 0.999f64.powi(step));
            for k in 0..n {
                let sum: f64 = down.iter().map(|x| x[k]).sum();
                let e = sum / batch.len() as f64 - t.hold * ready.weights[k];
                slope[k] = 0.9 * slope[k] + 0.1 * e;
                power[k] = 0.999 * power[k] + 0.001 * e * e;
                ready.weights[k] += rate * (slope[k] / a) / ((power[k] / b).sqrt() + 1e-8);
            }
        }
    }
}
/// Set all votes again together. The errors are on the lessons and on others.
pub fn tune<R: Rules>(
    g: &R,
    mind: &Mind,
    lessons: &[Lesson<R::State>],
    others: &[Lesson<R::State>],
    t: &Tune,
    seed: u64,
    threads: usize,
) -> (Mind, Progress) {
    let mut ready = Ready::new(g, mind);
    let d = Seen::new(g, &ready.eye, lessons, seed, threads);
    let o = Seen::new(g, &ready.eye, others, seed + 1, threads);
    settle(&mut ready, &d, t, seed, threads);
    let mut out = mind.clone();
    for (k, &id) in ready.order.iter().enumerate() {
        out.patterns[id as usize].weight = ready.weights[k];
    }
    let progress = Progress {
        patterns: out.patterns.len(),
        known: d.loss(&d.sums(&ready, threads)),
        other: o.loss(&o.sums(&ready, threads)),
    };
    (out, progress)
}
