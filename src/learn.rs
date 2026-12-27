//! The learner. It knows no game. It revises a model in two ways:
//! weights, by gradient steps on the error of the value, and structure, by
//! growing a template one cell at a time where that explains most of the
//! error that is left. A revision is kept only if it predicts positions from
//! games that it did not learn from.
use crate::game::{Game, State, EMPTY, MINE, OFF, THEIRS};
use crate::model::{Model, Pred, Template, Term};
use crate::rng::Rng;
use std::collections::HashSet;

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    /// Greatest width and height of a template.
    pub span: i32,
    /// Greatest number of cells of a template.
    pub cells: usize,
    /// Rounds of growth in one revision, and templates added in each.
    pub rounds: usize,
    pub grow: usize,
    /// Passes over the data when fitting weights.
    pub passes: usize,
    pub rate: f64,
    /// A candidate must explain this share of the remaining squared error.
    pub gain: f64,
    /// A round must lower the error on held-out games by this much.
    pub better: f64,
    pub terms: usize,
    /// Positions used to score candidates.
    pub scored: usize,
    /// Parents kept from one level of the search to the next, and how many
    /// children of one parent may be among them.
    pub beam: usize,
    pub children: usize,
    /// Each cell of a template multiplies its score by this.
    pub thrift: f64,
    /// Two templates whose matches correlate above this say the same.
    pub alike: f64,
    pub threads: usize,
}
impl Cfg {
    pub fn new(threads: usize) -> Cfg {
        Cfg {
            span: 4,
            cells: 6,
            rounds: 4,
            grow: 6,
            passes: 12,
            rate: 0.02,
            gain: 0.002,
            better: 0.0005,
            terms: 160,
            scored: 20_000,
            beam: 32,
            children: 3,
            thrift: 0.95,
            alike: 0.85,
            threads,
        }
    }
}

pub type Data = [(State, f64)];

/// Matches of every term at every position, one row per position.
pub fn counts(game: &Game, model: &Model, data: &Data, threads: usize) -> Vec<u8> {
    let compiled = model.compile(game);
    let t = model.terms.len();
    let mut out = vec![0u8; data.len() * t];
    if t == 0 {
        return out;
    }
    let rows = data.len().div_ceil(threads.max(1)).max(1);
    std::thread::scope(|scope| {
        for (chunk, part) in out.chunks_mut(rows * t).zip(data.chunks(rows)) {
            let compiled = &compiled;
            scope.spawn(move || {
                let mut row = vec![0u32; t];
                for (i, (s, _)) in part.iter().enumerate() {
                    compiled.counts(s, &mut row);
                    for (k, n) in row.iter().enumerate() {
                        chunk[i * t + k] = (*n).min(255) as u8;
                    }
                }
            });
        }
    });
    out
}

fn raw_of(model: &Model, row: &[u8]) -> f64 {
    let mut sum = model.bias;
    for (t, n) in model.terms.iter().zip(row) {
        sum += t.weight * *n as f64;
    }
    sum
}

/// Mean squared error of the value.
pub fn loss(game: &Game, model: &Model, data: &Data, threads: usize) -> f64 {
    let c = counts(game, model, data, threads);
    let t = model.terms.len();
    let mut total = 0.0;
    for (i, (_, y)) in data.iter().enumerate() {
        let v = raw_of(model, &c[i * t..(i + 1) * t]).tanh();
        total += (v - y) * (v - y);
    }
    total / data.len().max(1) as f64
}

fn loss_of(model: &Model, c: &[u8], data: &Data) -> f64 {
    let t = model.terms.len();
    let mut total = 0.0;
    for (i, (_, y)) in data.iter().enumerate() {
        let v = raw_of(model, &c[i * t..(i + 1) * t]).tanh();
        total += (v - y) * (v - y);
    }
    total / data.len().max(1) as f64
}

