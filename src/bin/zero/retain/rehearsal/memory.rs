//! The live archive has two banks. The first always takes uniform reservoir
//! samples. The second can learn admission weights from random audit probes.
mod cache;
use super::*;
use knotrail_zero::policy::{cell_of, fits, CompiledPolicy};
use std::collections::{BTreeMap, BTreeSet};

pub const CAP: usize = 1024;
pub const REPLAY: usize = 128;
const PROBE: usize = 32;
const HALF: usize = CAP / 2;
const FEATURES: usize = 7;
type X = [f64; FEATURES];

#[derive(Clone)]
struct Item {
    lesson: Lesson,
    at: usize,
    // Positive sign means an increase favours the preferred move over
    // the strongest alternative at admission. The competitor can later change.
    signed: Vec<i16>,
    x: X,
}
fn scores(p: &CompiledPolicy, s: State) -> Vec<f64> {
    C4.moves(&s)
        .as_slice()
        .iter()
        .map(|&m| p.raw(&s, C4.landing(&s, m)))
        .collect()
}
fn gap(v: &[f64], at: usize) -> f64 {
    v[at]
        - v.iter()
            .enumerate()
            .filter(|(j, _)| *j != at)
            .map(|(_, x)| *x)
            .fold(f64::NEG_INFINITY, f64::max)
}
impl Item {
    fn new(l: Lesson, g: usize, p: &Policy, compiled: &CompiledPolicy) -> Self {
        let s = l.s;
        let mv = C4.moves(&s);
        let v = scores(compiled, s);
        let m = first(&v);
        let mut other = v.clone();
        other[m] = f64::NEG_INFINITY;
        let b = first(&other);
        let active = |t: &knotrail_zero::model::Term, j: usize| {
            let (x, y) = cell_of(&C4, C4.landing(&s, mv.m[j]));
            fits(&C4, &t.template, &s, x, y) as i16
        };
        let signed: Vec<_> = p
            .terms
            .iter()
            .enumerate()
            .filter_map(|(i, t)| {
                let sign = active(t, m) - active(t, b);
                (sign != 0).then_some(sign * (i as i16 + 1))
            })
            .collect();
        let x = [
            1.,
            l.share[m],
            gap(&l.share, m),
            1. / (1. + gap(&v, m)),
            v.len() as f64 / 7.,
            signed.len() as f64 / p.terms.len() as f64,
            C4.ply(&s) as f64 / 42.,
        ];
        Self {
            lesson: l,
            at: g,
            signed,
            x,
        }
    }
}

struct Predictor {
    w: X,
}
impl Predictor {
    fn score(&self, x: X) -> f64 {
        self.w.iter().zip(x).map(|(a, b)| a * b).sum()
    }
    fn observe(&mut self, x: X, harmed: bool) {
        let probability = 1. / (1. + (-self.score(x)).exp());
        // Upweight rare losses. This score ranks examples, it is not a calibrated probability.
        let residual = if harmed {
            12. * (1. - probability)
        } else {
            -probability
        };
        for (w, k) in self.w.iter_mut().zip(x) {
            *w += 0.025 * (k * residual - 0.001 * *w);
        }
    }
    fn weight(&self, x: X) -> f64 {
        (2. * self.score(x)).clamp(-2., 2.).exp()
    }
}

