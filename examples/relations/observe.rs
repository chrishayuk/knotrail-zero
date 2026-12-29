//! Pure Direct observations. The incidence graph is supplied by the miner.
//! An input is either a cell or a pooled count of incident histograms.
use super::miner::{cells, flip, placements};
use knotrail_zero::{
    game::{State, C4},
    rng::Rng,
};

const MASK: u64 = 0x7f7f7f7f7f7f;
const CT: usize = 48;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Field {
    Raw(i8, i8, bool),
    Fixed(u8, bool),
    Coordinate(u8, bool),
    Around(i8, i8, u16),
    Other(u16),
    All(u16),
    Joined(u16),
}
impl Field {
    pub fn mirror(self) -> Self {
        use Field::*;
        match self {
            Raw(x, y, l) => Raw(-x, y, l),
            Around(x, y, t) => Around(-x, y, t),
            Fixed(i, l) => Fixed(i / 8 * 8 + 6 - i % 8, l),
            Coordinate(i, false) => Coordinate(6 - i, false),
            _ => self,
        }
    }
    pub fn read(self, b: &View, c: usize) -> u8 {
        use Field::*;
        let at = |dx: i8, dy: i8| {
            let x = (c % 8) as i8 + dx;
            let y = (c / 8) as i8 + dy;
            if (0..7).contains(&x) && (0..6).contains(&y) {
                (8 * y + x) as usize
            } else {
                CT
            }
        };
        match self {
            Raw(x, y, l) => b.raw[l as usize][at(x, y)],
            Fixed(i, l) => b.raw[l as usize][i as usize],
            Coordinate(i, vertical) => u8::from(if vertical { c / 8 } else { c % 8 } == i as usize),
            Around(x, y, t) => b.hist[t as usize][at(x, y)].min(3),
            Other(t) => (b.others[t as usize] - b.hist[t as usize][c] as u16).min(3) as u8,
            Joined(t) => b.joined[t as usize][c],
            All(t) => b.totals[t as usize].min(3) as u8,
        }
    }
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Bin {
    pub family: usize,
    pub arity: usize,
    pub us: usize,
    pub them: usize,
    pub open: Option<usize>,
}
pub struct Layout {
    pub duel: bool,
    pub fields: Vec<Field>,
    pub paths: Vec<(u16, u16, bool)>,
    offsets: Vec<Vec<(usize, usize)>>,
    pub bins: Vec<Bin>,
    pub edges: Vec<(u64, usize)>,
    // For each orbit class, index a histogram by its observed counts.
    lookup: Vec<[[[u16; 8]; 7]; 7]>,
}
pub struct View {
    raw: [[u8; CT + 1]; 2],
    hist: Vec<[u8; CT + 1]>,
    totals: Vec<u16>,
    others: Vec<u16>,
    pub legal: u64,
    joined: Vec<[u8; CT]>,
}
impl Layout {
    pub fn new(kind: &str, patterns: &[u64]) -> Self {
        let duel = kind.starts_with("duel-");
        let kind = kind.strip_prefix("duel-").unwrap_or(kind);
        let mut fields = vec![];
        let mut bins = vec![];
        let mut edges = vec![];
        let mut lookup = vec![];
        if kind == "abs" {
            for i in cells(MASK) {
                fields.push(Field::Fixed(i as u8, false));
                fields.push(Field::Fixed(i as u8, true));
            }
            for x in 0..7 {
                fields.push(Field::Coordinate(x, false));
            }
            for y in 0..6 {
                fields.push(Field::Coordinate(y, true));
            }
        } else if kind != "pool" {
            let r = match kind {
                "whole" => 6,
                "wide" => 4,
                _ => 3,
            };
            for l in [false, true] {
                for y in -5i8..=5 {
                    for x in -6i8..=6 {
                        if x.abs().max(y.abs()) <= r {
                            fields.push(Field::Raw(x, y, l));
                        }
                    }
                }
            }
        }
        let range = match kind {
            "abs" | "raw" | "whole" | "wide" => -1,
            "pool" | "center" | "links" => 0,
            "spread" | "noise" | "independent" | "contest" | "shuffled" | "mixed" | "joins" => 1,
            "extended" => 2,
            _ => panic!("unknown observations {kind}"),
        };
        if range >= 0 {
            assert!(!patterns.is_empty());
            let mut groups = Vec::new();
            for (i, &pattern) in patterns.iter().enumerate() {
                let k = pattern.count_ones() as usize;
                assert!((2..=6).contains(&k));
                let key = (k, if kind == "independent" { i } else { 0 });
                let family = groups.iter().position(|&g| g == key).unwrap_or_else(|| {
                    groups.push(key);
                    let mut ix = [[[0; 8]; 7]; 7];
                    for (us, r) in ix.iter_mut().enumerate().take(k + 1) {
                        for (them, s) in r.iter_mut().enumerate().take(k - us + 1) {
                            for open in (0..=k - us - them).map(Some).chain([None]) {
                                s[open.unwrap_or(7)] = bins.len() as u16;
                                bins.push(Bin {
                                    family: key.1,
                                    arity: k,
                                    us,
                                    them,
                                    open,
                                });
                            }
                        }
                    }
                    lookup.push(ix);
                    groups.len() - 1
                });
                for m in [pattern, flip(pattern)]
                    .into_iter()
                    .take(1 + usize::from(flip(pattern) != pattern))
                {
                    for a in placements(m) {
                        edges.push((a, family));
                    }
                }
            }
            if matches!(kind, "noise" | "shuffled") {
                let mut rng = Rng::new(307012);
                let mut map = cells(MASK).collect::<Vec<_>>();
                let mut permute = |v: &mut Vec<usize>| {
                    for i in (1..v.len()).rev() {
                        v.swap(i, rng.below(i + 1));
                    }
                };
                permute(&mut map);
                for (m, _) in &mut edges {
                    if kind == "noise" {
                        permute(&mut map);
                    }
                    *m = cells(*m).map(|i| 1 << map[i - i / 8]).sum();
                }
            }
            for t in 0..bins.len() as u16 {
                for y in -range..=range {
                    for x in -range..=range {
                        fields.push(Field::Around(x, y, t));
                    }
                }
                if kind == "contest" || kind == "mixed" {
                    fields.push(Field::Other(t));
                    fields.push(Field::All(t));
                }
            }
        }
        let mut paths = vec![];
        let mut offsets = vec![];
        if matches!(kind, "mixed" | "links" | "joins") {
            offsets.resize(bins.len(), Vec::new());
            // Count ordered pairs of distinct incident edges meeting on a
            // different vacant cell. Weighting is learned for all role counts.
            for (first, left) in bins.iter().enumerate() {
                if left.us + left.them + 2 > left.arity || left.open.is_some() {
                    continue;
                }
                for (second, right) in bins.iter().enumerate() {
                    if right.us + right.them >= right.arity || right.open.is_some() {
                        continue;
                    }
                    let n = paths.len();
                    offsets[first].push((second, n));
                    for available in [false, true] {
                        fields.push(Field::Joined(paths.len() as u16));
                        paths.push((first as u16, second as u16, available));
                    }
                }
            }
        }
        assert!(fields.len() < u16::MAX as usize);
        Self {
            duel,
            fields,
            paths,
            offsets,
            bins,
            edges,
            lookup,
        }
    }
    /// Interventions occur on the private diagnostic interpreter, after
    /// fitting. Inputs and readouts keep their original addresses.
    pub fn disconnect(&mut self, what: &str) {
        match what {
            "all" => self.edges.clear(),
            "second" => self.offsets.iter_mut().for_each(Vec::clear),
            identity => {
                let pattern = u64::from_str_radix(identity, 16).unwrap();
                let before = self.edges.len();
                self.edges.retain(|&(m, _)| {
                    !placements(pattern)
                        .chain(placements(flip(pattern)))
                        .any(|x| m == x)
                });
                assert!(before > self.edges.len());
            }
        }
    }
    pub fn view(&self) -> View {
        View {
            raw: [[0; CT + 1]; 2],
            hist: vec![[0; CT + 1]; self.bins.len()],
            totals: vec![0; self.bins.len()],
            others: vec![0; self.bins.len()],
            legal: 0,
            joined: vec![[0; CT]; self.paths.len()],
        }
    }
    pub fn observe(&self, s: &State, b: &mut View) {
        b.legal = C4
            .moves(s)
            .as_slice()
            .iter()
            .map(|&c| C4.landing(s, c))
            .sum();
        b.raw[0][CT] = 3;
        for i in cells(MASK) {
            let bit = 1 << i;
            b.raw[0][i] = u8::from(s.mine & bit != 0) + 2 * u8::from(s.theirs & bit != 0);
            b.raw[1][i] = u8::from(b.legal & bit != 0);
        }
        b.hist.fill([0; CT + 1]);
        b.totals.fill(0);
        b.others.fill(0);
        for &(mask, f) in &self.edges {
            let a = (s.mine & mask).count_ones() as usize;
            let c = (s.theirs & mask).count_ones() as usize;
            let l = (b.legal & mask).count_ones() as usize;
            let codes = &self.lookup[f][a][c];
            for t in [codes[l], codes[7]] {
                let j = t as usize;
                b.totals[j] += 1;
                b.others[j] += l as u16;
                for i in cells(mask) {
                    b.hist[j][i] += 1;
                }
            }
        }
        if self.paths.is_empty() {
            return;
        }
        b.joined.fill([0; CT]);
        let vacant = MASK & !(s.mine | s.theirs);
        for &(mask, f) in &self.edges {
            let here = mask & b.legal;
            if here == 0 {
                continue;
            }
            let first = self.lookup[f][(s.mine & mask).count_ones() as usize]
                [(s.theirs & mask).count_ones() as usize][7] as usize;
            for c in cells(here) {
                for j in cells((mask & vacant) ^ (1 << c)) {
                    let available = b.raw[1][j] as usize;
                    for &(second, start) in &self.offsets[first] {
                        let count = b.hist[second][j] - u8::from(first == second);
                        let dest = &mut b.joined[start + available][c];
                        *dest = (*dest + count).min(3);
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reflection_equivariance_and_totals() {
        // Synthetic, variable-arity, asymmetric shapes.
        for kind in [
            "raw",
            "center",
            "spread",
            "contest",
            "independent",
            "abs",
            "extended",
            "links",
            "mixed",
        ] {
            let layout = Layout::new(kind, &[0x102, 0x40102]);
            let mut a = layout.view();
            let mut b = layout.view();
            for s in ["", "1030420445", "12345665432"] {
                let state = crate::board(s);
                let other = s
                    .bytes()
                    .map(|x| char::from(b'6' - (x - b'0')))
                    .collect::<String>();
                layout.observe(&state, &mut a);
                layout.observe(&crate::board(&other), &mut b);
                assert_eq!(
                    a.totals.iter().map(|&x| x as usize).sum::<usize>(),
                    layout.edges.len() * 2
                );
                for c in cells(a.legal) {
                    let opposite = c / 8 * 8 + 6 - c % 8;
                    for &f in &layout.fields {
                        let y = f.read(&a, c);
                        assert!(y < 4);
                        assert_eq!(y, f.mirror().read(&b, opposite), "{kind} {f:?}");
                    }
                }
            }
        }
    }
    #[test]
    fn pooled_instances_and_incidence() {
        let l = Layout::new("pool", &[0x103]);
        let mut b = l.view();
        l.observe(&State::default(), &mut b);
        for (i, bin) in l.bins.iter().enumerate() {
            let degree = b.hist[i].iter().map(|&x| x as u16).sum::<u16>();
            assert_eq!(degree, bin.arity as u16 * b.totals[i]);
            if bin.us + bin.them > 0 {
                assert_eq!(degree, 0);
            }
        }
    }
}
