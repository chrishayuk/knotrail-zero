//! Recover action choices from successful continuations. Learn pure exceptions
//! inside a routing address. Unresolved leaves always defer to A+B.
use super::*;
pub(super) const DEFAULT: u8 = 10;
const FULL: usize = 64;
pub(super) fn active(p: &Shared, n: Node) -> Vec<u32> {
    let mut bits = vec![n.k as u32];
    let mut seen = [false; 7];
    for (j, &(m, _)) in n.c.solos.iter().enumerate() {
        let mask =
            n.c.solos
                .iter()
                .enumerate()
                .filter(|(_, a)| a.0 == m)
                .map(|(i, _)| 1 << i)
                .sum::<u32>();
        bits.push(32 + 32 * j as u32 + mask);
        if seen[m as usize] {
            continue;
        }
        seen[m as usize] = true;
        for (r, x) in [n.x, n.x.turned()].iter().enumerate() {
            p.a.b
                .dict
                .active_at(&C4, x, m, |i| bits.push((256 + 16 * i + 2 * j + r) as u32))
        }
    }
    bits.sort_unstable();
    bits.dedup();
    bits
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub(super) enum RuleTree {
    Use(u8),
    Test(u32, Box<[RuleTree; 2]>),
}
use RuleTree::{Test, Use};
impl RuleTree {
    fn get(&self, bits: &[u32]) -> u8 {
        match self {
            Use(v) => *v,
            Test(q, children) => children[usize::from(bits.binary_search(q).is_ok())].get(bits),
        }
    }
    fn write(&self, f: &mut String) {
        match self {
            Use(v) => f.push_str(&format!(" {v}")),
            Test(q, c) => {
                f.push_str(&format!(" {}", q + 11));
                c[0].write(f);
                c[1].write(f)
            }
        }
    }
    fn read<'a>(tokens: &mut impl Iterator<Item = &'a str>) -> Self {
        let v = tokens.next().unwrap().parse::<u32>().unwrap();
        if v < 11 {
            Use(v as u8)
        } else {
            Test(v - 11, Box::new([Self::read(tokens), Self::read(tokens)]))
        }
    }
    fn sizes(&self) -> (usize, usize) {
        match self {
            Use(_) => (0, 0),
            Test(_, c) => {
                let (a, b) = c[0].sizes();
                let (x, y) = c[1].sizes();
                (1 + a + x, 1 + b.max(y))
            }
        }
    }
}
type Counts = [u32; 11];
type Sample<'a> = (&'a [u32], u8);
fn purity(c: &Counts) -> u64 {
    let n = c.iter().sum::<u32>() as u64;
    c.iter().map(|&x| u64::from(x) * u64::from(x)).sum::<u64>() * 1_000_000 / n
}
pub(super) fn grow(rows: &[Sample], limit: usize, votes: bool, min: usize) -> RuleTree {
    let label = rows[0].1;
    if rows.len() < min {
        return Use(DEFAULT);
    }
    if rows.iter().all(|r| r.1 == label) {
        return Use(label);
    }
    if limit == 0 {
        return Use(DEFAULT);
    }
    let mut counts = BTreeMap::<u32, Counts>::new();
    let mut all = [0; 11];
    for &(bits, v) in rows {
        all[v as usize] += 1;
        for &q in bits {
            if votes && q >= 256 {
                break;
            }
            counts.entry(q).or_default()[v as usize] += 1
        }
    }
    let mut selected = None;
    let mut best = 0;
    for (q, right) in counts {
        if right == all {
            continue;
        }
        let left = std::array::from_fn(|i| all[i] - right[i]);
        let score = purity(&left) + purity(&right);
        if score > best {
            best = score;
            selected = Some(q)
        }
    }
    let Some(q) = selected else {
        return Use(DEFAULT);
    };
    let (yes, no): (Vec<_>, Vec<_>) = rows
        .iter()
        .copied()
        .partition(|(bits, _)| bits.binary_search(&q).is_ok());
    let left = grow(&no, limit - 1, votes, min);
    let right = grow(&yes, limit - 1, votes, min);
    if left == right {
        left
    } else {
        Test(q, Box::new([left, right]))
    }
}
pub(super) struct Model {
    base: Plan,
    pub(super) rules: Vec<RuleTree>,
}
impl Model {
    pub(super) fn empty() -> Self {
        Self {
            base: ab(),
            rules: vec![Use(DEFAULT); CELLS],
        }
    }
    pub(super) fn act(&self, n: Node, bits: impl FnOnce() -> Vec<u32>) -> Move {
        let leaf = match &self.rules[n.c.key] {
            Use(v) => *v,
            t => t.get(&bits()),
        };
        if leaf == DEFAULT {
            self.base.act(&n.c)
        } else {
            pick(&n.c, leaf)
        }
    }
    pub(super) fn direct(&self, p: &Shared, n: Node) -> Move {
        self.act(n, || active(p, n))
    }
    pub(super) fn text(&self) -> String {
        let mut text = String::from("exceptions-v1\n");
        for (i, t) in self.rules.iter().enumerate() {
            if *t == Use(DEFAULT) {
                continue;
            }
            text.push_str(&i.to_string());
            t.write(&mut text);
            text.push('\n')
        }
        text
    }
    pub(super) fn read(path: &str) -> Self {
        let text = fs::read_to_string(path).unwrap();
        let mut rows = text.lines();
        assert_eq!(rows.next(), Some("exceptions-v1"));
        let mut m = Self::empty();
        for line in rows {
            let mut tokens = line.split_whitespace();
            let k = tokens.next().unwrap().parse::<usize>().unwrap();
            m.rules[k] = RuleTree::read(&mut tokens);
            assert!(tokens.next().is_none())
        }
        assert_eq!(m.text(), text);
        m
    }
}
struct Labels {
    // Stable node numbers come exclusively from teacher roots.
    selected: BTreeMap<usize, u8>,
    by_cell: BTreeMap<usize, Vec<usize>>,
    bits: HashMap<usize, Vec<u32>>,
}
impl Labels {
    fn add(&mut self, lab: &Lab, ids: &[usize], plan: &Plan) {
        let base = ab();
        for &i in ids {
            if self.selected.contains_key(&i) {
                continue;
            }
            let c = lab.node(i).c;
            let v = if base.act(&c) == plan.act(&c) {
                DEFAULT
            } else {
                plan.0[c.key]
            };
            self.selected.insert(i, v);
            self.by_cell.entry(c.key).or_default().push(i)
        }
    }
    fn model(&mut self, lab: &Lab, depth: usize, votes: bool, min: usize) -> Model {
        let mut m = Model::empty();
        for (&key, ids) in &self.by_cell {
            if ids.iter().all(|i| self.selected[i] == DEFAULT) {
                continue;
            }
            for &i in ids {
                self.bits
                    .entry(i)
                    .or_insert_with(|| active(&lab.p, lab.node(i)));
            }
            let rows: Vec<Sample> = ids
                .iter()
                .map(|i| (self.bits[i].as_slice(), self.selected[i]))
                .collect();
            m.rules[key] = grow(&rows, depth, votes, min)
        }
        m
    }
}
fn roots(lab: &Lab) -> (Vec<Trace>, Vec<(usize, usize, Trace)>) {
    let base = ab();
    let before: Vec<_> = lab.xs.iter().map(|&x| lab.trace(x, &base)).collect();
    let mut pending: Vec<_> = before
        .iter()
        .enumerate()
        .filter_map(|(i, t)| (!t.win).then_some(i))
        .collect();
    let mut new = vec![];
    for (j, patch) in lab.patches.iter().enumerate() {
        let p = apply_patch(base, patch);
        pending.retain(|&i| {
            if before[i].ids.iter().all(|&id| {
                let c = lab.node(id).c;
                p.act(&c) == base.act(&c)
            }) {
                return true;
            }
            let trace = lab.trace(lab.xs[i], &p);
            if trace.win {
                new.push((i, j, trace));
                false
            } else {
                true
            }
        });
    }
    (before, new)
}
fn evaluate(lab: &Lab, m: &Model) -> Vec<bool> {
    let memo = RefCell::new(HashMap::new());
    lab.xs
        .iter()
        .map(|&x| {
            stamp(x, |y, k| {
                let (i, n) = lab.fetch(y, k);
                *memo
                    .borrow_mut()
                    .entry(i)
                    .or_insert_with(|| m.direct(&lab.p, n))
            })
        })
        .collect()
}
pub(super) fn run(d: &Dirs, s: u64) {
    let lab = Lab::new(s);
    let (before, mut new) = roots(&lab);
    let base = ab();
    let mut labels = Labels {
        selected: BTreeMap::new(),
        by_cell: BTreeMap::new(),
        bits: HashMap::new(),
    };
    for t in &before {
        if t.win {
            labels.add(&lab, &t.ids, &base)
        }
    }
    let mut targets: Vec<bool> = before.iter().map(|t| t.win).collect();
    let mut prev = targets.clone();
    let mut rng = Rng::of(238000, s, 0);
    for i in 0..new.len() {
        let j = i + rng.below(new.len() - i);
        new.swap(i, j)
    }
    let sample = confused(s, &lab.p);
    let subset: Vec<_> = sample
        .iter()
        .map(|x| lab.xs.iter().position(|r| r == x).unwrap())
        .collect();
    let mut w=log(d,&format!("fit-{s}"),"name protected union sampled_union won gains loss sample_gains sample_loss misses off_union prev_gains prev_losses accepted cells tests depth bytes");
    let mut decision = log(d, &format!("labels-{s}"), "step root patch");
    for step in 1..=10 {
        for (i, j, t) in &new[(step - 1) * new.len() / 10..step * new.len() / 10] {
            labels.add(&lab, &t.ids, &apply_patch(base, &lab.patches[*j]));
            targets[*i] = true;
            writeln!(decision, "{step} {i} {}", j + 1).unwrap()
        }
        // All proof-state labels coexist. A successor always has more stones.
        for (i, &x) in lab.xs.iter().enumerate() {
            if targets[i] {
                assert!(lab.won(x, NONE, |u, n| {
                    let v = labels.selected[&u];
                    if v == DEFAULT {
                        base.act(&n.c)
                    } else {
                        pick(&n.c, v)
                    }
                }))
            }
        }
        let mut cases = vec![(format!("step{step}"), FULL, false, 1)];
        if step == 10 {
            for k in [0, 1, 2, 3, 4, 6, 8, 12, 16] {
                cases.push((format!("depth{k}"), k, false, 1))
            }
            cases.extend([
                ("votes".into(), FULL, true, 1),
                ("support".into(), FULL, false, 3),
            ]);
        }
        for (name, cap, votes, min) in cases {
            let m = labels.model(&lab, cap, votes, min);
            let text = m.text();
            let path = format!("{}/rules/{s}-{name}.txt", d.out);
            fs::write(&path, &text).unwrap();
            let restored = Model::read(&path);
            let scores = evaluate(&lab, &restored);
            let mut counts = [0usize; 12];
            for (i, &win) in scores.iter().enumerate() {
                let b = before[i].win;
                let sample = subset.contains(&i);
                let flags = [
                    b,
                    targets[i],
                    targets[i] && sample,
                    win,
                    win && !b,
                    !win && b,
                    win && sample,
                    !win && sample && targets[i],
                    !win && targets[i],
                    win && !targets[i],
                    win && !prev[i],
                    !win && prev[i],
                ];
                for (n, v) in counts.iter_mut().zip(flags) {
                    *n += usize::from(v)
                }
            }
            assert_eq!(counts[5], 0);
            let mut cells = 0;
            let mut tests = 0;
            let mut depth = 0;
            for t in &m.rules {
                if *t != Use(DEFAULT) {
                    cells += 1;
                    let (n, k) = t.sizes();
                    tests += n;
                    depth = depth.max(k)
                }
            }
            let accept = name.starts_with("step") && counts[10] > 0 && counts[11] == 0;
            if accept {
                prev = scores
            }
            writeln!(
                w,
                "{name} {} {} {cells} {tests} {depth} {}",
                counts.map(|x| x.to_string()).join(" "),
                usize::from(accept),
                text.len()
            )
            .unwrap();
        }
    }
    println!("trained {s}");
}