pub struct Archive {
    items: Vec<Item>,
    // The signs on the IDs refer to the direction of the stored margin.
    index: BTreeMap<i16, BTreeSet<usize>>,
    // One random priority per retained experience.
    ranked: [BTreeSet<(u64, usize)>; 2],
    predictor: Predictor,
    trained: bool,
    cache: cache::Cache,
}
impl Archive {
    pub fn new(trained: bool) -> Self {
        Self {
            items: Vec::with_capacity(CAP),
            index: BTreeMap::new(),
            ranked: Default::default(),
            predictor: Predictor { w: [0.; FEATURES] },
            trained,
            cache: cache::Cache::default(),
        }
    }
    fn insert(&mut self, item: Item, bank: usize, u: f64) {
        let weight = if bank == 1 && self.trained {
            self.predictor.weight(item.x)
        } else {
            1.
        };
        // Exponential race. Lower positive priorities win. Use the same
        // random numbers for all banks and all retention strategies.
        let priority = (-u.max(f64::MIN_POSITIVE).ln() / weight).to_bits();
        let heap = &mut self.ranked[bank];
        let slot = if heap.len() < HALF {
            self.items.len()
        } else {
            let &(worst, i) = heap.last().unwrap();
            if priority >= worst {
                return;
            }
            heap.pop_last();
            for key in &self.items[i].signed {
                assert!(self.index.get_mut(key).unwrap().remove(&i));
            }
            i
        };
        for &key in &item.signed {
            self.index.entry(key).or_default().insert(slot);
        }
        heap.insert((priority, slot));
        if slot == self.items.len() {
            self.items.push(item)
        } else {
            self.items[slot] = item
        }
    }
    pub fn add(&mut self, ls: Vec<Lesson>, g: usize, p: &Policy, rng: &mut Rng) {
        let compiled = p.compile(&C4);
        for (j, l) in ls.into_iter().enumerate() {
            assert!(l.share.len() >= 2);
            let u = rng.unit();
            let bank = j % 2;
            // For uniform slots the admission priority is known before extraction.
            if (bank == 0 || !self.trained)
                && self.ranked[bank].len() == HALF
                && (-u.max(f64::MIN_POSITIVE).ln()).to_bits() >= self.ranked[bank].last().unwrap().0
            {
                continue;
            }
            self.insert(Item::new(l, g, p, &compiled), bank, u);
        }
        assert_eq!(self.items.len(), CAP);
    }
    pub fn links(&self) -> usize {
        self.index.values().map(|s| s.len()).sum()
    }
    pub fn learned(&self) -> X {
        self.predictor.w
    }

