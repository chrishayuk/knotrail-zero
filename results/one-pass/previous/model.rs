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
        let choices = b.choices(s);
        self.pick(&choices, old, last)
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