// Protect the actual complete proofs of the last accepted tree, including
// incidental wins outside the assigned demonstration batch. An old action
// has priority whenever two contexts have identical observable features.
pub(super) fn lock(d: &Dirs, s: u64) {
    let lab = Lab::new(s);
    let (before, mut new) = roots(&lab);
    let mut rng = Rng::of(238000, s, 0);
    for i in 0..new.len() {
        let j = i + rng.below(new.len() - i);
        new.swap(i, j)
    }
    let sample = confused(s, &lab.p);
    let subset: Vec<_> = sample
        .iter()
        .map(|x| lab.xs.iter().position(|r| r == x).unwrap())
        .collect();
    let mut prev: Vec<_> = before.iter().map(|t| t.win).collect();
    let mut m = Model::empty();
    let mut labels = Labels {
        selected: BTreeMap::new(),
        by_cell: BTreeMap::new(),
        bits: HashMap::new(),
    };
    let mut w=log(d,&format!("lock-{s}"),"name protected union sampled_union won gains loss sample_gains sample_loss misses off_union prev_gains prev_losses accepted cells tests depth bytes");
    let mut targets = prev.clone();
    for step in 1..=10 {
        labels.selected.clear();
        labels.by_cell.clear();
        let mut locked = HashSet::new();
        for (&x, &win) in lab.xs.iter().zip(&prev) {
            if !win {
                continue;
            }
            let visited = RefCell::new(vec![]);
            assert!(lab.won(x, NONE, |i, n| {
                visited.borrow_mut().push(i);
                m.direct(&lab.p, n)
            }));
            for i in visited.into_inner() {
                if !locked.insert(i) {
                    continue;
                }
                let n = lab.node(i);
                let rule = &m.rules[n.c.key];
                let v = match rule {
                    Use(v) => *v,
                    t => t.get(labels.bits.entry(i).or_insert_with(|| active(&lab.p, n))),
                };
                labels.selected.insert(i, v);
                labels.by_cell.entry(n.c.key).or_default().push(i)
            }
        }
        for (r, j, t) in &new[..step * new.len() / 10] {
            targets[*r] = true;
            if !prev[*r] {
                labels.add(&lab, &t.ids, &apply_patch(ab(), &lab.patches[*j]))
            }
        }
        for ids in labels.by_cell.values_mut() {
            if ids.iter().all(|i| labels.selected[i] == DEFAULT) {
                continue;
            }
            for &i in ids.iter() {
                labels
                    .bits
                    .entry(i)
                    .or_insert_with(|| active(&lab.p, lab.node(i)));
            }
            let signatures: HashSet<&[u32]> = ids
                .iter()
                .filter(|i| locked.contains(*i))
                .map(|i| labels.bits[i].as_slice())
                .collect();
            ids.retain(|i| locked.contains(i) || !signatures.contains(labels.bits[i].as_slice()));
        }
        let next = labels.model(&lab, FULL, false, 1);
        let text = next.text();
        let path = format!("{}/rules/{s}-lock{step}.txt", d.out);
        fs::write(&path, &text).unwrap();
        let restored = Model::read(&path);
        let scores = evaluate(&lab, &restored);
        let mut counts = [0usize; 12];
        for (i, &win) in scores.iter().enumerate() {
            let b = before[i].win;
            let sample = subset.contains(&i);
            let flags = [
                b,
                targets[i],
                targets[i] && sample,
                win,
                win && !b,
                !win && b,
                win && sample,
                !win && sample && targets[i],
                !win && targets[i],
                win && !targets[i],
                win && !prev[i],
                !win && prev[i],
            ];
            for (n, v) in counts.iter_mut().zip(flags) {
                *n += usize::from(v)
            }
        }
        assert_eq!(counts[5], 0);
        let mut cells = 0;
        let mut tests = 0;
        let mut depth = 0;
        for t in &restored.rules {
            if *t != Use(DEFAULT) {
                cells += 1;
                let (n, k) = t.sizes();
                tests += n;
                depth = depth.max(k)
            }
        }
        let accept = counts[10] > 0 && counts[11] == 0;
        if accept {
            prev = scores;
            m = restored
        }
        writeln!(
            w,
            "lock{step} {} {} {cells} {tests} {depth} {}",
            counts.map(|x| x.to_string()).join(" "),
            usize::from(accept),
            text.len()
        )
        .unwrap();
    }
    println!("locked {s}")
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn conflicting_labels_defer() {
        let rows: Vec<Sample> = vec![(&[32, 256], 2), (&[32, 256], 3)];
        assert_eq!(grow(&rows, 64, false, 1), Use(DEFAULT));
    }
    #[test]
    fn learned_patterns_can_split_equal_votes() {
        let rows: Vec<Sample> = vec![(&[32, 256], DEFAULT), (&[32, 257], 3)];
        assert_eq!(grow(&rows, 64, true, 1), Use(DEFAULT));
        assert_eq!(grow(&rows, 0, false, 1), Use(DEFAULT));
        let t = grow(&rows, 1, false, 1);
        assert_eq!(t.get(&[32, 257]), 3);
        assert_eq!(t.get(&[32, 256]), DEFAULT);
        let mut txt = String::new();
        t.write(&mut txt);
        assert_eq!(t, RuleTree::read(&mut txt.split_whitespace()));
    }
}
