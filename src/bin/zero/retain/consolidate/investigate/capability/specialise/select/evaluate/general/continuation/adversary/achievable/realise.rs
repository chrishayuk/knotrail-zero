//! CAPABILITY-007B. An isolated sixth column, used only when it proposes
//! a move outside the existing repertoire. The base policies never change.
use super::*;
fn main_study() -> Dirs {
    Dirs {
        work: "work/achievable".into(),
        out: "results/achievable".into(),
    }
}
// Rebuild the spent root identities. No labels are stored or consulted.
pub(super) fn past(d: &Dirs, threads: usize) {
    let p = main_study();
    let mut seen = blocked(&p);
    for s in ALL {
        for name in ["fit", "sixth", "allocation"] {
            seen.extend(old_boards(&format!("{}/{name}-{s}", p.work)))
        }
    }
    let text = fs::read_to_string(format!("{}/streams.txt", p.out)).unwrap();
    let sizes = fs::read_to_string(format!("{}/draws.txt", p.out)).unwrap();
    assert_eq!(text.split_whitespace().count(), 8);
    for (i, key) in text.split_whitespace().enumerate() {
        let prior = seen.len();
        draw(&mut seen, key.parse().unwrap(), threads);
        let line = format!("{i} {prior} {}", seen.len());
        assert_eq!(line, sizes.lines().nth(i + 1).unwrap());
        println!("excluded {line}");
    }
    let mut sorted: Vec<_> = seen.into_iter().collect();
    sorted.sort_unstable();
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in sorted {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
    f.flush().unwrap();
}

use super::super::train::Fit;
use extension::ARMS as COLS;
const WIDTH: usize = 64;
const UPDATES: usize = 1000;
const BATCH: usize = 64;
const HOLD: usize = 16000;
struct Compare {
    base: (u8, usize),
    mask: usize,
}
impl Compare {
    fn new(a: &Agent, x: State, k: usize) -> Self {
        let base = a.entry.act(&a.b, x, k);
        let mask = a.b.dict.votes(&C4, &x)[base.0 as usize] as usize;
        Self { base, mask }
    }
    fn inputs(&self, b: &Bank, x: State, k: usize, m: u8) -> Vec<usize> {
        let mut row = vec![
            0,
            self.mask,
            32 + k,
            38 + self.base.1,
            44 + C4.ply(&x) as usize / 5,
        ];
        for (j, col) in [self.base.0, m].into_iter().enumerate() {
            let offset = WIDTH + j * b.width();
            b.dict.active_at(&C4, &x, col, |i| row.push(offset + 2 * i));
            b.dict
                .active_at(&C4, &x.turned(), col, |i| row.push(offset + 2 * i + 1));
        }
        row
    }
}
struct ChoiceGate {
    dict: Dictionary,
    rule: Rule,
}
impl ChoiceGate {
    fn load(d: &Dirs, a: &Agent, s: u64, id: &str) -> Self {
        Self::from_source(d, &main_study(), a, s, id)
    }
    fn from_source(d: &Dirs, source: &Dirs, a: &Agent, s: u64, id: &str) -> Self {
        let text = fs::read_to_string(file(d, s, 1000, id)).unwrap();
        let rule = Rule::parse(&text, WIDTH + 2 * a.b.width()).unwrap();
        assert!(!rule.weights.is_empty());
        Self {
            dict: extension::extended(source, &a.b, s, id),
            rule,
        }
    }
    fn act(&self, a: &Agent, x: State, k: usize, calibrated: bool) -> (u8, usize) {
        let (base, extra, score) = self.compare(a, x, k);
        if score >= if calibrated { self.rule.margin } else { 0. } {
            (extra, NONE)
        } else {
            base
        }
    }
    fn compare(&self, a: &Agent, x: State, k: usize) -> ((u8, usize), u8, f64) {
        let extra = self.dict.choose(&C4, &x, NONE);
        let votes = a.b.dict.votes(&C4, &x);
        let base = a.entry.act(&a.b, x, k);
        if votes[extra as usize] == 0 {
            let cmp = Compare {
                base,
                mask: votes[base.0 as usize] as usize,
            };
            let features = cmp.inputs(&a.b, x, k, extra);
            let score: f64 = features.iter().map(|&i| self.rule.weights[i]).sum();
            (base, extra, score)
        } else {
            (base, extra, f64::NEG_INFINITY)
        }
    }
}
fn verdict(a: &Agent, x: State, m: (u8, usize)) -> Option<bool> {
    prove(x, NONE, &mut 1024, &|s, k| {
        if s == x {
            m
        } else {
            a.entry.act(&a.b, s, k)
        }
    })
}
#[derive(Default)]
struct Samples {
    counts: [usize; 5],
    held: Vec<(f64, bool, bool)>,
}
impl Samples {
    fn select(&mut self) -> (f64, usize, usize) {
        self.held.sort_by(|a, b| b.0.total_cmp(&a.0));
        let incumbent = self.held.iter().filter(|r| r.1).count();
        let mut best = (f64::MAX, 0, 0);
        let (mut gains, mut loss) = (0, 0);
        for chunk in self.held.chunk_by(|a, b| a.0 == b.0) {
            for &(_, before, after) in chunk {
                gains += usize::from(!before && after);
                loss += usize::from(before && !after)
            }
            if loss * 100 <= incumbent && gains + best.2 > loss + best.1 {
                best = (chunk[0].0, gains, loss)
            }
        }
        best
    }
}
fn cases(a: &Agent, s: u64, step: usize, offset: u64) -> impl Iterator<Item = (State, usize)> + '_ {
    let mut rng = Rng::of(offset + 233000, s, step as u64);
    starts(&C4, Kind::Random, &[], 512, rng.draw())
        .into_iter()
        .filter_map(move |x| {
            // Also sample a later decision with a real incoming controller.
            let (x, last) = if rng.below(2) == 0 {
                (x, NONE)
            } else {
                let (m, owner) = a.entry.act(&a.b, x, NONE);
                let t = C4.play(&x, m);
                if C4.outcome(&t).is_some() {
                    return None;
                }
                let reply = a.entry.act(&a.b, t, NONE).0;
                let u = C4.play(&t, reply);
                if C4.outcome(&u).is_some() {
                    return None;
                }
                (u, owner)
            };
            Some((x, last))
        })
}
fn train(d: &Dirs, s: u64, blocked: &HashSet<State>, source: &Dirs, offset: u64) {
    let a = Agent::new(s);
    let columns = COLS.map(|id| extension::extended(source, &a.b, s, id));
    let mut fits = COLS.map(|_| Fit::new(WIDTH + 2 * a.b.width()));
    let mut samples = COLS.map(|_| Samples::default());
    let mut seen = HashSet::new();
    let mut ids = BufWriter::new(fs::File::create_new(format!("{}/lessons-{s}", d.work)).unwrap());
    let mut ledger = log(
        d,
        &format!("learn-{s}"),
        "step method novel unknown base_only extra_only both",
    );
    for step in 1..=UPDATES + HOLD / BATCH {
        let fitting = step <= UPDATES;
        let mut got = 0;
        for (x, last) in cases(&a, s, step, offset) {
            let id = canonical(x);
            if blocked.contains(&id) || !seen.insert(id) {
                continue;
            }
            let votes = a.b.dict.votes(&C4, &x);
            let ms = columns.each_ref().map(|c| c.choose(&C4, &x, NONE));
            if ms.iter().all(|&m| votes[m as usize] != 0) {
                continue;
            }
            got += 1;
            writeln!(ids, "{} {}", x.mine, x.theirs).unwrap();
            let cmp = Compare::new(&a, x, last);
            let initial = verdict(&a, x, cmp.base);
            for (i, m) in ms.into_iter().enumerate() {
                if votes[m as usize] != 0 {
                    continue;
                }
                let after = verdict(&a, x, (m, NONE));
                let stats = &mut samples[i];
                stats.counts[0] += 1;
                if let (Some(old), Some(new)) = (initial, after) {
                    let v = cmp.inputs(&a.b, x, last, m);
                    stats.counts[2] += usize::from(old && !new);
                    stats.counts[3] += usize::from(!old && new);
                    stats.counts[4] += usize::from(old && new);
                    if fitting && old != new {
                        fits[i].update(&v, f64::from(new))
                    } else if !fitting {
                        stats.held.push((fits[i].score(&v), old, new));
                    }
                } else {
                    stats.counts[1] += 1
                }
            }
            if got == BATCH {
                break;
            }
        }
        assert_eq!(got, BATCH);
        if step % 50 == 0 {
            for (name, v) in COLS.iter().zip(&mut samples) {
                writeln!(
                    ledger,
                    "{step} {name} {}",
                    v.counts.map(|j| j.to_string()).join(" ")
                )
                .unwrap();
                v.counts = [0; 5]
            }
        }
    }
    let mut out = log(
        d,
        &format!("threshold-{s}"),
        "method held protected gained lost threshold",
    );
    for ((id, mut sample), fit) in COLS.into_iter().zip(samples).zip(fits) {
        let (margin, gain, loss) = sample.select();
        let base = sample.held.iter().filter(|r| r.1).count();
        writeln!(
            out,
            "{id} {} {base} {gain} {loss} {margin:e}",
            sample.held.len()
        )
        .unwrap();
        let rule = Rule {
            weights: fit.w,
            margin,
            carry: 0.,
        };
        fs::write(file(d, s, 1000, id), rule.text()).unwrap();
    }
}
pub(super) fn fit(d: &Dirs, threads: usize) {
    fs::create_dir(format!("{}/rules", d.out)).unwrap();
    let mask = blocked(d);
    par::map(&ALL, threads, |_, &s| train(d, s, &mask, &main_study(), 0));
}
#[test]
fn calibration_cannot_split_tied_scores_or_tolerate_unbudgeted_loss() {
    let mut a = Samples {
        held: vec![(2., true, false), (2., false, true), (2., false, true)],
        ..Samples::default()
    };
    assert_eq!(a.select(), (f64::MAX, 0, 0));
    a.held.push((3., false, true));
    assert_eq!(a.select(), (3., 1, 0));
}

