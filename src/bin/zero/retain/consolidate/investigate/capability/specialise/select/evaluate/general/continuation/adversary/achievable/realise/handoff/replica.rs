//! Fresh column and selector experience with fixed historical qualification.
use super::*;
const REFITS: [(&str, u64); 2] = [("a", 1_000_000), ("b", 2_000_000)];
fn previous() -> Dirs {
    Dirs {
        work: "work/handoff".into(),
        out: "results/handoff".into(),
    }
}
pub(in super::super::super) fn past(d: &Dirs, threads: usize) {
    exclude(d, threads, &previous(), false)
}
fn branch(d: &Dirs, name: &str) -> Dirs {
    Dirs {
        work: format!("{}/{name}", d.work),
        out: format!("{}/{name}", d.out),
    }
}
fn refit(d: &Dirs, s: u64) -> Experiment {
    let a = Agent::new(s);
    let sixth = ChoiceGate::from_source(d, d, &a, s, "complement");
    Experiment { a, sixth }
}
fn add_roots(seen: &mut HashSet<State>, d: &Dirs, id: &str) {
    let mut batch = HashSet::new();
    for s in ALL {
        let roots = old_boards(&format!("{}/{id}-{s}", d.work)).collect::<HashSet<_>>();
        assert_eq!(
            roots.len(),
            if id == "sixth" {
                32000
            } else {
                UPDATES * BATCH + HOLD
            }
        );
        assert!(roots.is_disjoint(seen));
        batch.extend(roots)
    }
    seen.extend(batch)
}
pub(in super::super::super) fn fit(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
    for (name, offset) in REFITS {
        let part = branch(d, name);
        let columns = Dirs {
            work: part.work.clone(),
            out: format!("{}/sixth", part.out),
        };
        fs::create_dir(&part.work).unwrap();
        fs::create_dir(&part.out).unwrap();
        fs::create_dir(&columns.out).unwrap();
        fs::create_dir(format!("{}/rules", part.out)).unwrap();
        par::map(&ALL, threads, |_, &s| {
            extension::fit(&columns, s, &seen, offset)
        });
        add_roots(&mut seen, &part, "sixth");
        println!("refit {name} finished columns {}", seen.len());
        par::map(&ALL, threads, |_, &s| {
            train(&part, s, &seen, &part, offset);
            let e = refit(&part, s);
            let (_, grid) = held(&e, s, &part, offset);
            let sample = historical(&e, s);
            let mut trials = log(
                &part,
                &format!("trials-{s}"),
                "scope size original threshold won retained inconclusive",
            );
            let t = calibrate(&e, &sample, &grid, "history", &mut trials);
            let mut out = log(&part, &format!("selected-{s}"), "scope threshold");
            writeln!(out, "history {t:e}").unwrap();
            println!("calibrated {name} {s}")
        });
        add_roots(&mut seen, &part, "lessons");
        println!("refit {name} finished gates {}", seen.len());
    }
}