/// Fit bias and weights, starting from those the model has. The result never
/// has a higher error on the data than the start: steps that are too large
/// can drive the value to its limits, where nothing is learned any more, so
/// such a fit is thrown away and tried again with smaller steps.
pub fn fit(game: &Game, model: &mut Model, data: &Data, cfg: &Cfg, seed: u64) {
    let c = counts(game, model, data, cfg.threads);
    let start = model.clone();
    let before = loss_of(model, &c, data);
    let mut rate = cfg.rate;
    for _ in 0..4 {
        descend(model, &c, data, cfg.passes, rate, seed);
        if loss_of(model, &c, data) <= before {
            return;
        }
        *model = start.clone();
        rate /= 4.0;
    }
}

fn descend(model: &mut Model, c: &[u8], data: &Data, passes: usize, base: f64, seed: u64) {
    let t = model.terms.len();
    let mut order: Vec<u32> = (0..data.len() as u32).collect();
    let mut rng = Rng::new(seed);
    // Adam, in small batches. Slot t is the bias.
    let (mut m, mut v) = (vec![0.0; t + 1], vec![0.0; t + 1]);
    let (b1, b2, eps) = (0.9, 0.999, 1e-8);
    let mut step = 0;
    let mut grad = vec![0.0; t + 1];
    for pass in 0..passes {
        for i in (1..order.len()).rev() {
            order.swap(i, rng.below(i + 1));
        }
        let rate = base * (1.0 - pass as f64 / passes as f64).max(0.1);
        for batch in order.chunks(128) {
            grad.iter_mut().for_each(|g| *g = 0.0);
            for &i in batch {
                let row = &c[i as usize * t..(i as usize + 1) * t];
                let value = raw_of(model, row).tanh();
                let d = (value - data[i as usize].1) * (1.0 - value * value);
                for (k, n) in row.iter().enumerate() {
                    if *n != 0 {
                        grad[k] += d * *n as f64;
                    }
                }
                grad[t] += d;
            }
            step += 1;
            let scale = 1.0 / batch.len() as f64;
            for k in 0..=t {
                let g = grad[k] * scale;
                m[k] = b1 * m[k] + (1.0 - b1) * g;
                v[k] = b2 * v[k] + (1.0 - b2) * g * g;
                let (mh, vh) = (m[k] / (1.0 - b1.powi(step)), v[k] / (1.0 - b2.powi(step)));
                let delta = rate * mh / (vh.sqrt() + eps);
                if k == t {
                    model.bias -= delta;
                } else {
                    model.terms[k].weight -= delta;
                }
            }
        }
    }
}

#[derive(Clone, Debug)]
pub struct Candidate {
    pub template: Template,
    /// Share of the remaining squared error that one step on it would explain.
    pub gain: f64,
    pub parent: usize,
}

fn code(content: u8) -> usize {
    match content {
        EMPTY => 0,
        MINE => 1,
        THEIRS => 2,
        _ => 3,
    }
}
const BITS: [u8; 4] = [EMPTY, MINE, THEIRS, OFF];