    fn retrieve(&self, old: &Policy, trial: &Policy) -> (Vec<f64>, usize) {
        let mut risk = vec![0.; CAP];
        let mut reads = 0;
        for (i, (a, b)) in old.terms.iter().zip(&trial.terms).enumerate() {
            let d = b.weight - a.weight;
            if d == 0. {
                continue;
            }
            let bad = if d > 0. { -1 } else { 1 } * (i as i16 + 1);
            if let Some(ids) = self.index.get(&bad) {
                reads += ids.len();
                for &j in ids {
                    risk[j] += d.abs();
                }
            }
        }
        (risk, reads)
    }
    pub fn select(
        &mut self,
        arm: Arm,
        g: usize,
        old: &Policy,
        trial: &Policy,
        seed: u64,
    ) -> Selection {
        assert_eq!(self.items.len(), CAP);
        let mut ids: Vec<_> = (0..CAP).collect();
        let mut rng = Rng::of(seed, 8, g as u64);
        for i in (1..CAP).rev() {
            ids.swap(i, rng.below(i + 1));
        }
        let start = cpu();
        let (mut risk, reads) = if arm == Arm::Cached {
            self.cache.losses(&self.items, old, trial)
        } else if arm.directed() {
            self.retrieve(old, trial)
        } else {
            (vec![0.; CAP], 0)
        };
        let a = old.compile(&C4);
        let b = trial.compile(&C4);
        let change = |l: &Lesson| {
            let support = |p: &CompiledPolicy| l.share[first(&scores(p, l.s))];
            support(&a) - support(&b)
        };
        if arm == Arm::Loss {
            for (v, item) in risk.iter_mut().zip(&self.items) {
                *v = change(&item.lesson)
            }
        }
        if matches!(arm, Arm::Loss | Arm::Cached) || arm.directed() {
            ids[PROBE..].sort_by(|&i, &j| risk[j].total_cmp(&risk[i]));
        }
        let micros = (cpu() - start) * 1e6;
        // The exhaustive check below is an observer. Only the random prefix
        // contributes labels to the admission predictor, after retrieval is over.
        let loss: Vec<_> = self.items.iter().map(|x| change(&x.lesson)).collect();
        if arm == Arm::Cached {
            assert_eq!(risk, loss, "cached support changed");
        }
        let is_lost = |i: usize| loss[i] > 1e-12;
        if self.trained {
            for &i in &ids[..PROBE] {
                self.predictor.observe(self.items[i].x, is_lost(i));
            }
        }
        let count = |slice: &[usize]| slice.iter().filter(|&&i| is_lost(i)).count();
        let chosen = &ids[..REPLAY];
        Selection {
            train: chosen
                .iter()
                .map(|&i| self.items[i].lesson.clone())
                .collect(),
            universe: count(&ids),
            hits: count(chosen),
            random: count(&ids[..PROBE]),
            age: chosen.iter().map(|&i| g - self.items[i].at).sum(),
            reads,
            micros,
            slots: chosen.to_vec(),
        }
    }
}
pub struct Selection {
    pub train: Vec<Lesson>,
    pub universe: usize,
    pub hits: usize,
    pub random: usize,
    pub age: usize,
    pub reads: usize,
    pub micros: f64,
    pub slots: Vec<usize>,
}

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::{
        game::OFF,
        model::{Pred, Template, Term},
    };
    fn edge(dx: i8, w: f64) -> Term {
        Term {
            born: 1,
            weight: w,
            template: Template {
                preds: vec![Pred {
                    dx,
                    dy: 0,
                    mask: OFF,
                }],
            },
        }
    }
    fn lesson() -> Lesson {
        Lesson {
            s: C4.start(),
            share: vec![1., 0., 0., 0., 0., 0., 0.],
        }
    }
    #[test]
    fn margin_index_uses_the_sign_and_only_changed_terms() {
        let mut a = Archive::new(false);
        let p = Policy {
            terms: vec![edge(-1, 1.), edge(1, 0.5)],
        };
        let item = Item::new(lesson(), 0, &p, &p.compile(&C4));
        assert_eq!(item.signed, [1, -2]);
        a.insert(item, 0, 0.8);
        let mut q = p.clone();
        q.terms[1].weight += 0.75;
        let (r, n) = a.retrieve(&p, &q);
        assert_eq!((r[0], n), (0.75, 1));
        assert_eq!(a.retrieve(&q, &p).1, 0);
    }
    #[test]
    fn cached_choices_follow_replacement_publication_and_ties() {
        let p = Policy {
            terms: vec![edge(-1, 1.), edge(1, 0.5)],
        };
        let q = Policy {
            terms: vec![edge(-1, -1.), edge(1, 1.)],
        };
        let mut a = Archive::new(false);
        let mut r = Rng::new(3);
        a.add(vec![lesson(); CAP], 0, &p, &mut r);
        let picked = a.select(Arm::Cached, 1, &p, &q, 9);
        assert_eq!((picked.hits, picked.universe), (REPLAY, CAP));
        a.add(vec![lesson(); CAP], 1, &q, &mut r);
        assert_eq!(a.items.len(), CAP);
        assert!(a.items.iter().any(|x| x.at == 1));
        let tie = Policy {
            terms: vec![edge(-1, 1.), edge(1, 1.)],
        };
        assert_eq!(a.select(Arm::Cached, 2, &q, &tie, 9).universe, 0);
        assert_eq!(a.select(Arm::Cached, 3, &tie, &q, 9).universe, CAP);
        for (k, slots) in &a.index {
            for &j in slots {
                assert!(a.items[j].signed.contains(k))
            }
        }
    }
    #[test]
    fn predictor_responds_to_observations() {
        let mut p = Predictor { w: [0.; FEATURES] };
        let mut x = [0.; FEATURES];
        x[0] = 1.;
        x[3] = 1.;
        let mut y = x;
        y[3] = 0.;
        for _ in 0..40 {
            p.observe(x, true);
            // Match the rare-event weighting rather than saturating both
            // admission scores at their upper clip with a balanced stream.
            for _ in 0..12 {
                p.observe(y, false);
            }
        }
        assert!(p.weight(x) > p.weight(y));
    }
}
