use super::*;
pub(super) const NONE: usize = 5;
pub(super) struct Choice {
    pub m: u8,
    pub supporters: usize,
    pub features: Vec<usize>,
}
impl Choice {
    pub fn score(&self, w: &[f64]) -> f64 {
        self.features.iter().map(|&i| w[i]).sum()
    }
}
impl Bank {
    pub fn new(ps: Vec<Policy>, old: Selector, now: Selector) -> Self {
        let dict = Arc::new(Dictionary::new(&C4, &ps));
        let longest = ps.iter().map(|p| p.terms.len()).max().unwrap();
        let weight = |i: usize, j: usize| Some(ps.get(j)?.terms.get(i)?.weight);
        let weights = (0..longest)
            .map(|i| std::array::from_fn(|j| weight(i, j).unwrap_or(0.)))
            .collect();
        Self {
            ps,
            dict,
            weights,
            old,
            now,
        }
    }
    pub fn width(&self) -> usize {
        self.ps[4].terms.len() * 2 + 32
    }
    pub fn choices(&self, s: State) -> Vec<Choice> {
        let v = self.dict.votes(&C4, &s);
        let mut choices = vec![];
        for (m, &mask) in v.iter().enumerate().filter(|(_, x)| **x != 0) {
            let m = m as u8;
            let mut features = vec![mask as usize];
            if mask != 31 {
                self.dict
                    .active_at(&C4, &s, m, |i| features.push(32 + 2 * i));
                self.dict
                    .active_at(&C4, &s.turned(), m, |i| features.push(33 + 2 * i));
            }
            choices.push(Choice {
                m,
                supporters: mask as usize,
                features,
            })
        }
        choices
    }
}
#[derive(Clone, Debug, PartialEq)]
pub(super) struct Rule {
    pub weights: Vec<f64>,
    pub margin: f64,
    pub carry: f64,
}
impl Rule {
    pub fn base() -> Self {
        Self {
            weights: vec![],
            margin: 0.,
            carry: 0.,
        }
    }
    pub fn text(&self) -> String {
        format!(
            "selection-v1 {} {}\n{}\n",
            self.margin,
            self.carry,
            self.weights
                .iter()
                .map(f64::to_string)
                .collect::<Vec<_>>()
                .join(" ")
        )
    }
    pub fn parse(data: &str, width: usize) -> Option<Self> {
        let mut v = data
            .strip_prefix("selection-v1 ")?
            .split_whitespace()
            .map(|t| t.parse::<f64>().ok().filter(|x| x.is_finite()));
        let margin = v.next()??;
        let carry = v.next()??;
        let weights: Vec<_> = v.collect::<Option<_>>()?;
        if !weights.is_empty() && weights.len() != width {
            return None;
        }
        Some(Self {
            weights,
            margin,
            carry,
        })
    }
    pub fn act(&self, b: &Bank, s: State, last: usize) -> (u8, usize) {
        let old = b.old.select(&b.dict, &C4, &s);
        if self.weights.is_empty() {
            return (b.dict.choose(&C4, &s, old), old);
        }
        self.decide(b, s, old, last)
    }
    /// The definition that `act` must equal to the bit. It looks for the
    /// active templates twice, once for the votes and once for the scores.
    /// The published timings are of this form.
    pub fn reference(&self, b: &Bank, s: State, last: usize) -> (u8, usize) {
        let old = b.old.select(&b.dict, &C4, &s);
        if self.weights.is_empty() {
            return (b.dict.choose(&C4, &s, old), old);
        }
        self.pick(&b.choices(s), old, last)
    }
    /// The complete selector, given the original choice already made. The
    /// templates that a move activates are found once and serve the votes as
    /// well as the scores. Additions keep the order of `Rule::pick`, so that
    /// the result is the same to the bit.
    pub fn decide(&self, b: &Bank, x: State, old: usize, last: usize) -> (u8, usize) {
        let dict = &b.dict;
        let mut ids = Vec::with_capacity(256);
        let mut ends = [(0, 0); 7];
        let mut best = [(f64::NEG_INFINITY, 0u8); NONE];
        for &m in C4.moves(&x).as_slice() {
            let start = ids.len();
            let mut sums = [0.; NONE];
            dict.active_at(&C4, &x, m, |i| {
                ids.push(i);
                for (s, w) in sums.iter_mut().zip(&b.weights[i]) {
                    *s += w
                }
            });
            ends[m as usize] = (start, ids.len());
            for (top, s) in best.iter_mut().zip(sums) {
                if s > top.0 {
                    *top = (s, m)
                }
            }
        }
        if best.iter().all(|b| b.1 == best[0].1) {
            return (best[0].1, if last == NONE { old } else { last });
        }
        let mut masks = [0usize; 7];
        for (i, b) in best.iter().enumerate() {
            masks[b.1 as usize] |= 1 << i
        }
        let Rule {
            weights,
            margin,
            carry,
        } = self;
        let turned = x.turned();
        let mut high = f64::NEG_INFINITY;
        let mut result = (0, 0);
        for (m, &mask) in masks.iter().enumerate().filter(|(_, v)| **v != 0) {
            let supports = |i: usize| mask & (1 << i) != 0;
            let mut score = weights[mask];
            for &i in &ids[ends[m].0..ends[m].1] {
                score += weights[32 + 2 * i]
            }
            dict.active_at(&C4, &turned, m as u8, |i| score += weights[33 + 2 * i]);
            score += if supports(old) { *margin } else { 0. };
            score += if supports(last) { *carry } else { 0. };
            if score > high || score == high && supports(old) {
                high = score;
                let owner = if supports(last) {
                    last
                } else if supports(old) {
                    old
                } else {
                    mask.trailing_zeros() as usize
                };
                result = (m as u8, owner)
            }
        }
        result
    }
    pub fn pick(&self, choices: &[Choice], old: usize, last: usize) -> (u8, usize) {
        let mut best = f64::NEG_INFINITY;
        let mut result = (0, 0);
        for c in choices {
            let supports = |i: usize| c.supporters & (1usize << i) != 0;
            let val = c.score(&self.weights)
                + if supports(old) { self.margin } else { 0. }
                + if supports(last) { self.carry } else { 0. };
            if val > best || val == best && supports(old) {
                best = val;
                let owner = if supports(last) {
                    last
                } else if supports(old) {
                    old
                } else {
                    c.supporters.trailing_zeros() as usize
                };
                result = (c.m, owner)
            }
        }
        result
    }
}
pub(super) fn file(d: &Dirs, s: u64, g: u32, id: &str) -> String {
    format!("{}/rules/{s}-{g}-{id}.txt", d.out)
}
// The specialist on the previous own turn is part of the state. Branches
// inherit it by value. In particular a sibling cannot influence a reply.
pub(super) fn prove(
    s: State,
    last: usize,
    left: &mut usize,
    act: &impl Fn(State, usize) -> (u8, usize),
) -> Option<bool> {
    *left = left.checked_sub(1)?;
    let (m, owner) = act(s, last);
    let t = C4.play(&s, m);
    if let Some(z) = C4.outcome(&t) {
        return Some(z < 0.);
    }
    for &r in C4.moves(&t).as_slice() {
        let u = C4.play(&t, r);
        if C4.outcome(&u).is_some() || !prove(u, owner, left, act)? {
            return Some(false);
        }
    }
    Some(true)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn previous_owner_survives_consensus_and_siblings_are_independent() {
        let r = Rule {
            weights: vec![0., 0.25, 0.],
            margin: 0.,
            carry: 1.,
        };
        let alternatives = vec![
            Choice {
                m: 3,
                supporters: 1,
                features: vec![1],
            },
            Choice {
                m: 6,
                supporters: 2,
                features: vec![2],
            },
        ];
        assert_eq!(r.pick(&alternatives, 0, NONE), (3, 0));
        assert_eq!(r.pick(&alternatives, 0, 1), (6, 1));
        let consensus = Choice {
            m: 4,
            supporters: 31,
            features: vec![],
        };
        assert_eq!(r.pick(&[consensus], 0, 3), (4, 3));
        let x = [1, 6, 2, 6]
            .into_iter()
            .fold(C4.start(), |s, m| C4.play(&s, m));
        let choose = |s: State, last: usize| {
            if C4.ply(&s) == 4 {
                assert_eq!(last, NONE);
                (3, 2)
            } else {
                assert_eq!(last, 2);
                (if s.theirs & 1 == 0 { 0 } else { 4 }, 1)
            }
        };
        assert_eq!(prove(x, NONE, &mut 7, &choose), None);
        assert_eq!(prove(x, NONE, &mut 8, &choose), Some(true));
    }
    #[test]
    fn rules_reject_unknown_width_and_nonfinite_scores() {
        assert!(Rule::parse("selection-v1 1 1\n0 2", 1).is_none());
        assert!(Rule::parse("selection-v1 1 1\nNaN", 1).is_none());
        assert_eq!(Rule::parse(&Rule::base().text(), 4), Some(Rule::base()));
    }
}
