//! Reuse the DISCOVER dictionary to form new static relations. No successor
//! boards in the Direct feature evaluator. Offline labels use only C4 rules.
use super::*;
use std::io::Write;
type Bin = [u8; 3];
fn bits(mut mask: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if mask == 0 {
            return None;
        }
        let x = mask & mask.wrapping_neg();
        mask ^= x;
        Some(x)
    })
}
fn col(x: u64) -> usize {
    x.trailing_zeros() as usize % 8
}
fn geometry() -> Vec<u64> {
    let mut patterns = std::collections::BTreeSet::new();
    let bytes = include_bytes!("../../results/championship2/compact.bin");
    let end = bytes.iter().position(|b| *b == b'\n').unwrap();
    let n: usize = std::str::from_utf8(&bytes[..end])
        .unwrap()
        .split_whitespace()
        .nth(2)
        .unwrap()
        .parse()
        .unwrap();
    for chunk in bytes[end + 1..].chunks_exact(8).take(n) {
        let m = u64::from_le_bytes(chunk.try_into().unwrap());
        let w = bits(m).map(col).max().unwrap();
        let h = m.ilog2() as usize / 8;
        let reflected = bits(m)
            .map(|p| 1u64 << (p.trailing_zeros() as usize / 8 * 8 + w - col(p)))
            .sum::<u64>();
        for y in 0..6 - h {
            for x in 0..7 - w {
                for shape in [m, reflected] {
                    patterns.insert(shape << (x + 8 * y));
                }
            }
        }
    }
    patterns.into_iter().collect()
}
fn bins(geom: &[u64]) -> Vec<Bin> {
    let n = geom[0].count_ones() as u8;
    assert!(geom.iter().all(|x| x.count_ones() == n as u32));
    let mut out = vec![];
    for a in 0..n {
        for b in 0..n - a {
            for c in 1..=n - a - b {
                out.push([a, b, c]);
            }
        }
    }
    out
}
const OPS: usize = 6;
#[derive(Default, Clone)]
struct Pool {
    freq: [u8; 7],
    links: [u64; 7],
    incidents: Vec<u64>,
}
impl Pool {
    fn add(&mut self, land: u64) {
        self.incidents.push(land);
        for x in bits(land) {
            self.freq[col(x)] += 1;
            self.links[col(x)] |= land ^ x;
        }
    }
    fn read(&self, op: usize) -> [u8; 7] {
        match op {
            0 => self.freq,
            1 => self.links.map(|x| x.count_ones() as u8),
            // Remove one key, then group/reduce again. Which player, bin,
            // statistic and threshold (if any) are relevant are learned.
            2 | 3 => std::array::from_fn(|i| {
                let mut out = [0u64; 7];
                for &edge in &self.incidents {
                    if edge & (0x010101010101 << i) == 0 {
                        for x in bits(edge) {
                            out[col(x)] |= edge ^ x
                        }
                    }
                }
                if op == 2 {
                    out.into_iter().map(u64::count_ones).max().unwrap() as u8
                } else {
                    out.into_iter().fold(0, |acc, x| acc | x).count_ones() as u8
                }
            }),
            4 | 5 => std::array::from_fn(|i| {
                let adj = self.links[i];
                let mut reach = 0;
                for q in bits(adj) {
                    reach |= self.links[col(q)]
                }
                if op == 4 {
                    (reach & adj).count_ones() as u8
                } else {
                    (reach & !adj).count_ones() as u8
                }
            }),
            _ => unreachable!(),
        }
    }
}
struct Dictionary {
    geom: Vec<u64>,
    bins: Vec<Bin>,
}
impl Dictionary {
    fn new() -> Self {
        let geom = geometry();
        let bins = bins(&geom);
        Self { geom, bins }
    }
    fn observe(&self, s: State, used: Option<&[usize]>) -> Vec<Pool> {
        let mut pools = vec![Pool::default(); self.bins.len()];
        let legal = C4
            .moves(&s)
            .as_slice()
            .iter()
            .map(|&a| C4.landing(&s, a))
            .sum::<u64>();
        for &edge in &self.geom {
            let mask = edge & legal;
            if mask == 0 {
                continue;
            }
            let id = [
                (edge & s.mine).count_ones() as u8,
                (edge & s.theirs).count_ones() as u8,
                mask.count_ones() as u8,
            ];
            let k = self.bins.binary_search(&id).unwrap();
            if used.is_none_or(|list| list.contains(&k)) {
                pools[k].add(mask)
            }
        }
        pools
    }
}
fn episode(s: State, depth: u8, mut lo: i8, hi: i8) -> i8 {
    if let Some(v) = C4.outcome(&s) {
        return v as i8;
    }
    if depth == 0 {
        return 0;
    }
    let mut best = -2;
    for &a in C4.moves(&s).as_slice() {
        let y = -episode(C4.play(&s, a), depth - 1, -hi, -lo);
        best = best.max(y);
        lo = lo.max(y);
        if lo >= hi {
            break;
        }
    }
    best
}
fn describe() {
    let d = Dictionary::new();
    for [a, b, c] in d.bins {
        println!("{a} {b} {c}")
    }
}
fn evidence() {
    let d = Dictionary::new();
    let mut actor = Engine::new(Role::Direct);
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in io::stdin().lock().lines() {
        let line = row.unwrap();
        let s = parse(&line).unwrap();
        let z = actor.scores(&s, true);
        let mut order = [0u8, 1, 2, 3, 4, 5, 6];
        order.sort_by(|&a, &b| z[b as usize].partial_cmp(&z[a as usize]).unwrap());
        let n = z.iter().filter(|s| s.is_finite()).count();
        assert!(n > 0);
        out.write_all(&[n as u8]).unwrap();
        out.write_all(&order).unwrap();
        let mut y = [0u8; 7];
        for &a in C4.moves(&s).as_slice() {
            y[a as usize] = (2 - episode(C4.play(&s, a), 5, -2, 2)) as u8;
        }
        out.write_all(&y).unwrap();
        for pool in d.observe(s, None) {
            for op in 0..OPS {
                out.write_all(&pool.read(op)).unwrap()
            }
        }
    }
}
pub(super) fn run(args: &[String]) {
    match args[0].as_str() {
        "bins" => describe(),
        "evidence" => evidence(),
        "proof" | "act" | "cost" | "uct" => play(args),
        _ => panic!("unknown relational experiment"),
    }
}
struct Revision {
    d: Dictionary,
    steps: Vec<[usize; 3]>,
    used: Vec<usize>,
    actor: Engine,
}
impl Revision {
    fn load(code: &str) -> Self {
        let d = Dictionary::new();
        let mut used = vec![];
        let mut steps = vec![];
        if code != "-" {
            for row in code.split(';') {
                let step: [usize; 3] = row
                    .split(',')
                    .map(|v| v.parse().unwrap())
                    .collect::<Vec<_>>()
                    .try_into()
                    .unwrap();
                assert!(step[1] <= 2);
                for k in [step[0], step[2]]
                    .into_iter()
                    .take(1 + usize::from(step[1] != 0))
                {
                    let ix = k / OPS % d.bins.len();
                    if !used.contains(&ix) {
                        used.push(ix)
                    }
                }
                steps.push(step);
            }
        }
        Self {
            d,
            steps,
            used,
            actor: Engine::new(Role::Direct),
        }
    }
    fn act(&mut self, s: State, compiled: bool) -> u8 {
        let z = self.actor.scores(&s, true);
        let mut permit = z
            .iter()
            .enumerate()
            .map(|(i, v)| (v.is_finite() as u8) << i)
            .sum::<u8>();
        if permit.count_ones() > 1 && !self.steps.is_empty() {
            let count = OPS * self.d.bins.len();
            let pool = compiled.then(|| self.d.observe(s, Some(&self.used)));
            let read = |id: usize| {
                let x = id / OPS % self.d.bins.len();
                let q = if let Some(w) = &pool {
                    w[x].read(id % OPS)
                } else {
                    self.d.observe(s, None)[x].read(id % OPS)
                };
                let t = (id / count % 6 + 1) as u8;
                let reverse = id >= 6 * count;
                q.iter()
                    .enumerate()
                    .map(|(i, &v)| u8::from((v >= t) ^ reverse) << i)
                    .sum::<u8>()
            };
            for &[a, op, b] in &self.steps {
                let mut m = read(a);
                if op != 0 {
                    let y = read(b);
                    m = if op == 1 { m & y } else { m | y }
                }
                if permit & m != 0 {
                    permit &= m
                }
            }
        }
        let mut a = permit.trailing_zeros() as usize;
        for i in a + 1..7 {
            if permit & (1 << i) != 0 && z[i] > z[a] {
                a = i
            }
        }
        a as u8
    }
    // A disproof carries a legal draw/loss. An incomplete search cannot count as a win.
    fn verify(
        &mut self,
        s: State,
        budget: &mut usize,
        memo: &mut std::collections::HashSet<State>,
        line: &mut String,
    ) -> char {
        if memo.contains(&s) {
            return 'W';
        }
        if *budget == 0 {
            return '?';
        }
        *budget -= 1;
        let len = line.len();
        let a = self.act(s, true);
        line.push(char::from(b'0' + a));
        let child = C4.play(&s, a);
        if let Some(y) = C4.outcome(&child) {
            if y < 0. {
                line.truncate(len);
                return 'W';
            }
            return 'D';
        }
        for &b in C4.moves(&child).as_slice() {
            let next = C4.play(&child, b);
            line.push(char::from(b'0' + b));
            if let Some(y) = C4.outcome(&next) {
                return if y < 0. { 'L' } else { 'D' };
            }
            let result = self.verify(next, budget, memo, line);
            if result != 'W' {
                return result;
            }
            line.truncate(len + 1);
        }
        memo.insert(s);
        line.truncate(len);
        'W'
    }
}
fn play(args: &[String]) {
    let mut r = Revision::load(&args[1]);
    let input = io::stdin();
    let lines = input.lock().lines().map(Result::unwrap);
    if args[0] == "cost" {
        let states: Vec<_> = lines.map(|line| parse(&line).unwrap()).collect();
        let mut expected = vec![];
        for mode in [true, false, false, true] {
            let start = cpu();
            let got = states.iter().map(|&s| r.act(s, mode)).collect::<Vec<_>>();
            let time = (cpu() - start) / states.len() as f64;
            if expected.is_empty() {
                expected = got
            } else {
                assert_eq!(expected, got)
            }
            println!("{mode} {time}");
        }
        return;
    }
    for line in lines {
        if args[0] == "uct" {
            let (seed, row) = line.split_once(' ').unwrap();
            let s = parse(row).unwrap();
            let mut search = tree::Search::new(
                C4,
                s,
                tree::Leaf::Rollout,
                tree::Config::new(100),
                rng::Rng::new(seed.parse().unwrap()),
            );
            search.run();
            println!("{}", search.best().0);
            continue;
        }
        let s = parse(&line).unwrap();
        if args[0] == "proof" {
            let mut budget = 4096;
            let mut suffix = String::new();
            let answer = r.verify(
                s,
                &mut budget,
                &mut std::collections::HashSet::new(),
                &mut suffix,
            );
            if answer == '?' {
                suffix.clear()
            }
            println!("{line} {answer} {} {suffix}", 4096 - budget)
        } else {
            println!("{}", r.act(s, true));
        }
    }
}

#[test]
fn rediscovered_layout() {
    let d = Dictionary::new();
    assert_eq!(d.geom.len(), 69);
    let f = include_str!("../../results/discover/fitted.csv")
        .lines()
        .find(|s| s.contains(",full,"))
        .unwrap()
        .split(',')
        .nth(2)
        .unwrap()
        .split('-')
        .map(|s| s.parse::<u8>().unwrap())
        .collect::<Vec<_>>();
    let k = d.bins.binary_search(&[f[2], f[3], f[4]]).unwrap();
    let mut actor = Engine::new(Role::Direct);
    for seq in ["13402631126055463", "21531466406041501506", "103"] {
        let s = parse(seq).unwrap();
        let z = actor.scores(&s, false);
        let data = d.observe(s, None)[k].read(f[0] as usize);
        let filtered: [f32; 7] = std::array::from_fn(|i| {
            if data[i] >= f[6] {
                z[i]
            } else {
                f32::NEG_INFINITY
            }
        });
        let expected = if filtered.iter().any(|x| x.is_finite()) {
            filtered
        } else {
            z
        };
        assert_eq!(expected, actor.scores(&s, true));
    }
}