const NAMES: [&str; 7] = [
    "entry",
    "ordinary",
    "complement",
    "random",
    "ordinary_raw",
    "complement_raw",
    "random_raw",
];
struct Group {
    a: Agent,
    policies: [ChoiceGate; 3],
}
impl Group {
    fn new(d: &Dirs, s: u64) -> Self {
        let a = Agent::new(s);
        let policies = COLS.map(|id| ChoiceGate::load(d, &a, s, id));
        Self { a, policies }
    }
    fn act(&self, i: usize, x: State, k: usize) -> (u8, usize) {
        if i == 0 {
            self.a.entry.act(&self.a.b, x, k)
        } else {
            self.policies[(i - 1) % 3].act(&self.a, x, k, i <= 3)
        }
    }
}
pub(super) fn play(d: &Dirs, threads: usize, key: u64) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls sixth cpu_us",
    );
    for s in ALL {
        let group = Group::new(d, s);
        for (i, name) in NAMES.iter().enumerate() {
            let scores = games(&openings, threads, key, |x, k| {
                let (m, j) = group.act(i, x, k);
                (m, j, j == NONE)
            });
            let sum = |k: usize| scores.iter().map(|row| row.0[k]).sum::<usize>();
            assert!(i != 0 || sum(6) == 0);
            writeln!(
                out,
                "{s} {name} {} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6),
                scores.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap()
        }
        out.flush().unwrap();
    }
}