/// Score every way to add one cell to one parent. `parent` None is the
/// empty template, whose children are single cells.
fn grow_one(
    game: &Game,
    parent: Option<&Template>,
    data: &Data,
    residual: &[f64],
    mean: f64,
    cfg: &Cfg,
) -> Vec<(Pred, f64)> {
    let span = cfg.span;
    let side = (2 * span - 1) as usize;
    let slot = |dy: i32, dx: i32| ((dy + span - 1) as usize) * side + (dx + span - 1) as usize;
    let none = [];
    let preds: &[Pred] = parent.map(|t| &t.preds[..]).unwrap_or(&none);
    // Offsets that keep the template within the span, and are not taken.
    let mut offsets = vec![];
    if preds.is_empty() {
        offsets.push((0i32, 0i32));
    } else {
        let (lo_y, hi_y) = (
            preds.iter().map(|p| p.dy as i32).min().unwrap(),
            preds.iter().map(|p| p.dy as i32).max().unwrap(),
        );
        let (lo_x, hi_x) = (
            preds.iter().map(|p| p.dx as i32).min().unwrap(),
            preds.iter().map(|p| p.dx as i32).max().unwrap(),
        );
        for dy in hi_y - span + 1..=lo_y + span - 1 {
            for dx in hi_x - span + 1..=lo_x + span - 1 {
                if !preds.iter().any(|p| p.dy as i32 == dy && p.dx as i32 == dx) {
                    offsets.push((dy, dx));
                }
            }
        }
    }
    let slots = side * side;
    // Per offset and content: sum of residual * count, sum of count, and
    // sums of count * count for each pair of contents.
    let mut g = vec![[0.0f64; 4]; slots];
    let mut sum = vec![[0.0f64; 4]; slots];
    let mut pair = vec![[[0.0f64; 4]; 4]; slots];
    let mut cnt = vec![[0u32; 4]; slots];
    let (w, h) = (game.w as i32, game.h as i32);
    let (alo_y, ahi_y, alo_x, ahi_x) = if preds.is_empty() {
        (0, h - 1, 0, w - 1)
    } else {
        (
            -preds.iter().map(|p| p.dy as i32).max().unwrap(),
            h - 1 - preds.iter().map(|p| p.dy as i32).min().unwrap(),
            -preds.iter().map(|p| p.dx as i32).max().unwrap(),
            w - 1 - preds.iter().map(|p| p.dx as i32).min().unwrap(),
        )
    };
    for (i, (s, _)) in data.iter().enumerate() {
        let mut any = false;
        for ay in alo_y..=ahi_y {
            for ax in alo_x..=ahi_x {
                if !preds
                    .iter()
                    .all(|p| game.content(s, ax + p.dx as i32, ay + p.dy as i32) & p.mask != 0)
                {
                    continue;
                }
                any = true;
                for &(dy, dx) in &offsets {
                    cnt[slot(dy, dx)][code(game.content(s, ax + dx, ay + dy))] += 1;
                }
            }
        }
        if !any {
            continue;
        }
        let r = residual[i];
        for &(dy, dx) in &offsets {
            let k = slot(dy, dx);
            let c = cnt[k];
            cnt[k] = [0; 4];
            for a in 0..4 {
                if c[a] != 0 {
                    g[k][a] += r * c[a] as f64;
                    sum[k][a] += c[a] as f64;
                    for b in 0..4 {
                        pair[k][a][b] += (c[a] * c[b]) as f64;
                    }
                }
            }
        }
    }
    let n = data.len() as f64;
    let total: f64 = residual
        .iter()
        .map(|r| (r - mean) * (r - mean))
        .sum::<f64>()
        .max(1e-12);
    let mut out = vec![];
    for &(dy, dx) in &offsets {
        let k = slot(dy, dx);
        let mut best: Option<(u8, f64)> = None;
        for mask in 1u8..15 {
            let (mut gg, mut ss, mut qq) = (0.0, 0.0, 0.0);
            for a in 0..4 {
                if mask & BITS[a] != 0 {
                    gg += g[k][a];
                    ss += sum[k][a];
                    for b in 0..4 {
                        if mask & BITS[b] != 0 {
                            qq += pair[k][a][b];
                        }
                    }
                }
            }
            let var = qq - ss * ss / n;
            if var < 1e-6 * n {
                continue;
            }
            let cov = gg - mean * ss;
            let gain = cov * cov / var / total;
            if best.is_none_or(|b| gain > b.1) {
                best = Some((mask, gain));
            }
        }
        if let Some((mask, gain)) = best {
            out.push((
                Pred {
                    dy: dy as i8,
                    dx: dx as i8,
                    mask,
                },
                gain,
            ));
        }
    }
    out
}

