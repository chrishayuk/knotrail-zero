//! CAPABILITY-007C. Distinguish where the gate is calibrated from how
//! often it may act. Reuse the existing scorer and sixth column exactly.
use super::*;
pub(in super::super) mod replica;
fn source_run() -> Dirs {
    Dirs {
        work: "work/realise".into(),
        out: "results/realise".into(),
    }
}
pub(in super::super) fn past(d: &Dirs, threads: usize) {
    exclude(d, threads, &source_run(), true);
}
fn exclude(d: &Dirs, threads: usize, p: &Dirs, with_lessons: bool) {
    let mut seen = blocked(p);
    if with_lessons {
        for s in ALL {
            seen.extend(old_boards(&format!("{}/lessons-{s}", p.work)))
        }
    }
    let text = fs::read_to_string(format!("{}/streams.txt", p.out)).unwrap();
    let sizes = fs::read_to_string(format!("{}/draws.txt", p.out)).unwrap();
    assert_eq!(text.split_whitespace().count(), 4);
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

const CLOSED: usize = NONE + 1;
#[derive(Clone, Copy, PartialEq)]
enum Mode {
    Root,
    Once,
    Repeat,
}
#[derive(Clone, Copy)]
struct PolicyGate {
    mode: Mode,
    threshold: f64,
}
type Move = (u8, usize);
type Comparison = (Move, u8, f64);
impl PolicyGate {
    fn choose(self, c: Comparison, k: usize) -> Move {
        let ((m, j), extra, value) = c;
        let switch = k < CLOSED && value >= self.threshold;
        let stop = k >= CLOSED || self.mode == Mode::Root || self.mode == Mode::Once && switch;
        let (mv, owner) = if switch { (extra, NONE) } else { (m, j) };
        (mv, owner + if stop { CLOSED } else { 0 })
    }
}
const LABELS: [&str; 7] = [
    "entry",
    "opening",
    "once",
    "repeat",
    "held",
    "history",
    "history_once",
];
struct Experiment {
    a: Agent,
    sixth: ChoiceGate,
}
impl Experiment {
    fn new(s: u64) -> Self {
        let a = Agent::new(s);
        let sixth = ChoiceGate::load(&source_run(), &a, s, "complement");
        Self { a, sixth }
    }
    fn entry(&self, x: State, k: usize) -> Move {
        self.a.entry.act(&self.a.b, x, k)
    }
    fn act(&self, x: State, k: usize, rule: PolicyGate) -> Move {
        if rule.threshold == f64::MAX {
            return self.entry(x, k);
        }
        if k >= CLOSED {
            let (m, j) = self.entry(x, k - CLOSED);
            return (m, j + CLOSED);
        }
        rule.choose(self.sixth.compare(&self.a, x, k), k)
    }
}
// Recover each saved incoming owner by replaying the original sampling
// stream, then check the local counts against the frozen calibration.
type Example = (State, usize, bool);
fn held(e: &Experiment, s: u64, p: &Dirs, offset: u64) -> (Vec<Example>, Vec<f64>) {
    let lines = fs::read_to_string(format!("{}/lessons-{s}", p.work)).unwrap();
    let mut saved = lines
        .lines()
        .skip(UPDATES * BATCH)
        .map(|l| {
            let (m, t) = l.split_once(' ').unwrap();
            State {
                mine: m.parse().unwrap(),
                theirs: t.parse().unwrap(),
            }
        })
        .peekable();
    let mut examples = vec![];
    let mut scores = vec![];
    let (mut kept, mut gains, mut losses) = (0, 0, 0);
    for step in UPDATES + 1..=UPDATES + HOLD / BATCH {
        let mut found = 0;
        for (x, k) in cases(&e.a, s, step, offset) {
            if saved.peek() != Some(&x) {
                continue;
            }
            saved.next();
            found += 1;
            let (base, extra, value) = e.sixth.compare(&e.a, x, k);
            if value.is_finite() {
                if let (Some(old), Some(new)) =
                    (verdict(&e.a, x, base), verdict(&e.a, x, (extra, NONE)))
                {
                    examples.push((x, k, old));
                    scores.push(value);
                    kept += usize::from(old);
                    if value >= e.sixth.rule.margin {
                        gains += usize::from(!old && new);
                        losses += usize::from(old && !new);
                    }
                }
            }
            if found == BATCH {
                break;
            }
        }
        assert_eq!(found, BATCH)
    }
    assert!(saved.next().is_none());
    let stats = fs::read_to_string(format!("{}/threshold-{s}.txt", p.out)).unwrap();
    assert!(stats.lines().any(|l| l.starts_with(&format!(
        "complement {} {kept} {gains} {losses} ",
        examples.len()
    ))));
    scores.sort_by(|a, b| b.total_cmp(a));
    let mut grid = vec![0., e.sixth.rule.margin];
    for n in [1, 5, 10, 20, 40, 80, 160, 330, 500, 750] {
        grid.push(scores[n * scores.len() / 1000]);
    }
    grid.sort_by(|a, b| b.total_cmp(a));
    grid.dedup();
    (examples, grid)
}
fn calibrate(
    e: &Experiment,
    sample: &[Example],
    grid: &[f64],
    id: &str,
    log: &mut impl Write,
) -> f64 {
    let mode = if id == "history_once" {
        Mode::Once
    } else {
        Mode::Repeat
    };
    let mut cells = vec![[0usize; 3]; grid.len()];
    let mut prior = 0;
    for &(x, k, old) in sample {
        prior += usize::from(old);
        let cache = RefCell::new(HashMap::new());
        for (&threshold, row) in grid.iter().zip(&mut cells) {
            let policy = PolicyGate { mode, threshold };
            let result = prove(x, k, &mut 8192, &|r, j| {
                let key = (r, j % CLOSED);
                let c = *cache
                    .borrow_mut()
                    .entry(key)
                    .or_insert_with(|| e.sixth.compare(&e.a, r, key.1));
                policy.choose(c, j)
            });
            row[0] += usize::from(result == Some(true));
            row[1] += usize::from(old && result == Some(true));
            row[2] += usize::from(result.is_none())
        }
    }
    let mut selected = f64::MAX;
    let mut best = (prior, prior);
    for (&t, [won, kept, censored]) in grid.iter().zip(cells) {
        writeln!(
            log,
            "{id} {} {prior} {t:e} {won} {kept} {censored}",
            sample.len()
        )
        .unwrap();
        if kept * 100 >= 99 * prior && (won, kept) > best {
            best = (won, kept);
            selected = t
        }
    }
    selected
}
pub(in super::super) fn fit(d: &Dirs, threads: usize) {
    par::map(&ALL, threads, |_, &s| {
        let e = Experiment::new(s);
        let (sample, grid) = held(&e, s, &source_run(), 0);
        let past = historical(&e, s);
        let mut trials = log(
            d,
            &format!("trials-{s}"),
            "scope size original threshold won retained inconclusive",
        );
        let mut out = log(d, &format!("selected-{s}"), "scope threshold");
        for (id, group) in [
            ("held", &sample),
            ("history", &past),
            ("history_once", &past),
        ] {
            let value = calibrate(&e, group, &grid, id, &mut trials);
            writeln!(out, "{id} {value:e}").unwrap();
        }
        println!("calibrated {s}")
    });
}

fn load(d: &Dirs, s: u64) -> (Experiment, [PolicyGate; 7]) {
    let e = Experiment::new(s);
    let table = fs::read_to_string(format!("{}/selected-{s}.txt", d.out)).unwrap();
    let threshold = |id: &str| {
        table
            .lines()
            .skip(1)
            .find_map(|line| {
                let (name, t) = line.split_once(' ').unwrap();
                (name == id).then(|| t.parse::<f64>().unwrap())
            })
            .unwrap()
    };
    let rules = LABELS.map(|id| {
        let (mode, t) = match id {
            "entry" => (Mode::Repeat, f64::MAX),
            "opening" => (Mode::Root, e.sixth.rule.margin),
            "once" => (Mode::Once, e.sixth.rule.margin),
            "repeat" => (Mode::Repeat, e.sixth.rule.margin),
            "history_once" => (Mode::Once, threshold(id)),
            _ => (Mode::Repeat, threshold(id)),
        };
        assert!(t.is_finite());
        PolicyGate { mode, threshold: t }
    });
    (e, rules)
}
pub(in super::super) fn play(d: &Dirs, threads: usize, key: u64) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls sixth cpu_us",
    );
    for s in ALL {
        let (e, rules) = load(d, s);
        for (id, rule) in LABELS.into_iter().zip(rules) {
            let values = games(&openings, threads, key, |x, k| {
                let (m, j) = e.act(x, k, rule);
                (m, j, j % CLOSED == NONE)
            });
            let sum = |k: usize| values.iter().map(|r| r.0[k]).sum::<usize>();
            assert!(id != "entry" || sum(6) == 0);
            assert!(rule.mode == Mode::Repeat || values.iter().all(|v| v.0[6] <= 2));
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

struct Outcome {
    original: bool,
    bank: bool,
    expanded: bool,
    won: [bool; 7],
    switched: [bool; 7],
}
fn assess(e: &Experiment, rules: &[PolicyGate; 7], x: State) -> Outcome {
    let (fixed, bank) = oracle::ceiling(&e.a.b.dict, x);
    let (larger, expanded) = oracle::ceiling(&e.sixth.dict, x);
    assert_eq!(fixed, larger & 31);
    assert!(!bank || expanded);
    let original = prove(x, NONE, &mut 5_000_000, &|y, k| {
        Rule::base().act(&e.a.b, y, k)
    })
    .unwrap();
    let switched = rules.map(|p| e.act(x, NONE, p).1 % CLOSED == NONE);
    let won = rules.map(|rule| {
        let decide = |y, j| e.act(y, j, rule);
        let ok = prove(x, NONE, &mut 5_000_000, &decide).unwrap();
        assert_eq!(ok, backward(x, NONE, &mut HashMap::new(), &decide));
        assert!(!ok || expanded);
        ok
    });
    assert_eq!(switched[1..4], [switched[1]; 3]);
    if switched[1] {
        assert_eq!(won[1], won[2])
    } else {
        assert_eq!(won[0], won[1])
    }
    assert_eq!(
        won[3],
        prove(x, NONE, &mut 5_000_000, &|y, j| e
            .sixth
            .act(&e.a, y, j, true))
        .unwrap()
    );
    Outcome {
        original,
        bank,
        expanded,
        won,
        switched,
    }
}
pub(in super::super) fn sealed(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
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
        let mut clusters = vec![[0usize; 7]; xs.len()];
        let mut out=log(d,&format!("panel-{i}"),"history method five six original entry won kept_original kept_entry gained lost beyond_five sixth_first");
        let mut freq = log(
            d,
            &format!("transition-{i}"),
            "history switched_at_root entry opening once repeat count",
        );
        for s in ALL {
            let (e, rules) = load(d, s);
            let rows = par::map(&xs, threads, |_, &x| assess(&e, &rules, x));
            let mut hist = std::collections::BTreeMap::new();
            for (c, v) in clusters.iter_mut().zip(&rows) {
                let f = [v.switched[1], v.won[0], v.won[1], v.won[2], v.won[3]];
                *hist.entry(f.map(usize::from)).or_insert(0usize) += 1;
                for (n, y) in c.iter_mut().zip(v.won) {
                    *n += usize::from(y)
                }
            }
            for (flags, n) in hist {
                writeln!(freq, "{s} {} {n}", flags.map(|j| j.to_string()).join(" ")).unwrap()
            }
            for (j, id) in LABELS.iter().enumerate() {
                let mut sums = [0usize; 11];
                for r in &rows {
                    let (b, w) = (r.won[0], r.won[j]);
                    let fields = [
                        r.bank,
                        r.expanded,
                        r.original,
                        b,
                        w,
                        w && r.original,
                        w && b,
                        w && !b,
                        !w && b,
                        w && !r.bank,
                        r.switched[j],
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
        let mut f = log(
            d,
            &format!("clusters-{i}"),
            "entry opening once repeat held history history_once count",
        );
        for (c, n) in counts {
            writeln!(f, "{} {n}", c.map(|v| v.to_string()).join(" ")).unwrap()
        }
    }
}
#[test]
fn opening_only_and_once_return_to_entry_with_the_right_owner() {
    let mut policy = PolicyGate {
        mode: Mode::Root,
        threshold: 0.,
    };
    let pass = ((1, 2), 3, -1.);
    let hit = ((1, 2), 3, 1.);
    assert_eq!(policy.choose(pass, NONE), (1, 2 + CLOSED));
    assert_eq!(policy.choose(hit, NONE), (3, NONE + CLOSED));
    policy.mode = Mode::Once;
    assert_eq!(policy.choose(pass, NONE), (1, 2));
    assert_eq!(policy.choose(hit, 2), (3, NONE + CLOSED));
    assert_eq!(policy.choose(hit, NONE + CLOSED), (1, 2 + CLOSED));
}

fn historical(e: &Experiment, s: u64) -> Vec<Example> {
    let (xs, _) = learn::panel(&e.a.b, s);
    xs.into_iter()
        .map(|(x, _)| {
            let old = prove(x, NONE, &mut 5_000_000, &|y, k| e.entry(y, k)).unwrap();
            (x, NONE, old)
        })
        .collect()
}
