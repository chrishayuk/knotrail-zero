//! A diagnostic outside the learning loop. A learned move pattern can
//! qualify another one when it fits elsewhere among the legal moves.
//! No move is played to compute this, even in training.
pub mod recursive;
use super::{first, fit, induce, optimize, weights, Cfg, Fitting, Lesson};
use crate::game::{Game, State};
use crate::model::Term;
use crate::policy::{cell_of, fits, Policy};

/// One bit per legal move in Game::moves order. A match at the same move
/// alone cannot serve as a witness. A term may be its own witness elsewhere.
fn gated(here: u16, elsewhere: u16) -> u16 {
    match elsewhere.count_ones() {
        0 => 0,
        1 => here & !elsewhere,
        _ => here,
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Link {
    pub here: usize,
    pub elsewhere: usize,
    pub weight: f64,
}
#[derive(Clone, Debug, PartialEq)]
pub struct Composition {
    pub base: Policy,
    pub links: Vec<Link>,
}

impl Composition {
    /// The same term can be shared by any number of links.
    fn scores(&self, game: &Game, s: &State) -> Vec<f64> {
        let moves = game.moves(s);
        let mut masks = vec![0u16; self.base.terms.len()];
        // Match the signed zero of the sparse iterator sum for an empty row.
        let mut out = vec![std::iter::empty::<f64>().sum::<f64>(); moves.n as usize];
        for (i, &mv) in moves.as_slice().iter().enumerate() {
            let (x, y) = cell_of(game, game.landing(s, mv));
            for (j, t) in self.base.terms.iter().enumerate() {
                if fits(game, &t.template, s, x, y) {
                    masks[j] |= 1 << i;
                    out[i] += t.weight;
                }
            }
        }
        for link in &self.links {
            let mut active = gated(masks[link.here], masks[link.elsewhere]);
            masks.push(active);
            while active != 0 {
                out[active.trailing_zeros() as usize] += link.weight;
                active &= active - 1;
            }
        }
        out
    }
    pub fn choose(&self, game: &Game, s: &State) -> u8 {
        game.moves(s).m[first(&self.scores(game, s))]
    }
    pub fn loss(&self, game: &Game, data: &[Lesson], threads: usize) -> f64 {
        let f = Fitting::new(game, &self.base, data, threads);
        let n = self.base.terms.len();
        let mut w = weights(&self.base);
        w.extend(self.links.iter().map(|l| l.weight));
        extend(&f, n, &self.links).loss(&w)
    }
    /// Number the move terms from zero, then the links in order.
    pub fn to_text(&self) -> String {
        let mut out = self.base.to_text();
        for l in &self.links {
            out.push_str(&format!(
                "elsewhere {} {} {:?}\n",
                l.here, l.elsewhere, l.weight
            ));
        }
        out
    }
    pub fn from_text(text: &str) -> Option<Self> {
        let (terms, links): (Vec<_>, Vec<_>) =
            text.lines().partition(|l| l.starts_with("move-term "));
        let base = Policy::from_text(&terms.join("\n"))?;
        let mut parsed = vec![];
        for line in links {
            let mut words = line.split_whitespace();
            if words.next()? != "elsewhere" {
                return None;
            }
            let link = Link {
                here: words.next()?.parse().ok()?,
                elsewhere: words.next()?.parse().ok()?,
                weight: words.next()?.parse().ok()?,
            };
            if words.next().is_some()
                || !link.weight.is_finite()
                || link.here >= base.terms.len() + parsed.len()
                || link.elsewhere >= base.terms.len() + parsed.len()
            {
                return None;
            }
            parsed.push(link);
        }
        Some(Self {
            base,
            links: parsed,
        })
    }
}

/// Index the sparse training matrix by term for one position.
fn masks(f: &Fitting, lesson: usize, out: &mut [u16]) {
    out.fill(0);
    for (i, mv) in f.moves(lesson).enumerate() {
        for &t in f.terms(mv) {
            out[t as usize] |= 1 << i;
        }
    }
}

fn extend(f: &Fitting, n: usize, links: &[Link]) -> Fitting {
    assert!(n + links.len() <= u16::MAX as usize);
    let mut out = Fitting {
        starts: f.starts.clone(),
        share: f.share.clone(),
        begins: vec![0],
        terms: vec![],
    };
    let mut at = vec![0; n + links.len()];
    for i in 0..f.lessons() {
        masks(f, i, &mut at);
        for (k, l) in links.iter().enumerate() {
            at[n + k] = gated(at[l.here], at[l.elsewhere]);
        }
        for (j, mv) in f.moves(i).enumerate() {
            out.terms.extend_from_slice(f.terms(mv));
            for (k, mask) in at[n..].iter().enumerate() {
                if mask & (1 << j) != 0 {
                    out.terms.push((n + k) as u16);
                }
            }
            out.begins.push(out.terms.len() as u32);
        }
    }
    out
}

/// Score by the difference in mean residual when the witness is present
/// and absent, weighted by support. Constant conditions cannot qualify.
fn ranked_pairs(f: &Fitting, w: &[f64]) -> Vec<(f64, usize)> {
    const SUPPORT: usize = 32;
    let n = w.len();
    let mut total = vec![(0usize, 0.0); n];
    let mut both = vec![(0usize, 0.0); n * n];
    let mut at = vec![0; n];
    let mut p = vec![];
    let mut active = vec![];
    for i in 0..f.lessons() {
        if f.moves(i).len() < 2 {
            continue;
        }
        masks(f, i, &mut at);
        active.clear();
        active.extend((0..n).filter(|&j| at[j] != 0));
        f.chances(w, i, &mut p);
        for (k, mv) in f.moves(i).enumerate() {
            let residual = f.share[mv] - p[k];
            for &index in f.terms(mv) {
                let a = index as usize;
                total[a].0 += 1;
                total[a].1 += residual;
                for &b in &active {
                    if at[b] & !(1 << k) != 0 {
                        let row = &mut both[a * n + b];
                        row.0 += 1;
                        row.1 += residual;
                    }
                }
            }
        }
    }
    let mut ranked = vec![];
    for (i, (yes, sum)) in both.into_iter().enumerate() {
        let (all, full) = total[i / n];
        let no = all - yes;
        if yes >= SUPPORT && no >= SUPPORT {
            let difference = sum / yes as f64 - (full - sum) / no as f64;
            let gain = difference * difference * yes as f64 * no as f64 / all as f64;
            if gain > 0.0 {
                ranked.push((gain, i));
            }
        }
    }
    ranked.sort_by(|a, b| b.0.total_cmp(&a.0));
    ranked
}

fn discover(f: &Fitting, w: &[f64], grow: usize) -> Vec<Link> {
    let n = w.len();
    ranked_pairs(f, w)
        .into_iter()
        .take(grow)
        .map(|(_, i)| Link {
            here: i / n,
            elsewhere: i % n,
            weight: 0.0,
        })
        .collect()
}

pub struct Trial {
    pub refit: Policy,
    pub flat: Policy,
    pub composed: Composition,
}

/// Three alternatives from the same initial fit. The second fit uses the
/// same examples, minibatches and number of passes in every alternative.
/// No held-out data or exam scores select a winner.
pub fn trial(
    game: &Game,
    policy: &Policy,
    lessons: &[Lesson],
    cfg: &Cfg,
    generation: u32,
    seed: u64,
) -> Trial {
    let mut base = policy.clone();
    fit(game, &mut base, lessons, cfg, seed);
    let n = base.terms.len();
    let f = Fitting::new(game, &base, lessons, cfg.threads);
    let mut w = weights(&base);
    let mut links = discover(&f, &w, cfg.grow);
    let mut flat = base.clone();
    let mut templates = induce(game, &base, lessons, cfg);
    let count = links.len().min(templates.len());
    links.truncate(count);
    templates.truncate(count);
    flat.terms
        .extend(templates.into_iter().map(|template| Term {
            template,
            weight: 0.0,
            born: generation,
        }));
    let mut refit = base.clone();
    fit(game, &mut refit, lessons, cfg, seed + 1);
    fit(game, &mut flat, lessons, cfg, seed + 1);
    w.resize(n + count, 0.0);
    optimize(&extend(&f, n, &links), &mut w, cfg, seed + 1);
    for (t, &weight) in base.terms.iter_mut().zip(&w) {
        t.weight = weight;
    }
    for (l, &weight) in links.iter_mut().zip(&w[n..]) {
        l.weight = weight;
    }
    Trial {
        refit,
        flat,
        composed: Composition { base, links },
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::arena::Player;
    use crate::game::{C4, OFF, THEIRS};
    use crate::model::{Pred, Template};
    use crate::rng::Rng;
    use std::sync::Arc;

    #[test]
    fn a_witness_must_be_some_other_legal_move() {
        for a in 0..128u16 {
            for b in 0..128u16 {
                let mut expected = 0;
                for i in 0..7 {
                    if a & (1 << i) != 0 && (0..7).any(|j| i != j && b & (1 << j) != 0) {
                        expected |= 1 << i;
                    }
                }
                assert_eq!(gated(a, b), expected);
            }
        }
    }

    // The first term fits the left edge. The second fits over a stone of the
    // other side. A synthetic teacher changes its preference for the edge
    // only when there is a witness elsewhere.
    fn example() -> (Policy, Vec<Lesson>) {
        let term = |dx, dy, mask| Term {
            template: Template {
                preds: vec![Pred { dx, dy, mask }],
            },
            weight: 0.0,
            born: 1,
        };
        let policy = Policy {
            terms: vec![term(-1, 0, OFF), term(0, -1, THEIRS)],
        };
        let data = (0..256)
            .map(|i| {
                let mut share = vec![0.; 7];
                let s = if i % 2 == 0 {
                    share[0] = 1.;
                    C4.play(&C4.start(), 6)
                } else {
                    share[1..].fill(1.0 / 6.0);
                    C4.start()
                };
                Lesson { s, share }
            })
            .collect();
        (policy, data)
    }

    #[test]
    fn a_relationship_is_learned_and_the_sparse_fit_agrees_with_play() {
        let (policy, data) = example();
        let f = Fitting::new(&C4, &policy, &data, 3);
        let mut links = discover(&f, &weights(&policy), 1);
        assert_eq!(
            links,
            vec![Link {
                here: 0,
                elsewhere: 1,
                weight: 0.0
            }]
        );
        let full = extend(&f, 2, &links);
        let mut w = vec![0.; 3];
        let cfg = Cfg {
            passes: 320,
            ..Cfg::new(1)
        };
        optimize(&full, &mut w, &cfg, 42);
        assert!(w[2] > 0.);
        let mut base = policy;
        for (t, &x) in base.terms.iter_mut().zip(&w) {
            t.weight = x;
        }
        links[0].weight = w[2];
        let model = Composition { base, links };
        assert_eq!(model.loss(&C4, &data, 1), full.loss(&w));
        assert!(full.loss(&w) < f.loss(&w[..2]));
        assert_eq!(
            Composition::from_text(&model.to_text()),
            Some(model.clone())
        );
        assert!(Composition::from_text("elsewhere 0 2 0.1").is_none());
        for (i, l) in data.iter().take(2).enumerate() {
            let scores = model.scores(&C4, &l.s);
            for (m, &score) in full.moves(i).zip(&scores) {
                let sum: f64 = full.terms(m).iter().map(|&j| w[j as usize]).sum();
                assert_eq!(sum.to_bits(), score.to_bits());
            }
            assert_eq!(
                model.choose(&C4, &l.s) as usize,
                first(&l.share),
                "{scores:?} {w:?}"
            );
        }
    }

    #[test]
    fn direct_policy_never_overrides_a_score_with_a_terminal_test() {
        let (mut p, _) = example();
        p.terms[0].weight = 1.0;
        let direct = Player::Direct(Arc::new(p.compile(&C4)));
        let s = [1, 6, 2, 6, 3, 6]
            .iter()
            .fold(C4.start(), |s, &m| C4.play(&s, m));
        // A win at column 4. Give a different, nonwinning column the highest score.
        p.terms[0].template.preds[0].dx = 1;
        let prefer_right = Player::Direct(Arc::new(p.compile(&C4)));
        let mut rng = Rng::new(1);
        assert_eq!(C4.outcome(&C4.play(&s, 4)), Some(-1.));
        assert_eq!(C4.outcome(&C4.play(&s, 6)), None);
        assert_eq!(prefer_right.choose(&C4, &s, &mut rng), 6);
        assert_eq!(direct.choose(&C4, &s, &mut rng), 0);
    }
}
