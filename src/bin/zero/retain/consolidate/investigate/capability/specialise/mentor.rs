use super::*;
use crate::retain::consolidate::{play, train_with};
use knotrail_zero::{mcts::Leaf, policy::CompiledPolicy};
use std::collections::BTreeSet;
struct Example {
    active: Vec<bool>,
    weight: f64,
    correct: u128,
}
fn leaf(scores: &[f64]) -> (usize, f64) {
    scores
        .iter()
        .copied()
        .enumerate()
        .max_by(|a, b| a.1.total_cmp(&b.1))
        .unwrap()
}
fn split(data: &[&Example], n: usize, depth: usize) -> Selector {
    let mut total = vec![0.; n];
    for r in data {
        for (k, v) in total.iter_mut().enumerate() {
            if r.correct & (1 << k) != 0 {
                *v += r.weight
            }
        }
    }
    let (best, mut value) = leaf(&total);
    let base = Selector::Expert(best);
    if depth == 0 || data.len() < 12 {
        return base;
    }
    let mut choice = None;
    for i in 1..data[0].active.len() {
        let mut scores = [0.; 5];
        let mut left = 0;
        for r in data {
            if !r.active[i] {
                continue;
            }
            left += 1;
            for (j, v) in scores[..n].iter_mut().enumerate() {
                if r.correct & (1 << j) != 0 {
                    *v += r.weight;
                }
            }
        }
        if left < 6 || data.len() - left < 6 {
            continue;
        }
        let a = leaf(&scores[..n]).1;
        for (j, v) in scores[..n].iter_mut().enumerate() {
            *v = total[j] - *v
        }
        let gain = a + leaf(&scores[..n]).1;
        if gain > value + 1e-8 {
            value = gain;
            choice = Some(i)
        }
    }
    let Some(i) = choice else { return base };
    let (yes, no): (Vec<_>, Vec<_>) = data.iter().copied().partition(|r| r.active[i]);
    Selector::Split(
        i,
        Box::new(split(&yes, n, depth - 1)),
        Box::new(split(&no, n, depth - 1)),
    )
}
// Keep only disagreement decisions from complete wins. A root has one
// unit of weight, divided among proofs and their distinct decisions.
fn examples(d: &Dictionary, roots: &[State]) -> (usize, Vec<Example>) {
    let mut data = vec![];
    let mut used = 0;
    for &root in roots {
        let mut lessons = vec![];
        let cache = RefCell::new(HashMap::new());
        for j in 0..d.count() {
            let trace = RefCell::new(BTreeSet::new());
            let (status, calls, _) = verify_with_limit(
                root,
                |_, s| {
                    let votes = *cache
                        .borrow_mut()
                        .entry(s)
                        .or_insert_with(|| d.votes(&C4, &s));
                    let m = votes.iter().position(|v| v & (1 << j) != 0).unwrap();
                    if votes[m].count_ones() < d.count() as u32 {
                        trace.borrow_mut().insert((s, votes[m]));
                    }
                    m as u8
                },
                1024,
            );
            if status == 'W' && calls > 1 && !trace.borrow().is_empty() {
                lessons.push(trace.into_inner());
            }
        }
        if lessons.is_empty() {
            continue;
        }
        used += 1;
        let count = lessons.len();
        for trace in lessons {
            let weight = 1. / (count * trace.len()) as f64;
            for (s, correct) in trace {
                data.push(Example {
                    active: d.features(&C4, &s),
                    weight,
                    correct,
                })
            }
        }
    }
    (used, data)
}
pub(in crate::retain::consolidate) struct Mentor {
    seed: u64,
    arm: String,
    dest: String,
    bank: Vec<Policy>,
    last: Vec<CompiledPolicy>,
    dict: Option<Dictionary>,
    rule: Selector,
    pool: Vec<State>,
    seen: HashSet<State>,
    log: BufWriter<fs::File>,
}
impl Mentor {
    pub(in crate::retain::consolidate) fn start(&mut self, p: &Policy) {
        self.bank.push(p.clone())
    }
    pub(in crate::retain::consolidate) fn observe(&mut self, s: State) {
        if self.seen.insert(canonical(s)) {
            self.pool.push(s)
        }
    }
    pub(in crate::retain::consolidate) fn ready(&self) -> bool {
        self.dict.is_some()
    }
    pub(in crate::retain::consolidate) fn collect(
        &self,
        fast: &Mind,
        key: u64,
        n: usize,
    ) -> (Vec<Event>, usize) {
        let value = fast.model.compile(&C4);
        play::episodes(key, n, None, |_, _, s| {
            let i = self.rule.select(self.dict.as_ref().unwrap(), &C4, &s);
            Leaf::Ordered(&value, &self.last[i])
        })
    }
    pub(in crate::retain::consolidate) fn update(&mut self, g: u32, p: &Policy) {
        if g == 25 {
            assert_eq!(*p, read(&pairs(&archive(), self.seed), 25, "slow").policy);
        }
        let mut ps = self.bank.clone();
        ps.push(p.clone());
        let dict = Dictionary::new(&C4, &ps);
        let mut rng = Rng::of(1500001, self.seed, g.into());
        let n = 1024.min(self.pool.len());
        for i in 0..n {
            let j = i + rng.below(self.pool.len() - i);
            self.pool.swap(i, j);
        }
        let (used, data) = examples(&dict, &self.pool[..n]);
        let fitted = split(&data.iter().collect::<Vec<_>>(), ps.len(), 3);
        self.rule = if self.arm == "teacher" {
            fitted.clone()
        } else {
            Selector::Phases
        };
        writeln!(
            self.log,
            "{g} {} {n} {used} {} {} {}",
            ps.len(),
            data.len(),
            dict.bytes(),
            fitted.text().replace(' ', ",")
        )
        .unwrap();
        self.log.flush().unwrap();
        if g.is_multiple_of(100) {
            let text = encode(&ps, &self.rule);
            let (check, r) = decode(&text).unwrap();
            assert_eq!(ps, check);
            assert_eq!(r, self.rule);
            fs::write(
                format!("{}/{}-{}-{g}.zero", self.dest, self.arm, self.seed),
                text,
            )
            .unwrap();
            if g <= 300 {
                self.bank.push(p.clone())
            }
        }
        self.last = ps.iter().map(|p| p.compile(&C4)).collect();
        self.dict = Some(dict);
    }
}
pub(super) fn train(d: &Dirs, threads: usize) {
    let dest = format!("{}/players", d.out);
    fs::create_dir_all(&dest).unwrap();
    let jobs: Vec<_> = ALL
        .into_iter()
        .flat_map(|s| ["teacher", "phase"].map(|a| (s, a)))
        .collect();
    par::map(&jobs, threads, |_, &(seed, arm)| {
        let mut m = Mentor {
            seed,
            arm: arm.into(),
            dest: dest.clone(),
            bank: vec![],
            last: vec![],
            dict: None,
            rule: Selector::Phases,
            pool: vec![],
            seen: HashSet::new(),
            log: log(
                d,
                &format!("selection-{arm}-{seed}"),
                "step policies roots useful examples compiled_bytes fitted",
            ),
        };
        train_with(d, seed, arm, 500, Some(&mut m));
    });
}
