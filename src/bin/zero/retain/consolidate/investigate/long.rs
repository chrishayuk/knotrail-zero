//! Counterfactual publications given identical, independently generated wake batches.
use super::*;
pub(super) const METHODS: [&str; 7] = [
    "control",
    "uniform",
    "first",
    "quarter",
    "qualified",
    "learned",
    "trigger",
];
pub(super) fn restore(path: &str, step: u32, m: &mut Mind) {
    for end in (step - 20..=step).step_by(5) {
        for g in end - 4..=end {
            m.consolidate(&read(path, g, "wake"), 0.01);
        }
        for g in end - 4..=end {
            let text = fs::read_to_string(format!("{path}/{g}.batch")).unwrap();
            let mut lines = text.lines();
            let k = lines.next().unwrap().parse().unwrap();
            let batch: Vec<_> = lines
                .map(|line| {
                    let mut it = line.split_whitespace();
                    let s = State {
                        mine: it.next().unwrap().parse().unwrap(),
                        theirs: it.next().unwrap().parse().unwrap(),
                    };
                    let value = it.next().unwrap().parse().unwrap();
                    let share: Vec<f64> = it.map(|x| x.parse().unwrap()).collect();
                    assert_eq!(share.len(), C4.moves(&s).as_slice().len());
                    Event {
                        lesson: Lesson { s, share },
                        value,
                        action: 0,
                        lost: false,
                    }
                })
                .collect();
            assert_eq!(batch.len(), 64);
            fit(m, &batch, None, k);
        }
    }
}
#[derive(Default)]
struct Rank {
    fixed: [usize; 8],
    seen: [usize; 8],
}
impl Rank {
    fn copies(&self, k: usize) -> usize {
        ((self.fixed[k] + 1) * 8 / (self.seen[k] + 2)).max(1)
    }
    fn observe(&mut self, failures: &[locate::Failure], trial: &Mind) {
        let p = direct(&trial.policy);
        for f in failures {
            self.seen[f.group] += 1;
            self.fixed[f.group] += usize::from(check(&p, f.root).0 == 'W');
        }
    }
}
fn branch(d: &Dirs, seed: u64, method: &str) {
    let path = dir(d, seed);
    let mut book =
        Evaluator::create(Path::new(&format!("{path}/long-{method}.knotrail")), &C4).unwrap();
    let mut out=log(d,&format!("long-{seed}-{method}"),"step failures eligible old_before old_after probes pct gate_lost gate_added gate_lost_new cpu_s bytes trial tip");
    let mut used = BufWriter::new(fs::File::create(format!("{path}/inputs-{method}")).unwrap());
    let bank = anchors(d, seed);
    let train: Vec<_> = bank
        .iter()
        .copied()
        .filter(|a| a.slot < 2 && a.old)
        .collect();
    let old = direct(&read(&path, 0, "slow").policy);
    let mut m = read(&path, 100, "slow");
    book.install_mind(&m, "initial").unwrap();
    let mut rank = Rank::default();
    let start = cpu();
    for step in (100..=500).step_by(25) {
        let last = m.clone();
        if step > 100 {
            restore(&path, step, &mut m)
        }
        if method == "control" {
            assert_eq!(m, read(&path, step, "slow"))
        }
        let p = direct(&m.policy);
        let failures: Vec<_> = train
            .iter()
            .filter_map(|a| locate::failure(a, &old, &p))
            .collect();
        let excluded: HashSet<_> = failures
            .iter()
            .flat_map(|f| f.own.iter().copied().map(canonical))
            .collect();
        let panel: Vec<_> = bank
            .iter()
            .copied()
            .filter(|a| a.slot == 2 && !excluded.contains(&canonical(a.root)))
            .collect();
        let count = |bits: &[bool]| panel.iter().zip(bits).filter(|(a, x)| a.old && **x).count();
        let before = status(&m, &panel);
        let earlier = if step == 100 {
            panel.iter().filter(|a| a.old).count()
        } else {
            count(&status(&last, &panel))
        };
        let old_before = count(&before);
        let fire = method != "control"
            && (method != "trigger" || old_before < earlier)
            && (method == "uniform" || !failures.is_empty());
        let mut pin = "-".to_owned();
        let mut pct = 0;
        if fire {
            let pool: Vec<_> = if method == "uniform" {
                train.iter().map(|a| a.root).collect()
            } else {
                failures
                    .iter()
                    .flat_map(|f| {
                        let n = if method == "learned" {
                            rank.copies(f.group)
                        } else {
                            1
                        };
                        std::iter::repeat_n(f.own[f.first], n)
                    })
                    .collect()
            };
            for s in &pool {
                writeln!(used, "{} {}", s.mine, s.theirs).unwrap()
            }
            let key = if step == 100 {
                seed
            } else {
                Rng::of(seed, 1200007, u64::from(step)).draw()
            };
            let full = rehearsal(&m, &pool, key);
            pin = private(&mut book, &full);
            if method == "learned" {
                rank.observe(&failures, &full)
            }
            match method {
                "qualified" | "trigger" => {
                    (m, pct, _) = qualify(&mut book, &m, &full, &panel, &before);
                }
                "quarter" => {
                    m.consolidate(&full, 0.25);
                    private(&mut book, &m);
                    pct = 25;
                }
                _ => {
                    m = full;
                    pct = 100
                }
            }
        }
        if step == 100 && matches!(method, "first" | "uniform" | "qualified") {
            assert_eq!(m, read(&path, 100, method))
        }
        let after = status(&m, &panel);
        let c = delta(&panel, &before, &after);
        if pct > 0 && matches!(method, "qualified" | "trigger") {
            assert!(improves(c, Change::default()))
        }
        let id = book
            .install_mind(&m, &format!("step {step} {pct}%"))
            .unwrap();
        assert_eq!(book.mind(id).unwrap(), m);
        if step % 100 == 0 {
            save(&path, step, &format!("long-{method}"), &m)
        }
        writeln!(
            out,
            "{step} {} {} {old_before} {} {} {pct} {} {} {} {:.4} {} {pin} {}",
            failures.len(),
            panel.len(),
            count(&after),
            if fire { 320 } else { 0 },
            c.lost,
            c.added,
            c.lost_new,
            cpu() - start,
            book.bytes,
            hex(&id)
        )
        .unwrap();
        out.flush().unwrap();
    }
    println!("{seed} {method} {:.2}s", cpu() - start);
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let jobs: Vec<_> = METHODS
        .iter()
        .flat_map(|&name| SEEDS.map(|s| (s, name)))
        .collect();
    par::map(&jobs, threads, |_, &(s, name)| branch(d, s, name));
}