struct Proof {
    bank: bool,
    enlarged: [bool; 3],
    won: [bool; 7],
    first: [bool; 7],
}
fn verify(group: &Group, x: State) -> Proof {
    let (fixed, bank) = oracle::ceiling(&group.a.b.dict, x);
    let enlarged = group.policies.each_ref().map(|p| {
        let (single, free) = oracle::ceiling(&p.dict, x);
        assert_eq!(fixed, single & 31);
        assert!(!bank || free);
        free
    });
    let won = std::array::from_fn(|i| {
        let decide = |s, j| group.act(i, s, j);
        let ok = prove(x, NONE, &mut 5_000_000, &decide).unwrap();
        assert_eq!(ok, backward(x, NONE, &mut HashMap::new(), &decide));
        assert!(!ok || if i == 0 { bank } else { enlarged[(i - 1) % 3] });
        ok
    });
    let first = std::array::from_fn(|i| group.act(i, x, NONE).1 == NONE);
    assert!(!first[0]);
    Proof {
        bank,
        enlarged,
        won,
        first,
    }
}
pub(super) fn sealed(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
    for s in ALL {
        seen.extend(old_boards(&format!("{}/lessons-{s}", d.work)))
    }
    let keys = fs::read_to_string(format!("{}/streams.txt", d.out)).unwrap();
    let keys: Vec<u64> = keys
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(keys.len(), 4);
    assert_eq!(keys.iter().collect::<HashSet<_>>().len(), 4);
    let mut ledger = fs::File::create_new(format!("{}/draws.txt", d.out)).unwrap();
    writeln!(ledger, "panel excluded_before excluded_after").unwrap();
    for (i, key) in keys.into_iter().enumerate() {
        let n = seen.len();
        let xs = draw(&mut seen, key, threads);
        writeln!(ledger, "{i} {n} {}", seen.len()).unwrap();
        assert_eq!(seen.len(), n + 600);
        let mut clusters = vec![[0usize; 13]; xs.len()];
        let mut out = log(
            d,
            &format!("panel-{i}"),
            "history method bank enlarged entry won retained gained lost beyond_five sixth_first",
        );
        for s in ALL {
            let group = Group::new(d, s);
            let rows = par::map(&xs, threads, |_, &x| verify(&group, x));
            let entry = rows.iter().filter(|r| r.won[0]).count();
            let bank = rows.iter().filter(|r| r.bank).count();
            for (j, id) in NAMES.iter().enumerate() {
                let expanded = if j == 0 {
                    bank
                } else {
                    rows.iter().filter(|r| r.enlarged[(j - 1) % 3]).count()
                };
                let won = rows.iter().filter(|r| r.won[j]).count();
                let kept = rows.iter().filter(|r| r.won[j] && r.won[0]).count();
                let beyond = rows.iter().filter(|r| r.won[j] && !r.bank).count();
                let first = rows.iter().filter(|r| r.first[j]).count();
                writeln!(
                    out,
                    "{s} {id} {bank} {expanded} {entry} {won} {kept} {} {} {beyond} {first}",
                    won - kept,
                    entry - kept
                )
                .unwrap()
            }
            for (cluster, r) in clusters.iter_mut().zip(rows) {
                for (c, ok) in cluster.iter_mut().zip(
                    r.won
                        .into_iter()
                        .chain(r.won[1..].iter().map(|&v| v && !r.bank)),
                ) {
                    *c += usize::from(ok)
                }
            }
            out.flush().unwrap();
            println!("verified {i} {s}")
        }
        let mut hist = std::collections::BTreeMap::new();
        for c in clusters {
            *hist.entry(c).or_insert(0usize) += 1
        }
        let mut f=log(d,&format!("clusters-{i}"),"entry ordinary complement random ordinary_raw complement_raw random_raw beyond_ordinary beyond_complement beyond_random beyond_ordinary_raw beyond_complement_raw beyond_random_raw count");
        for (v, n) in hist {
            writeln!(f, "{} {n}", v.map(|x| x.to_string()).join(" ")).unwrap()
        }
    }
}

pub(super) mod handoff;
