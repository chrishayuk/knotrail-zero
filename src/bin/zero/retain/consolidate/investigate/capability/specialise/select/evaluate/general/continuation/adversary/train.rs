//! No solver, oracle, archived examination or evaluation feedback here.
use super::*;
const WAKE: usize = 96;
const PROBE: usize = 384;
pub(super) struct Fit {
    pub(super) w: Vec<f64>,
    acc: Vec<f64>,
}
impl Fit {
    pub(super) fn new(n: usize) -> Self {
        Self {
            w: vec![0.; n],
            acc: vec![1.; n],
        }
    }
    pub(super) fn score(&self, row: &[usize]) -> f64 {
        row.iter().map(|&j| self.w[j]).sum()
    }
    pub(super) fn update(&mut self, row: &[usize], target: f64) {
        let error = target - 1. / (1. + (-self.score(row)).exp());
        for &j in row {
            self.acc[j] += error * error;
            self.w[j] += 0.04 * error / self.acc[j].sqrt()
        }
    }
}
fn features(b: &Bank, t: State, m: u8) -> Vec<usize> {
    let mut v = vec![0, 1 + m as usize];
    b.dict.active_at(&C4, &t, m, |j| v.push(32 + 2 * j));
    b.dict
        .active_at(&C4, &t.turned(), m, |j| v.push(33 + 2 * j));
    v
}
type Probe = (State, usize, u8);
struct Play<'a> {
    bank: &'a Bank,
    rule: Rule,
    value: Fit,
    response: Fit,
    rival: Fit,
    memory: VecDeque<(Probe, u8)>,
    stats: [usize; 8],
}
impl Play<'_> {
    fn act(&self, x: State, k: usize) -> (u8, usize) {
        self.rule.act(self.bank, x, k)
    }
    fn selfplay(&mut self, rng: &mut Rng, blocked: &HashSet<State>) -> Vec<Probe> {
        let mut left = WAKE;
        let mut pool = vec![];
        for mut x in starts(&C4, Kind::Random, &[], WAKE, rng.draw()) {
            let mut owners = [NONE; 2];
            let mut rows = vec![];
            let mut i = 0;
            loop {
                let k = owners[i];
                let choices = self.bank.choices(x);
                let old = self.bank.old.select(&self.bank.dict, &C4, &x);
                let mut selected = self.rule.pick(&choices, old, k);
                if choices.len() > 1 && !blocked.contains(&canonical(x)) {
                    if rng.below(5) == 0 {
                        let j = rng.below(choices.len());
                        selected = self.rule.pick(&choices[j..=j], old, k);
                    }
                    rows.push((
                        i,
                        choices
                            .iter()
                            .find(|c| c.m == selected.0)
                            .unwrap()
                            .features
                            .clone(),
                    ));
                    pool.extend(choices.iter().map(|c| (x, k, c.m)))
                }
                owners[i] = selected.1;
                x = C4.play(&x, selected.0);
                left -= 1;
                if let Some(z) = C4.outcome(&x) {
                    for (side, v) in rows {
                        self.value
                            .update(&v, if z == 0. { 0.5 } else { f64::from(side == i) })
                    }
                    break;
                }
                if left == 0 {
                    break;
                }
                i ^= 1;
            }
            if left == 0 {
                break;
            }
        }
        assert_eq!(left, 0);
        pool
    }
    // The first defensive move is prescribed. Both actors subsequently play
    // directly. A live challenger may also choose later defensive moves.
    fn line(
        &mut self,
        t: State,
        owner: usize,
        first: u8,
        live: bool,
        left: &mut usize,
        rng: &mut Rng,
    ) -> Option<bool> {
        let mut y = t;
        let mut us = owner;
        let mut them = NONE;
        let mut replies = vec![];
        loop {
            *left = left.checked_sub(1)?;
            let r = if replies.is_empty() {
                first
            } else {
                let (m, k) = self.act(y, them);
                them = k;
                if live && rng.below(4) != 0 {
                    rank(y, |mv| self.rival.score(&features(self.bank, y, mv))).0
                } else {
                    m
                }
            };
            replies.push(features(self.bank, y, r));
            y = C4.play(&y, r);
            let mut won = Some(false);
            if C4.outcome(&y).is_none() {
                *left = left.checked_sub(1)?;
                let (m, k) = self.act(y, us);
                us = k;
                y = C4.play(&y, m);
                won = C4.outcome(&y).map(|z| z < 0.);
            }
            if let Some(w) = won {
                for v in replies {
                    self.rival.update(&v, f64::from(!w))
                }
                return Some(w);
            }
        }
    }
    fn probe(&mut self, arm: &str, pool: &[Probe], rng: &mut Rng) {
        let mut left = PROBE;
        while left > 0 {
            let replay = arm == "replay" && !self.memory.is_empty() && rng.below(3) == 0;
            let (root, remembered) = if replay {
                self.stats[5] += 1;
                let (p, r) = self.memory[rng.below(self.memory.len())];
                (p, Some(r))
            } else {
                (pool[rng.below(pool.len())], None)
            };
            let (x, k, m) = root;
            let choices = self.bank.choices(x);
            let c = choices.iter().find(|c| c.m == m).unwrap();
            let old = self.bank.old.select(&self.bank.dict, &C4, &x);
            let owner = self.rule.pick(std::slice::from_ref(c), old, k).1;
            let t = C4.play(&x, m);
            left -= 1;
            if let Some(z) = C4.outcome(&t) {
                self.response.update(&c.features, f64::from(z < 0.));
                self.stats[0] += 1;
                continue;
            }
            let mut moves = C4.moves(&t).as_slice().to_vec();
            let legal = moves.len();
            for i in 0..legal {
                let j = i + rng.below(legal - i);
                moves.swap(i, j)
            }
            let live = matches!(arm, "challenger" | "replay");
            if arm == "uniform" {
                let original = moves.clone();
                for r in &mut moves {
                    *r = original[rng.below(legal)]
                }
            } else if live || arm == "history" {
                let scores: Vec<_> = moves
                    .iter()
                    .map(|&r| self.rival.score(&features(self.bank, t, r)))
                    .collect();
                let order = moves.clone();
                let score = |r: &u8| scores[order.iter().position(|m| m == r).unwrap()];
                moves.sort_by(|a, b| score(b).total_cmp(&score(a)));
                moves.truncate(legal.div_ceil(2));
            }
            if let Some(reply) = remembered {
                moves.retain(|&m| m != reply);
                moves.insert(0, reply)
            }
            let mut wins = 0;
            let mut seen = 0u8;
            let mut complete = 0;
            for &r in &moves {
                let Some(ok) = self.line(t, owner, r, live, &mut left, rng) else {
                    break;
                };
                if Some(r) == remembered && ok {
                    self.stats[6] += 1
                }
                self.stats[1] += 1;
                seen |= 1 << r;
                complete += 1;
                wins += usize::from(ok);
                if !ok {
                    self.stats[2] += 1;
                    if self.memory.len() == 512 {
                        self.memory.pop_front();
                    }
                    self.memory.push_back((root, r));
                }
            }
            self.stats[3] += usize::from(seen.count_ones() as usize == legal);
            if complete == moves.len() {
                let target = if matches!(arm, "worst" | "replay") {
                    f64::from(wins == complete)
                } else {
                    wins as f64 / complete as f64
                };
                self.response.update(&c.features, target);
                self.stats[4] += 1
            }
        }
    }
}
struct Gate {
    rows: Vec<(State, bool)>,
    cache: RefCell<HashMap<State, (Vec<Choice>, usize)>>,
}
impl Gate {
    fn score(&self, b: &Bank, rule: &Rule) -> (usize, usize) {
        let mut score = (0, 0);
        for &(root, p) in &self.rows {
            if prove(root, NONE, &mut 8192, &|x, k| {
                let mut cache = self.cache.borrow_mut();
                let (choices, old) = cache
                    .entry(x)
                    .or_insert_with(|| (b.choices(x), b.old.select(&b.dict, &C4, &x)));
                rule.pick(choices, *old, k)
            }) == Some(true)
            {
                score.0 += 1;
                score.1 += usize::from(p)
            }
        }
        score
    }
}
fn run(d: &Dirs, seed: u64, arm: &str) {
    let a = Suite::new(&previous(), seed);
    let b = &a.bank;
    let (panel, blocked) = learn::panel(b, seed);
    let rows = panel
        .iter()
        .map(|&(x, _)| {
            (
                x,
                prove(x, NONE, &mut 5_000_000, &|r, j| a.play(4, r, j)).unwrap(),
            )
        })
        .collect::<Vec<_>>();
    let protected = rows.iter().filter(|r| r.1).count();
    let gate = Gate {
        rows,
        cache: RefCell::new(HashMap::new()),
    };
    let new = || Fit::new(b.width());
    let mut p = Play {
        bank: b,
        rule: a.rules[4].clone(),
        value: new(),
        response: new(),
        rival: new(),
        memory: VecDeque::new(),
        stats: [0; 8],
    };
    let mut led=log(d,&format!("{arm}-{seed}"),"step terminal lines refuted covered labelled replayed flipped fallbacks protected kept total revision gain");
    let mut used = HashSet::new();
    let mut best = (protected, protected);
    let (mut revision, mut scale) = (0, 0.);
    let mut prior = vec![];
    for g in 1..=1000 {
        let mut rng = Rng::of(1911001, seed, g);
        p.stats = [0; 8];
        let mut pool = p.selfplay(&mut rng, &blocked);
        if pool.is_empty() {
            p.stats[7] += 1;
            pool = prior.clone()
        }
        assert!(!pool.is_empty());
        used.extend(pool.iter().map(|r| canonical(r.0)));
        p.probe(arm, &pool, &mut rng);
        prior = pool;
        if g % 50 == 0 {
            for gain in [0.25, 0.75, 1.5] {
                let mut candidate = a.rules[4].clone();
                for (i, w) in candidate.weights.iter_mut().enumerate() {
                    let v = p.value.w[i];
                    let q = if arm == "value" { v } else { p.response.w[i] };
                    *w += gain * (v + q) * 0.5
                }
                let trial = gate.score(b, &candidate);
                if trial.1 * 100 >= 95 * protected && trial > best {
                    p.rule = candidate;
                    best = trial;
                    revision = g;
                    scale = gain
                }
            }
        }
        if g % 250 == 0 {
            fs::write(file(d, seed, g as u32, arm), p.rule.text()).unwrap()
        }
        writeln!(
            led,
            "{g} {} {protected} {} {} {revision} {scale}",
            p.stats.map(|v| v.to_string()).join(" "),
            best.1,
            best.0
        )
        .unwrap()
    }
    let rival = Rule {
        weights: p.rival.w,
        margin: 0.,
        carry: 0.,
    };
    fs::write(file(d, seed, 1000, &format!("{arm}-critic")), rival.text()).unwrap();
    let mut ids = used.into_iter().collect::<Vec<_>>();
    ids.sort_unstable();
    let mut f = BufWriter::new(fs::File::create(format!("{}/{arm}-{seed}", d.work)).unwrap());
    for x in ids {
        writeln!(f, "{} {}", x.mine, x.theirs).unwrap()
    }
}
pub(super) fn all(d: &Dirs, threads: usize) {
    fs::create_dir_all(format!("{}/rules", d.out)).unwrap();
    let jobs: Vec<_> = METHODS
        .into_iter()
        .flat_map(|arm| ALL.map(|s| (s, arm)))
        .collect();
    par::map(&jobs, threads, |_, &(s, id)| run(d, s, id));
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn defender_learns_to_rank_observed_refutations() {
        let mut rival = Fit::new(3);
        rival.update(&[0, 1], 1.);
        rival.update(&[0, 2], 0.);
        assert!(rival.score(&[0, 1]) > rival.score(&[0, 2]));
    }
    #[test]
    fn a_cut_short_line_cannot_update_the_challenger() {
        let policies = vec![Policy::default(); 5];
        let b = Bank {
            dict: Arc::new(Dictionary::new(&C4, &policies)),
            ps: policies,
            old: Selector::Expert(0),
            now: Selector::Expert(0),
        };
        let mut p = Play {
            bank: &b,
            rule: Rule::base(),
            value: Fit::new(32),
            response: Fit::new(32),
            rival: Fit::new(32),
            memory: VecDeque::new(),
            stats: [0; 8],
        };
        let mut rng = Rng::new(53);
        let mut left = 1;
        let t = C4.play(&C4.start(), 2);
        assert_eq!(p.line(t, 0, 3, true, &mut left, &mut rng), None);
        assert_eq!(left, 0);
        assert_eq!(p.rival.w, vec![0.; 32]);
    }
}