const LABELS_R: [&str; 4] = ["entry", "frozen", "a", "b"];
struct PlayerSet {
    prior: Experiment,
    prior_gate: PolicyGate,
    new: [(Experiment, PolicyGate); 2],
}
impl PlayerSet {
    fn new(d: &Dirs, s: u64) -> Self {
        let (prior, rules) = load(&previous(), s);
        assert_eq!(LABELS[5], "history");
        let new = REFITS.map(|(name, _)| {
            let part = branch(d, name);
            let t = fs::read_to_string(format!("{}/selected-{s}.txt", part.out)).unwrap();
            let threshold = t
                .lines()
                .nth(1)
                .unwrap()
                .strip_prefix("history ")
                .unwrap()
                .parse::<f64>()
                .unwrap();
            assert!(threshold.is_finite());
            (
                refit(&part, s),
                PolicyGate {
                    mode: Mode::Repeat,
                    threshold,
                },
            )
        });
        Self {
            prior,
            prior_gate: rules[5],
            new,
        }
    }
    fn act(&self, id: usize, x: State, k: usize) -> Move {
        match id {
            0 => self.prior.entry(x, k),
            1 => self.prior.act(x, k, self.prior_gate),
            _ => {
                let (e, gate) = &self.new[id - 2];
                e.act(x, k, *gate)
            }
        }
    }
    fn outcome(&self, x: State) -> Record {
        let (_, bank) = oracle::ceiling(&self.prior.a.b.dict, x);
        let original = prove(x, NONE, &mut 5_000_000, &|y, k| {
            Rule::base().act(&self.prior.a.b, y, k)
        })
        .unwrap();
        let won = std::array::from_fn(|id| {
            let decision = |y, j| self.act(id, y, j);
            let ok = prove(x, NONE, &mut 5_000_000, &decision).unwrap();
            assert_eq!(ok, backward(x, NONE, &mut HashMap::new(), &decision));
            ok
        });
        assert!(bank || (!original && !won[0]));
        Record {
            bank,
            original,
            won,
        }
    }
}
struct Record {
    bank: bool,
    original: bool,
    won: [bool; 4],
}
pub(in super::super::super) fn sealed(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
    for (name, _) in REFITS {
        let part = branch(d, name);
        add_roots(&mut seen, &part, "sixth");
        add_roots(&mut seen, &part, "lessons")
    }
    let text = fs::read_to_string(format!("{}/streams.txt", d.out)).unwrap();
    let keys = text
        .split_whitespace()
        .map(|k| k.parse::<u64>().unwrap())
        .collect::<Vec<_>>();
    assert_eq!(keys.len(), 8);
    assert_eq!(keys.iter().collect::<HashSet<_>>().len(), 8);
    let mut ledger = fs::File::create_new(format!("{}/draws.txt", d.out)).unwrap();
    writeln!(ledger, "panel excluded_before excluded_after").unwrap();
    for (i, key) in keys.into_iter().enumerate() {
        let n = seen.len();
        let xs = draw(&mut seen, key, threads);
        assert_eq!(seen.len(), n + 600);
        writeln!(ledger, "{i} {n} {}", seen.len()).unwrap();
        let mut clusters = vec![[0usize; 4]; 600];
        let mut out=log(d,&format!("panel-{i}"),"history method five original entry won kept_original kept_entry gained lost beyond_five");
        let mut transitions = log(
            d,
            &format!("joint-{i}"),
            "history five original entry frozen a b count",
        );
        for s in ALL {
            let ps = PlayerSet::new(d, s);
            let rows = par::map(&xs, threads, |_, &x| ps.outcome(x));
            let mut hist = std::collections::BTreeMap::new();
            for (c, r) in clusters.iter_mut().zip(&rows) {
                let [base, prior, a, b] = r.won;
                *hist
                    .entry([r.bank, r.original, base, prior, a, b].map(usize::from))
                    .or_insert(0usize) += 1;
                for (n, v) in c.iter_mut().zip(r.won) {
                    *n += usize::from(v)
                }
            }
            for (flags, n) in hist {
                writeln!(
                    transitions,
                    "{s} {} {n}",
                    flags.map(|j| j.to_string()).join(" ")
                )
                .unwrap()
            }
            for (j, id) in LABELS_R.iter().enumerate() {
                let mut sums = [0usize; 9];
                for r in &rows {
                    let (b, w) = (r.won[0], r.won[j]);
                    let fields = [
                        r.bank,
                        r.original,
                        b,
                        w,
                        w && r.original,
                        w && b,
                        w && !b,
                        !w && b,
                        w && !r.bank,
                    ];
                    for (n, v) in sums.iter_mut().zip(fields) {
                        *n += usize::from(v)
                    }
                }
                writeln!(out, "{s} {id} {}", sums.map(|v| v.to_string()).join(" ")).unwrap()
            }
            out.flush().unwrap();
            println!("verified {i} {s}")
        }
        let mut counts = std::collections::BTreeMap::new();
        for c in clusters {
            *counts.entry(c).or_insert(0usize) += 1
        }
        let mut f = log(d, &format!("clusters-{i}"), "entry frozen a b count");
        for (c, n) in counts {
            writeln!(f, "{} {n}", c.map(|v| v.to_string()).join(" ")).unwrap()
        }
    }
}
pub(in super::super::super) fn play(d: &Dirs, threads: usize, key: u64) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls sixth cpu_us",
    );
    for s in ALL {
        let ps = PlayerSet::new(d, s);
        for (i, id) in LABELS_R.into_iter().enumerate() {
            let values = games(&openings, threads, key, |x, k| {
                let (m, j) = ps.act(i, x, k);
                (m, j, j == NONE)
            });
            let sum = |k: usize| values.iter().map(|r| r.0[k]).sum::<usize>();
            assert!(i > 0 || sum(6) == 0);
            writeln!(
                out,
                "{s} {id} {} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6),
                values.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
}
pub(in super::super::super) mod accumulate;
