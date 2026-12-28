//! One compiled dictionary shared by a base policy and sparse regions.
//! Only the current position is consulted. Keep the original summation order.
use super::*;
use crate::rng::Rng;
use std::mem::size_of;

/// Prefix-encoded choices over observations. Leaves select a bit in the
/// region mask, or zero for the base policy.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Rule {
    Leaf(u8),
    Before(u32, Box<Rule>, Box<Rule>),
    Active(usize, Box<Rule>, Box<Rule>),
    AllLegal,
    Partition(u64),
}
impl Rule {
    pub fn phase(k: u32, early: Rule) -> Self {
        Self::Before(k, Box::new(early), Box::new(Self::Leaf(0)))
    }
    pub fn encode(&self) -> String {
        match self {
            Self::Leaf(v) => format!("l{v}"),
            Self::Before(k, a, b) => format!("p{k} {} {}", a.encode(), b.encode()),
            Self::Active(i, a, b) => format!("t{i} {} {}", a.encode(), b.encode()),
            Self::AllLegal => "all".into(),
            Self::Partition(seed) => format!("r{seed}"),
        }
    }
    fn parse<'a>(it: &mut impl Iterator<Item = &'a str>, n: usize, depth: usize) -> Option<Self> {
        if depth > 32 {
            return None;
        }
        let token = it.next()?;
        if token == "all" {
            return Some(Self::AllLegal);
        }
        let (op, num) = token.split_at_checked(1)?;
        let mut child = || Self::parse(it, n, depth + 1).map(Box::new);
        Some(match op {
            "l" => Self::Leaf(num.parse::<u8>().ok().filter(|&v| v <= 2)?),
            "p" => Self::Before(num.parse().ok()?, child()?, child()?),
            "t" => Self::Active(
                num.parse::<usize>().ok().filter(|&i| i < n)?,
                child()?,
                child()?,
            ),
            "r" => Self::Partition(num.parse().ok()?),
            _ => return None,
        })
    }
    fn bytes(&self) -> usize {
        match self {
            Self::Before(_, a, b) | Self::Active(_, a, b) => {
                2 * size_of::<Self>() + a.bytes() + b.bytes()
            }
            _ => 0,
        }
    }
}
#[derive(Clone, Debug, PartialEq)]
pub struct Plan {
    pub base: Policy,
    pub changes: Vec<(usize, u8, f64)>,
    pub rule: Rule,
}
impl Plan {
    pub fn encode(&self) -> String {
        let mut text = format!("regions-v1 {}\n{}", self.rule.encode(), self.base.to_text());
        for (i, m, w) in &self.changes {
            text += &format!("alt {i} {m} {w:?}\n");
        }
        text
    }
    pub fn decode(text: &str) -> Option<Self> {
        let (header, body) = text.split_once('\n')?;
        let (policy, change) = body.split_at(body.find("alt ").unwrap_or(body.len()));
        let base = Policy::from_text(policy)?;
        let n = base.terms.len();
        if n == 0 || base.terms.iter().any(|t| !t.weight.is_finite()) {
            return None;
        }
        let mut it = header.strip_prefix("regions-v1 ")?.split_whitespace();
        let rule = Rule::parse(&mut it, n, 0)?;
        if it.next().is_some() {
            return None;
        }
        let mut changes = vec![];
        for l in change.lines() {
            let mut words = l.strip_prefix("alt ")?.split_whitespace();
            let i = words.next()?.parse::<usize>().ok()?;
            let mask = words.next()?.parse::<u8>().ok()?;
            let w = words.next()?.parse::<f64>().ok()?;
            if words.next().is_some()
                || i >= n
                || !(1..=3).contains(&mask)
                || !w.is_finite()
                || changes.last().is_some_and(|&(prev, _, _)| prev >= i)
            {
                return None;
            }
            changes.push((i, mask, w));
        }
        Some(Self {
            base,
            changes,
            rule,
        })
    }
    pub fn compile(&self, game: &Game) -> Regions {
        let mut w: Vec<_> = self
            .base
            .terms
            .iter()
            .map(|t| (t.weight, t.weight, 0))
            .collect();
        for &(i, m, v) in &self.changes {
            w[i].1 = v;
            w[i].2 = m;
        }
        let mut at = vec![vec![]; 64];
        for y in 0..game.h {
            for x in 0..game.w {
                let row = &mut at[game.bit(x, y).trailing_zeros() as usize];
                for (i, t) in self.base.terms.iter().enumerate() {
                    if let Some(test) = Test::new(game, t, x as i32, y as i32) {
                        row.push(Predicate {
                            mine: test.not_mine,
                            theirs: test.not_theirs,
                            empty: test.not_empty,
                            id: i,
                        });
                    }
                }
            }
        }
        Regions {
            at,
            w,
            rule: self.rule.clone(),
        }
    }
}
#[derive(Clone, Debug)]
struct Predicate {
    mine: u64,
    theirs: u64,
    empty: u64,
    id: usize,
}
impl Predicate {
    fn hit(&self, s: &State) -> bool {
        (self.mine & s.mine) | (self.theirs & s.theirs) | (self.empty & !(s.mine | s.theirs)) == 0
    }
}
#[derive(Clone, Debug)]
pub struct Regions {
    at: Vec<Vec<Predicate>>,
    w: Vec<(f64, f64, u8)>,
    rule: Rule,
}
impl Regions {
    /// Logical compiled payload, excluding allocator slack.
    pub fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.rule.bytes()
            + self.w.len() * size_of::<(f64, f64, u8)>()
            + self
                .at
                .iter()
                .map(|v| size_of::<Vec<Predicate>>() + v.len() * size_of::<Predicate>())
                .sum::<usize>()
    }
    pub fn choose(&self, g: &Game, s: &State) -> u8 {
        let moves = g.moves(s);
        let row = |m| &self.at[g.landing(s, m).trailing_zeros() as usize];
        let mut rule = &self.rule;
        let leaf = loop {
            rule = match rule {
                Rule::Leaf(m) => break *m,
                Rule::Before(k, a, b) => {
                    if g.ply(s) < *k {
                        a
                    } else {
                        b
                    }
                }
                Rule::Active(i, a, b) => {
                    if moves.as_slice().iter().any(|&m| {
                        let v = row(m);
                        v.binary_search_by_key(i, |p| p.id)
                            .is_ok_and(|j| v[j].hit(s))
                    }) {
                        a
                    } else {
                        b
                    }
                }
                Rule::Partition(seed) => break Rng::of(*seed, s.mine, s.theirs).below(2) as u8,
                Rule::AllLegal => break u8::from(moves.n as usize == g.w),
            }
        };
        let mut best = (moves.m[0], f64::NEG_INFINITY);
        for &m in moves.as_slice() {
            let mut score = 0.;
            for p in row(m) {
                if p.hit(s) {
                    let (a, b, mask) = self.w[p.id];
                    score += if mask & leaf == 0 { a } else { b };
                }
            }
            if score > best.1 {
                best = (m, score)
            }
        }
        best.0
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;
    fn example() -> Plan {
        let base = Policy::from_text("move-term 1 0 0,-1,2\nmove-term 2 0 0,1,8\n").unwrap();
        let selector = Rule::Active(0, Box::new(Rule::Leaf(1)), Box::new(Rule::Leaf(2)));
        Plan {
            base,
            changes: vec![(0, 1, 3.), (1, 2, 0.)],
            rule: Rule::phase(2, selector),
        }
    }
    #[test]
    fn nested_activation_and_handoff() {
        let p = example();
        assert_eq!(Plan::decode(&p.encode()), Some(p.clone()));
        let model = p.compile(&C4);
        assert_eq!(model.choose(&C4, &C4.start()), 0);
        let s = State { mine: 1, theirs: 0 };
        assert_eq!(model.choose(&C4, &s), 1);
        let s = State { mine: 1, theirs: 2 };
        assert_eq!(model.choose(&C4, &s), 6);
    }
    #[test]
    fn malformed_plans_are_refused() {
        let text = example().encode();
        for bad in [
            text.replace("t0", "t3"),
            text.replace("alt 0", "alt 1"),
            text.replace("alt 1 2", "alt 1 4"),
            text.replace("3.0", "NaN"),
            text.replace("l2", "l9"),
        ] {
            assert_eq!(Plan::decode(&bad), None);
        }
    }
}
