//! Matched search and replay budgets. Every proposal is installed in its
//! own experimental history. External qualification only follows freezing.
use super::*;
use knotrail_zero::teach::fit_except;
const BLOCK: usize = 4;
const BUDGET: usize = 256;
const RETRIEVE: usize = 64;
pub(super) const STEPS: usize = 100;
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) enum Method {
    Uniform,
    Grouped,
    Linked,
    Future,
    Protected,
    Uncertain,
}
use Method::*;
pub(super) const METHODS: [Method; 6] = [Uniform, Grouped, Linked, Future, Protected, Uncertain];
struct Unit {
    priority: f64,
    rows: Vec<Lesson>,
    at: usize,
}
struct Bank {
    method: Method,
    units: Vec<Unit>,
}
impl Bank {
    fn width(&self) -> usize {
        if matches!(self.method, Grouped | Linked) {
            BLOCK
        } else {
            1
        }
    }
    fn add(&mut self, blocks: &[Vec<Event>], p: &Policy, w: &Features, key: u64, at: usize) {
        let mut rng = Rng::new(key);
        let compiled = p.compile(&C4);
        let reference: Vec<_> = blocks
            .iter()
            .flatten()
            .take(64)
            .map(|x| x.l.clone())
            .collect();
        let learned = matches!(self.method, Future | Uncertain);
        let f = if learned {
            frequency(p, &reference)
        } else {
            vec![]
        };
        let width = self.width();
        for block in blocks {
            assert_eq!(block.len(), BLOCK);
            for chunk in block.chunks_exact(width) {
                let mut log_weight = 0.;
                if learned {
                    let x = features(&chunk[0], p, &compiled, &f);
                    log_weight = match self.method {
                        Future => rank::dot(&x, w) / 0.001,
                        Uncertain => (x[2] - 0.5) / 0.25,
                        _ => unreachable!(),
                    };
                }
                let priority =
                    -rng.unit().max(f64::MIN_POSITIVE).ln() / log_weight.clamp(-2., 2.).exp();
                self.units.push(Unit {
                    priority,
                    rows: chunk.iter().map(|e| e.l.clone()).collect(),
                    at,
                });
            }
        }
        self.units.sort_by(|a, b| a.priority.total_cmp(&b.priority));
        self.units.truncate(CAP / width);
        assert_eq!(self.units.len() * width, CAP);
    }
    fn draw(&self, key: u64, at: usize) -> (Vec<Lesson>, usize) {
        let size = if self.method == Linked { BLOCK } else { 1 };
        let mut ids: Vec<_> = (0..CAP / size).collect();
        shuffle(&mut ids, key);
        let mut age = 0;
        let mut ls = vec![];
        for &id in &ids[..RETRIEVE / size] {
            let index = id * size;
            let unit = &self.units[index / self.width()];
            let offset = index % self.width();
            ls.extend_from_slice(&unit.rows[offset..offset + size]);
            age += size * (at - unit.at);
        }
        // Both methods use the same optimizer. Linked changes co-selection
        // probabilities only. Remove order within a block as a confound.
        shuffle(&mut ls, key ^ 100);
        (ls, age)
    }
}
fn blocks(events: &[Event]) -> Vec<Vec<Event>> {
    // Align from the terminal move. Never join unrelated games.
    events.rchunks_exact(BLOCK).map(|s| s.to_vec()).collect()
}
fn train(dir: &ConfigDir, seed: u64, method: Method, w: &Features) {
    let name = format!("stream-{seed}-{method:?}");
    let mut log = assess::writer(
        &dir.out,
        &name,
        "step decisions completed eligible replay total_age frozen bytes tip",
    );
    let mut roots = assess::writer(&dir.work, &name, "mine theirs");
    let mut p = source(seed, 15);
    let mut book = dir.book(&name, &p);
    let mut mask = vec![false; p.terms.len()];
    if method == Protected {
        let (_, anchor) = initial(seed);
        for i in crate::retain::methods::beneficial(&p, &anchor) {
            mask[i] = true
        }
    }
    let mut bank = Bank {
        method,
        units: vec![],
    };
    let mut initial_blocks = vec![];
    let cp = p.compile(&C4);
    let mut rng = Rng::of(seed, 982_100, 0);
    while initial_blocks.len() < CAP / BLOCK {
        let path = game(&cp, rng.draw());
        for e in &path {
            writeln!(roots, "{} {}", e.l.s.mine, e.l.s.theirs).unwrap()
        }
        initial_blocks.extend(blocks(&path));
    }
    initial_blocks.truncate(CAP / BLOCK);
    bank.add(&initial_blocks, &p, w, rng.draw(), 0);
    drop(initial_blocks);
    for g in 1..=STEPS {
        let mut rng = Rng::of(seed, 982_101, g as u64);
        let cp = p.compile(&C4);
        let mut recent = vec![];
        let mut completed = 0;
        let mut available = vec![];
        while recent.len() < BUDGET {
            let (path, ended) = episode(&cp, rng.draw(), BUDGET - recent.len());
            if ended {
                completed += 1;
                available.extend(blocks(&path));
            }
            for e in path {
                writeln!(roots, "{} {}", e.l.s.mine, e.l.s.theirs).unwrap();
                recent.push(e.l)
            }
        }
        // Independent streams keep a change in game length from shifting
        // admission, optimizer and replay random numbers.
        let mut other = Rng::of(seed, 982_102, g as u64);
        let (past, age) = bank.draw(other.draw(), g);
        bank.add(&available, &p, w, other.draw(), g);
        recent.extend(past);
        assert_eq!(recent.len(), BUDGET + RETRIEVE);
        let cfg = Cfg {
            passes: 2,
            rate: 0.012,
            ..Cfg::new(1)
        };
        fit_except(&C4, &mut p, &recent, &cfg, other.draw(), &mask);
        publish(&mut book, &p, g);
        writeln!(
            log,
            "{g} {BUDGET} {completed} {} {RETRIEVE} {age} {} {} {}",
            available.len() * BLOCK,
            mask.iter().filter(|x| **x).count(),
            book.bytes,
            hex(&book.tip)
        )
        .unwrap();
        if g % 25 == 0 {
            fs::write(format!("{}/{name}-{g}.policy", dir.out), p.to_text()).unwrap();
            log.flush().unwrap()
        }
    }
    println!("{name} complete");
}
pub fn streams(args: &[String]) {
    let dir = ConfigDir::new(args);
    let models = rank::train(&dir);
    let jobs: Vec<_> = (1..=3).flat_map(|s| METHODS.map(|m| (s, m))).collect();
    par::map(&jobs, dir.threads, |_, &(s, m)| {
        train(&dir, s, m, &models[s as usize - 1])
    });
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn same_memory_but_different_granularity() {
        let p = Policy::default();
        let cp = p.compile(&C4);
        let mut paths = vec![];
        for key in 0..500 {
            let path = game(&cp, key);
            for block in blocks(&path) {
                assert_eq!(block[3].remaining % 4, 1);
                for pair in block.windows(2) {
                    assert_eq!(C4.play(&pair[0].l.s, pair[0].action), pair[1].l.s)
                }
                paths.push(block);
            }
            if paths.len() > CAP / BLOCK {
                break;
            }
        }
        let mut a = Bank {
            method: Grouped,
            units: vec![],
        };
        let mut b = Bank {
            method: Linked,
            units: vec![],
        };
        for bank in [&mut a, &mut b] {
            bank.add(&paths, &p, &[0.; DIM], 3, 0);
        }
        let keys = |bank: &Bank| {
            bank.units
                .iter()
                .flat_map(|u| u.rows.iter().map(|l| l.s))
                .collect::<Vec<_>>()
        };
        assert_eq!(keys(&a), keys(&b));
        let (ls, age) = b.draw(12, 4);
        assert_eq!((ls.len(), age), (64, 256));
        let chosen: HashSet<_> = ls.iter().map(|l| l.s).collect();
        assert!(
            b.units
                .iter()
                .filter(|u| u.rows.iter().all(|l| chosen.contains(&l.s)))
                .count()
                >= 16
        );
    }
}
