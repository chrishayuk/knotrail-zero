//! EARLY-EXIT. Skip work without changing what the controller remembers.
//! The original shortcut in the parent module stays as the negative control.
//! Thresholds see calibration self-play only. Every measurement is elsewhere.
use super::*;
mod measure;
#[cfg(test)]
mod tests;

const FULL: usize = 4;
const LEGACY: usize = 7;
const SMALL: usize = 8;
const EXIT: usize = 10;
const FIRST: usize = 11;
const EXACT: usize = 12;
/// Name and identity. Below ten the identity is a row of `METHODS`.
const ARMS: [(&str, usize); 6] = [
    ("full", FULL),
    ("legacy", LEGACY),
    ("exit", EXIT),
    ("first", FIRST),
    ("small", SMALL),
    ("exact", EXACT),
];
const LIMIT: f64 = 0.01;
const CALIBRATION: u64 = 1901001;
const HOLDOUT: u64 = 1902001;
const EPISODES: usize = 12000;

fn source() -> Dirs {
    Dirs {
        work: "work/generalise".into(),
        out: "results/generalise".into(),
    }
}
struct Quick {
    a: Suite,
    // The original selector only ever names these two.
    early: [CompiledPolicy; 2],
    // One row of five specialist weights per template.
    weights: Vec<[f64; NONE]>,
    exit: f64,
    first: f64,
}
impl Quick {
    fn new(seed: u64, exit: f64, first: f64) -> Self {
        let a = Suite::new(&source(), seed);
        let early = [0, 1].map(|i| a.bank.ps[i].compile(&C4));
        let ps = &a.bank.ps;
        let weights = (0..ps[4].terms.len())
            .map(|i| std::array::from_fn(|j| ps[j].terms.get(i).map_or(0., |t| t.weight)))
            .collect();
        Self {
            a,
            early,
            weights,
            exit,
            first,
        }
    }
    fn load(d: &Dirs, seed: u64) -> Self {
        let text = fs::read_to_string(format!("{}/thresholds.txt", d.out)).unwrap();
        let row: Vec<f64> = text
            .lines()
            .skip(1)
            .map(|l| l.split_whitespace().map(|v| v.parse().unwrap()).collect())
            .find(|r: &Vec<f64>| r[0] == seed as f64)
            .unwrap();
        Self::new(seed, row[1], row[2])
    }
    fn rule(&self) -> &Rule {
        &self.a.rules[FULL]
    }
    fn old(&self, x: State) -> usize {
        self.a.bank.old.select(&self.a.bank.dict, &C4, &x)
    }
    /// The complete selector, given the original choice already made. The
    /// templates that a move activates are found once and serve the votes as
    /// well as the scores. Additions keep the order of `Rule::pick`, so that
    /// the result is the same to the bit.
    fn full(&self, x: State, old: usize, last: usize) -> (u8, usize) {
        let dict = &self.a.bank.dict;
        let mut ids = Vec::with_capacity(256);
        let mut ends = [(0, 0); 7];
        let mut best = [(f64::NEG_INFINITY, 0u8); NONE];
        for &m in C4.moves(&x).as_slice() {
            let start = ids.len();
            let mut sums = [0.; NONE];
            dict.active_at(&C4, &x, m, |i| {
                ids.push(i);
                for (s, w) in sums.iter_mut().zip(&self.weights[i]) {
                    *s += w
                }
            });
            ends[m as usize] = (start, ids.len());
            for (b, s) in best.iter_mut().zip(sums) {
                if s > b.0 {
                    *b = (s, m)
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
        } = self.rule();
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
    fn vote(&self, i: usize, x: State) -> u8 {
        match self.early.get(i) {
            Some(p) => fast(p, x).0,
            None => self.a.bank.dict.choose(&C4, &x, i),
        }
    }
    /// The controller after a move that `old` proposes. The full rule keeps
    /// the previous one if it proposes the same move, and otherwise takes `old`.
    fn owner(&self, x: State, m: u8, old: usize, last: usize) -> usize {
        if last != NONE && last != old && self.vote(last, x) == m {
            last
        } else {
            old
        }
    }
    fn exit(&self, x: State, last: usize, threshold: f64) -> (u8, usize, bool) {
        let old = self.old(x);
        let (m, gap) = fast(&self.early[old], x);
        if gap >= threshold {
            return (m, self.owner(x, m, old, last), true);
        }
        let (m, k) = self.full(x, old, last);
        (m, k, false)
    }
    /// The small policy cannot see who proposes its move. Its controller is a
    /// guess (nothing has changed), so calibration judges the guess as well.
    fn first(&self, x: State, last: usize, threshold: f64) -> (u8, usize, bool) {
        let (m, gap) = fast(&self.a.compact, x);
        if gap >= threshold {
            let k = if last == NONE { self.old(x) } else { last };
            return (m, k, true);
        }
        let (m, k) = self.full(x, self.old(x), last);
        (m, k, false)
    }
    fn act(&self, id: usize, x: State, last: usize) -> (u8, usize, bool) {
        match id {
            EXIT => self.exit(x, last, self.exit),
            FIRST => self.first(x, last, self.first),
            EXACT => {
                let (m, k) = self.full(x, self.old(x), last);
                (m, k, false)
            }
            i => self.a.decision(i, x, last),
        }
    }
    /// Could this decision differ from the full one now or later? With no
    /// carry bonus the controller has no effect on any move.
    fn unsafe_(&self, got: (u8, usize), want: (u8, usize)) -> bool {
        got.0 != want.0 || self.rule().carry != 0. && got.1 != want.1
    }
}
/// A decision of the full selector in self-play.
struct Example {
    x: State,
    last: usize,
    want: (u8, usize),
}
fn read_boards(path: &str) -> HashSet<State> {
    fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(|l| {
            let (a, b) = l.split_once(' ').unwrap();
            canonical(State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            })
        })
        .collect()
}
/// Every root that an earlier study recorded, in canonical form.
fn recorded() -> HashSet<State> {
    let word = |b: &[u8]| u64::from_le_bytes(b.try_into().unwrap());
    fs::read("work/continue/exclude")
        .unwrap()
        .chunks(16)
        .map(|r| State {
            mine: word(&r[..8]),
            theirs: word(&r[8..]),
        })
        .collect()
}
/// Self-play of the full selector as in the original fit, one row per game.
/// Boards seen before, also in a mirror, are played but not sampled.
fn episodes(
    q: &Quick,
    key: u64,
    seed: u64,
    count: usize,
    blocked: &[&HashSet<State>],
) -> Vec<Vec<Example>> {
    let mut rng = Rng::of(key, seed, 1);
    let mut seen = HashSet::new();
    let mut out = vec![];
    for mut x in starts(&C4, Kind::Random, &[], count, rng.draw()) {
        let mut owners = [NONE; 2];
        let mut rows = vec![];
        for j in 0..16 {
            let last = owners[j % 2];
            let (mut m, k) = q.rule().act(&q.a.bank, x, last);
            let id = canonical(x);
            if blocked.iter().all(|b| !b.contains(&id)) && seen.insert(id) {
                rows.push(Example {
                    x,
                    last,
                    want: (m, k),
                })
            }
            owners[j % 2] = k;
            if rng.below(5) == 0 {
                let moves = C4.moves(&x);
                m = moves.m[rng.below(moves.n as usize)];
                owners[j % 2] = NONE
            }
            x = C4.play(&x, m);
            if C4.outcome(&x).is_some() {
                break;
            }
        }
        out.push(rows)
    }
    out
}
fn save_boards(d: &Dirs, name: &str, seed: u64, games: &[Vec<Example>]) {
    let path = format!("{}/{name}-{seed}", d.work);
    let mut f = BufWriter::new(fs::File::create(path).unwrap());
    for e in games.iter().flatten() {
        writeln!(f, "{} {}", e.x.mine, e.x.theirs).unwrap()
    }
}
/// One-sided 95% Wilson bound on a rate.
fn upper(errors: usize, n: usize) -> f64 {
    let (n, z) = (n as f64, 1.6448536269514722);
    let p = errors as f64 / n;
    let square = z * z / n;
    (p + square / 2. + z * (p * (1. - p) / n + square / (4. * n)).sqrt()) / (1. + square)
}
/// The widest coverage whose bound, and not only its rate, meets the limit.
/// A group of tied margins is never split.
fn widest(rows: &mut [(f64, bool)]) -> (f64, usize, usize) {
    rows.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut result = (f64::MAX, 0, 0);
    let mut errors = 0;
    for (i, &(gap, bad)) in rows.iter().enumerate() {
        errors += usize::from(bad);
        let ends = rows.get(i + 1).is_none_or(|r| r.0 < gap);
        if ends && upper(errors, i + 1) <= LIMIT {
            result = (gap, i + 1, errors)
        }
    }
    result
}
fn calibrate_all(d: &Dirs, threads: usize) {
    let used = recorded();
    let rows = par::map(&ALL, threads, |_, &seed| {
        // Zero always takes the shortcut, so its proposal can be judged.
        let q = Quick::new(seed, 0., 0.);
        let games = episodes(&q, CALIBRATION, seed, EPISODES, &[&used]);
        save_boards(d, "calibration", seed, &games);
        let mut exit = vec![];
        let mut first = vec![];
        for e in games.iter().flatten() {
            let old = q.old(e.x);
            let gap = fast(&q.early[old], e.x).1;
            let (m, k, _) = q.exit(e.x, e.last, 0.);
            exit.push((gap, q.unsafe_((m, k), e.want)));
            let gap = fast(&q.a.compact, e.x).1;
            let (m, k, _) = q.first(e.x, e.last, 0.);
            first.push((gap, q.unsafe_((m, k), e.want)));
        }
        (exit.len(), widest(&mut exit), widest(&mut first))
    });
    let mut out = log(d, "calibration", "seed method examples accepted unsafe");
    let mut cuts = log(d, "thresholds", "seed exit first");
    for (seed, (n, a, b)) in ALL.iter().zip(rows) {
        for (name, (_, taken, bad)) in [("exit", a), ("first", b)] {
            writeln!(out, "{seed} {name} {n} {taken} {bad}").unwrap()
        }
        writeln!(cuts, "{seed} {} {}", a.0, b.0).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize, stage: &str, args: &[String]) {
    match stage {
        "early-calibrate" => calibrate_all(d, threads),
        "early-bench" => measure::bench(d),
        "early-profile" => measure::profile(d),
        "early-holdout" => measure::holdout(d, threads),
        "early-games" => measure::matches(d, threads),
        "early-panels" => measure::panels(d, threads),
        "early-play" => {
            let q = Quick::load(d, arg(args, "seed", 101));
            let name = arg(args, "method", String::from("exit"));
            let id = ARMS.iter().find(|a| a.0 == name).expect("unknown method").1;
            let mut x = C4.start();
            for c in arg(args, "moves", String::new()).bytes() {
                assert!(
                    (b'1'..=b'7').contains(&c) && C4.moves(&x).as_slice().contains(&(c - b'1'))
                );
                x = C4.play(&x, c - b'1');
                assert!(C4.outcome(&x).is_none())
            }
            let last = arg(args, "owner", NONE);
            assert!(last <= NONE);
            let (m, k, short) = q.act(id, x, last);
            println!("column {} owner {k} shortcut {short}", m + 1);
        }
        _ => panic!("unknown EARLY-EXIT stage"),
    }
}