/// A beam search over templates. It starts from the empty template and from
/// the templates the model has, grows each by one cell, keeps the most
/// promising as parents of the next level, and goes on to the largest size.
/// So a template can be found whose smaller parts explain little alone.
pub fn induce(game: &Game, model: &Model, data: &Data, cfg: &Cfg) -> Vec<Candidate> {
    let data = &data[..data.len().min(cfg.scored)];
    let c = counts(game, model, data, cfg.threads);
    let t = model.terms.len();
    let residual: Vec<f64> = (data.iter().enumerate())
        .map(|(i, (_, y))| {
            let v = raw_of(model, &c[i * t..(i + 1) * t]).tanh();
            (y - v) * (1.0 - v * v)
        })
        .collect();
    let mean = residual.iter().sum::<f64>() / residual.len().max(1) as f64;
    let mut have: HashSet<Template> = model.terms.iter().map(|t| t.template.clone()).collect();
    let mut parents: Vec<Option<Template>> = std::iter::once(None)
        .chain(
            model
                .terms
                .iter()
                .filter(|t| t.template.preds.len() < cfg.cells)
                .map(|t| Some(t.template.clone())),
        )
        .collect();
    let mut seen: HashSet<Template> = HashSet::new();
    let mut all: Vec<Candidate> = vec![];
    for _level in 0..cfg.cells {
        if parents.is_empty() {
            break;
        }
        let grown = crate::par::map(&parents, cfg.threads, |i, parent| {
            let mut list: Vec<Candidate> =
                (grow_one(game, parent.as_ref(), data, &residual, mean, cfg).into_iter())
                    .map(|(pred, gain)| {
                        let mut preds =
                            parent.as_ref().map(|t| t.preds.clone()).unwrap_or_default();
                        preds.push(pred);
                        Candidate {
                            template: Template::canonical(preds),
                            gain,
                            parent: i,
                        }
                    })
                    .collect();
            list.sort_by(|a, b| {
                b.gain
                    .total_cmp(&a.gain)
                    .then_with(|| a.template.cmp(&b.template))
            });
            list
        });
        // The next level grows from the best few children of each parent.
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
        next.sort_by(|a, b| {
            b.gain
                .total_cmp(&a.gain)
                .then_with(|| a.template.cmp(&b.template))
        });
        next.truncate(cfg.beam);
        parents = next.into_iter().map(|c| Some(c.template)).collect();
    }
    // A larger template has to earn its cells.
    let score = |c: &Candidate| c.gain * cfg.thrift.powi(c.template.preds.len() as i32);
    all.sort_by(|a, b| {
        score(b)
            .total_cmp(&score(a))
            .then_with(|| a.template.cmp(&b.template))
    });
    all.retain(|c| c.gain >= cfg.gain && !have.contains(&c.template));
    all.truncate(cfg.grow * 12);
    // Keep those that do not say what a chosen one or the model already says:
    // compare how often each matches over some positions.
    let some = &data[..data.len().min(4000)];
    let rows = |templates: Vec<Template>| -> Vec<Vec<f64>> {
        let probe = Model {
            bias: 0.0,
            terms: templates
                .into_iter()
                .map(|template| Term {
                    template,
                    weight: 0.0,
                    born: 0,
                })
                .collect(),
        };
        let c = counts(game, &probe, some, cfg.threads);
        let t = probe.terms.len();
        (0..t)
            .map(|k| {
                let mut v: Vec<f64> = (0..some.len()).map(|i| c[i * t + k] as f64).collect();
                let m = v.iter().sum::<f64>() / v.len().max(1) as f64;
                v.iter_mut().for_each(|x| *x -= m);
                let norm = v.iter().map(|x| x * x).sum::<f64>().sqrt().max(1e-9);
                v.iter_mut().for_each(|x| *x /= norm);
                v
            })
            .collect()
    };
    let mut chosen = rows(model.terms.iter().map(|t| t.template.clone()).collect());
    let tried = rows(all.iter().map(|c| c.template.clone()).collect());
    let mut out = vec![];
    for (c, row) in all.into_iter().zip(tried) {
        if out.len() >= cfg.grow {
            break;
        }
        let alike = chosen.iter().any(|other| {
            other
                .iter()
                .zip(&row)
                .map(|(a, b)| a * b)
                .sum::<f64>()
                .abs()
                > cfg.alike
        });
        if !alike {
            have.insert(c.template.clone());
            chosen.push(row);
            out.push(c);
        }
    }
    out
}

#[derive(Clone, Debug, Default)]
pub struct Revision {
    pub train_before: f64,
    pub hold_before: f64,
    pub hold_fitted: f64,
    pub hold_after: f64,
    pub added: Vec<(String, f64)>,
    pub dropped: usize,
    pub rounds_kept: usize,
}

