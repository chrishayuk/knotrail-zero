//! The published slow policies have a common ordered prefix. Keep each
//! predicate once, and a column of weights for each historical player.
use super::*;
use std::mem::size_of;
#[derive(Clone)]
struct Entry {
    mine: u64,
    theirs: u64,
    vacant: u64,
    offset: usize,
}
impl Entry {
    #[inline]
    fn hits(&self, s: &State) -> bool {
        self.mine & s.mine | self.theirs & s.theirs | self.vacant & !(s.mine | s.theirs) == 0
    }
}
pub struct Dictionary {
    n: usize,
    at: Vec<Vec<Entry>>,
    weights: Vec<f64>,
}
impl Dictionary {
    pub fn new(g: &Game, ps: &[Policy]) -> Self {
        let n = ps.len();
        assert!((1..=128).contains(&n));
        let longest = ps.iter().max_by_key(|p| p.terms.len()).unwrap();
        let mut weights = vec![0.; n * longest.terms.len()];
        for (k, p) in ps.iter().enumerate() {
            for (i, t) in p.terms.iter().enumerate() {
                assert_eq!(longest.terms[i].template, t.template);
                weights[i * n + k] = t.weight;
            }
        }
        let mut at = vec![vec![]; 64];
        for y in 0..g.h {
            for x in 0..g.w {
                for (i, t) in longest.terms.iter().enumerate() {
                    if let Some(v) = Test::new(g, t, x as i32, y as i32) {
                        at[g.bit(x, y).trailing_zeros() as usize].push(Entry {
                            mine: v.not_mine,
                            theirs: v.not_theirs,
                            vacant: v.not_empty,
                            offset: i * n,
                        })
                    }
                }
            }
        }
        Self { n, at, weights }
    }
    pub fn count(&self) -> usize {
        self.n
    }
    pub fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.weights.len() * 8
            + self
                .at
                .iter()
                .map(|v| size_of::<Vec<Entry>>() + v.len() * size_of::<Entry>())
                .sum::<usize>()
    }
    pub fn choose(&self, g: &Game, s: &State, index: usize) -> u8 {
        assert!(index < self.n);
        let mut best = (0, f64::NEG_INFINITY);
        for &m in g.moves(s).as_slice() {
            let mut score = 0.;
            for t in &self.at[g.landing(s, m).trailing_zeros() as usize] {
                if t.hits(s) {
                    score += self.weights[t.offset + index];
                }
            }
            if score > best.1 {
                best = (m, score)
            }
        }
        best.0
    }
    /// One mask of voters per legal action, indexed by move number.
    pub fn votes(&self, g: &Game, s: &State) -> [u128; crate::game::Moves::MOST] {
        let mut best = [f64::NEG_INFINITY; 128];
        let mut selected = [0; 128];
        for &m in g.moves(s).as_slice() {
            let mut score = [0.; 128];
            for t in &self.at[g.landing(s, m).trailing_zeros() as usize] {
                if t.hits(s) {
                    let values = &self.weights[t.offset..t.offset + self.n];
                    for (v, w) in score.iter_mut().zip(values) {
                        *v += w;
                    }
                }
            }
            for k in 0..self.n {
                if score[k] > best[k] {
                    best[k] = score[k];
                    selected[k] = m;
                }
            }
        }
        let mut out = [0; crate::game::Moves::MOST];
        for (i, &m) in selected[..self.n].iter().enumerate() {
            out[m as usize] |= 1 << i;
        }
        out
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum Selector {
    Expert(usize),
    Split(usize, Box<Selector>, Box<Selector>),
    Phases,
    Midpoint,
    Random(u64),
}
// A split below 43 asks whether occupancy is at least the given count.
// Higher indices test whether any legal move activates the named template.
impl Selector {
    pub fn text(&self) -> String {
        match self {
            Self::Expert(i) => format!("e{i}"),
            Self::Split(i, a, b) => format!("s{i} {} {}", a.text(), b.text()),
            Self::Phases => "phases".into(),
            Self::Midpoint => "mid".into(),
            Self::Random(k) => format!("r{k}"),
        }
    }
    pub fn parse(s: &str, n: usize, terms: usize) -> Option<Self> {
        fn node<'a>(
            it: &mut impl Iterator<Item = &'a str>,
            n: usize,
            t: usize,
            d: u8,
        ) -> Option<Selector> {
            if d > 12 {
                return None;
            }
            let token = it.next()?;
            if token == "phases" {
                return Some(Selector::Phases);
            }
            if token == "mid" {
                return Some(Selector::Midpoint);
            }
            let (op, x) = token.split_at_checked(1)?;
            Some(match op {
                "e" => Selector::Expert(x.parse::<usize>().ok().filter(|&i| i < n)?),
                "r" => Selector::Random(x.parse().ok()?),
                "s" => Selector::Split(
                    x.parse::<usize>().ok().filter(|&i| i < t + 43)?,
                    Box::new(node(it, n, t, d + 1)?),
                    Box::new(node(it, n, t, d + 1)?),
                ),
                _ => return None,
            })
        }
        let mut it = s.split_whitespace();
        let rule = node(&mut it, n, terms, 0)?;
        it.next().is_none().then_some(rule)
    }
    pub fn select(&self, d: &Dictionary, g: &Game, s: &State) -> usize {
        match self {
            Self::Expert(i) => *i,
            Self::Split(i, a, b) => if d.active(g, s, *i) { a } else { b }.select(d, g, s),
            Self::Phases => g.ply(s) as usize * d.n / g.cells(),
            Self::Midpoint => {
                if g.ply(s) as usize >= g.cells() / 2 {
                    d.n - 1
                } else {
                    0
                }
            }
            Self::Random(k) => crate::rng::Rng::of(*k, s.mine, s.theirs).below(d.n),
        }
    }
}
impl Dictionary {
    pub fn active(&self, g: &Game, s: &State, i: usize) -> bool {
        if i < 43 {
            return g.ply(s) as usize >= i;
        }
        let k = (i - 43) * self.n;
        g.moves(s).as_slice().iter().any(|&m| {
            let row = &self.at[g.landing(s, m).trailing_zeros() as usize];
            row.binary_search_by_key(&k, |e| e.offset)
                .is_ok_and(|j| row[j].hits(s))
        })
    }
    pub fn features(&self, g: &Game, s: &State) -> Vec<bool> {
        let mut hits = vec![false; 43 + self.weights.len() / self.n];
        hits[..=g.ply(s) as usize].fill(true);
        for &m in g.moves(s).as_slice() {
            for e in &self.at[g.landing(s, m).trailing_zeros() as usize] {
                if e.hits(s) {
                    hits[43 + e.offset / self.n] = true
                }
            }
        }
        hits
    }
}