/// One revision: fit the weights to the new experience, then grow in rounds
/// for as long as held-out games agree.
pub fn revise(
    game: &Game,
    model: &Model,
    train: &Data,
    hold: &Data,
    cfg: &Cfg,
    generation: u32,
    seed: u64,
) -> (Model, Revision) {
    let mut report = Revision {
        train_before: loss(game, model, train, cfg.threads),
        hold_before: loss(game, model, hold, cfg.threads),
        ..Default::default()
    };
    let mut current = model.clone();
    fit(game, &mut current, train, cfg, seed);
    let mut best = loss(game, &current, hold, cfg.threads);
    report.hold_fitted = best;
    for round in 0..cfg.rounds {
        let candidates = induce(game, &current, train, cfg);
        if candidates.is_empty() {
            break;
        }
        let mut trial = current.clone();
        for c in &candidates {
            trial.terms.push(Term {
                template: c.template.clone(),
                weight: 0.0,
                born: generation,
            });
        }
        fit(game, &mut trial, train, cfg, seed + 1 + round as u64);
        let after = loss(game, &trial, hold, cfg.threads);
        if after > best - cfg.better {
            break;
        }
        best = after;
        report
            .added
            .extend(candidates.iter().map(|c| (c.template.show(), c.gain)));
        report.rounds_kept += 1;
        current = trial;
    }
    // Over the limit, the terms that move the value least go first.
    if current.terms.len() > cfg.terms {
        let c = counts(game, &current, train, cfg.threads);
        let t = current.terms.len();
        let mut reach: Vec<(f64, usize)> = (0..t)
            .map(|k| {
                let (mut s, mut q) = (0.0, 0.0);
                for i in 0..train.len() {
                    let n = c[i * t + k] as f64;
                    s += n;
                    q += n * n;
                }
                let n = train.len() as f64;
                (
                    (q / n - (s / n) * (s / n)).max(0.0).sqrt() * current.terms[k].weight.abs(),
                    k,
                )
            })
            .collect();
        reach.sort_by(|a, b| a.0.total_cmp(&b.0));
        let gone: HashSet<usize> = reach[..t - cfg.terms].iter().map(|r| r.1).collect();
        report.dropped = gone.len();
        let mut k = 0;
        current.terms.retain(|_| {
            k += 1;
            !gone.contains(&(k - 1))
        });
        fit(game, &mut current, train, cfg, seed + 99);
    }
    report.hold_after = loss(game, &current, hold, cfg.threads);
    (current, report)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::TTT;

    /// Found on Connect Four, seed 2, generation 7: a fit left the held-out
    /// error at 1.35 where it had been 0.32, and so did every later one.
    #[test]
    fn a_fit_never_ends_worse_than_it_began() {
        let game = TTT;
        let mut rng = Rng::new(3);
        let mut data = vec![];
        for _ in 0..400 {
            let mut s = game.start();
            while game.outcome(&s).is_none() {
                data.push((s, rng.unit() * 2.0 - 1.0));
                let moves = game.moves(&s);
                s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
            }
        }
        let cell = |mask| Term {
            template: Template::canonical(vec![Pred { dy: 0, dx: 0, mask }]),
            weight: 0.0,
            born: 0,
        };
        let model = Model {
            bias: 0.0,
            terms: vec![cell(MINE), cell(THEIRS), cell(EMPTY)],
        };
        let before = loss(&game, &model, &data, 1);
        // The defect itself: steps this large, taken without the check, end worse.
        let mut wild = model.clone();
        let c = counts(&game, &wild, &data, 1);
        descend(&mut wild, &c, &data, 12, 500.0, 9);
        assert!(loss(&game, &wild, &data, 1) > before);
        for rate in [0.02, 5.0, 500.0] {
            let mut fitted = model.clone();
            fit(
                &game,
                &mut fitted,
                &data,
                &Cfg {
                    rate,
                    ..Cfg::new(1)
                },
                9,
            );
            assert!(loss(&game, &fitted, &data, 1) <= before, "rate {rate}");
        }
    }
}