impl Dictionary {
    /// Emit the identities of already learned templates at one candidate.
    /// This reads the current observation without playing the move.
    pub fn active_at(&self, g: &Game, s: &State, m: u8, mut emit: impl FnMut(usize)) {
        for t in &self.at[g.landing(s, m).trailing_zeros() as usize] {
            if t.hits(s) {
                emit(t.offset / self.n)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;
    #[test]
    fn votes_preserve_order_and_first_tie_across_two_machine_words() {
        let mut ps = vec![Policy::default(); 100];
        for (i, p) in ps.iter_mut().enumerate().skip(1) {
            *p = Policy::from_text(&format!("move-term {} 0 0,1,8\n", i % 2)).unwrap()
        }
        let d = Dictionary::new(&C4, &ps);
        let s = C4.start();
        let v = d.votes(&C4, &s);
        assert_eq!(v[0].count_ones(), 50);
        assert_eq!(v[6].count_ones(), 50);
        for i in 0..100 {
            let m = d.choose(&C4, &s, i);
            assert_eq!(m, if i % 2 == 1 { 6 } else { 0 });
            assert_ne!(v[m as usize] & (1 << i), 0)
        }
        assert!(d.active(&C4, &s, 43));
        let s = State {
            mine: 1 << 46,
            theirs: 0,
        };
        assert!(!d.active(&C4, &s, 43));
        for (i, b) in d.features(&C4, &s).into_iter().enumerate() {
            assert_eq!(b, d.active(&C4, &s, i));
        }
    }
    #[test]
    fn reject_unknown_selector_inputs() {
        for text in ["s44 e0 e1", "e2", "s1 e0", "e1 e0"] {
            assert!(Selector::parse(text, 2, 1).is_none())
        }
    }
}
