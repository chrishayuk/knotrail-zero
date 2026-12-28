//! Qualification is the only stage with access to the fresh force roots.
//! The historical inventory is queried only after direct outcomes are fixed.
use super::*;
const ROUTES: [&str; 9] = [
    "ab", "shared", "frame", "reset", "sticky", "vote", "discard", "learn", "compact",
];
const COUNT: usize = 19 + ROUTES.len();
fn direct(p: &CompiledPolicy, x: State) -> Move {
    let y = reflect(x);
    let mut top = (f64::NEG_INFINITY, 0);
    for &m in C4.moves(&x).as_slice() {
        let score = p.raw(&x, C4.landing(&x, m)) + p.raw(&y, C4.landing(&y, 6 - m));
        if score > top.0 || (x > y && score == top.0) {
            top = (score, m)
        }
    }
    (top.1, NONE)
}
struct Suite {
    policies: Vec<CompiledPolicy>,
    names: Vec<String>,
    router: source::Router,
    compact: usize,
}
impl Suite {
    fn new(d: &Dirs, s: u64, g: usize, step: usize) -> Self {
        let mut policies = vec![memory::student(s, 100).compile(&C4)];
        let mut names = vec!["entry".to_string()];
        for mode in ["matched", "own"] {
            for arm in memory::ARMS.chars() {
                let path = memory::path(d, s, arm, mode, g);
                let p = Policy::from_text(&fs::read_to_string(path).unwrap()).unwrap();
                policies.push(p.compile(&C4));
                names.push(format!("{mode}-{arm}"))
            }
        }
        names.extend(ROUTES.map(str::to_string));
        assert_eq!(names.len(), COUNT);
        let compact = fs::read_to_string(format!("{}/rules/compact-{s}.txt", d.out))
            .unwrap()
            .trim()
            .parse()
            .unwrap();
        Self {
            policies,
            names,
            router: source::Router::load(d, s, step),
            compact,
        }
    }
    fn act(&self, i: usize, x: State, k: usize) -> Move {
        if i < self.policies.len() {
            return direct(&self.policies[i], x);
        }
        if self.names[i] == "compact" {
            let (m, j) = self.router.act("frame", x, k);
            let u = j % (NONE + 1);
            return (
                m,
                if self.compact >> u & 1 != 0 {
                    j
                } else {
                    j - u + NONE
                },
            );
        }
        self.router.act(&self.names[i], x, k)
    }
}
pub(super) fn exclude(d: &Dirs) {
    let mut seen = blocked(&previous());
    let spent = read_states(&format!("{}/spent", d.work));
    assert_eq!(spent.len(), 2400);
    for x in spent {
        assert!(seen.insert(canonical(x)))
    }
    for s in ALL {
        let data = fs::read_to_string(format!("{}/source-{s}.txt", d.out)).unwrap();
        let outcomes = data
            .lines()
            .skip(1)
            .map(|l| l.split_whitespace().last().unwrap().parse::<u32>().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(outcomes.len(), 2400);
        // Diagnostic compression control selected on previously spent panels only.
        let mask = (0u32..32)
            .filter(|m| outcomes.iter().all(|&w| w >> m & 1 == w >> 31))
            .min_by_key(|m| m.count_ones())
            .unwrap();
        fs::write(
            format!("{}/rules/compact-{s}.txt", d.out),
            format!("{mask}\n"),
        )
        .unwrap();
        for prefix in ["input", "consulted"] {
            let raw = read_states(&format!("{}/{prefix}-{s}", d.work));
            if prefix == "input" {
                assert_eq!(raw.len(), 57600)
            }
            seen.extend(raw.into_iter().map(canonical))
        }
    }
    let mut sorted = seen.into_iter().collect::<Vec<_>>();
    sorted.sort_unstable();
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in sorted {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap();
    }
}
fn evaluate(d: &Dirs, s: u64, xs: &[State]) {
    let v = Suite::new(d, s, 100, 500);
    let early = [25, 50].map(|g| memory::student(s, g).compile(&C4));
    let mut flags = vec![];
    let mut openings = vec![];
    let mut prior = vec![false; xs.len()];
    for (t, &x) in xs.iter().enumerate() {
        let mut w = 0u32;
        let mut moves = String::new();
        for i in 0..COUNT {
            let act = |z, k| v.act(i, z, k);
            let m = act(x, NONE).0;
            moves.push(char::from(b'0' + m));
            if stamp(x, act) {
                w |= 1 << i
            }
        }
        assert_eq!(w >> 1 & 1, w >> 10 & 1);
        assert_eq!(moves.as_bytes()[1], moves.as_bytes()[10]);
        // Every provenance variant retains the fixed-frame opening column.
        assert!(moves.as_bytes()[21..]
            .iter()
            .all(|&m| m == moves.as_bytes()[21]));
        if w != 0 {
            prior[t] = early.iter().any(|p| stamp(x, |z, _| direct(p, z)))
        }
        flags.push(w);
        openings.push(moves);
    }
    let mut known = vec![false; xs.len()];
    let mut pending = (0..xs.len()).filter(|&i| flags[i] != 0).collect::<Vec<_>>();
    inventory::visit(s, &mut |_, _, _, act| {
        pending.retain(|&i| {
            known[i] = stamp(xs[i], act);
            !known[i]
        })
    });
    let mut out = log(
        d,
        &format!("exam-{s}"),
        "index guarantees opening early inventory",
    );
    for i in 0..xs.len() {
        writeln!(
            out,
            "{i} {} {} {} {}",
            flags[i],
            openings[i],
            u8::from(prior[i]),
            u8::from(known[i])
        )
        .unwrap();
    }
    println!("qualified {s}");
}
pub(super) fn seal(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
    let n = seen.len();
    assert!(n > 7_217_691);
    let xs = panels(d, &mut seen, threads);
    assert_eq!(seen.len(), n + 2400);
    let mut f = log(d, "draws", "panel excluded_before roots symmetric");
    for (i, b) in xs.as_chunks::<600>().0.iter().enumerate() {
        writeln!(
            f,
            "{i} {} 600 {}",
            n + 600 * i,
            b.iter().filter(|&&x| x == reflect(x)).count()
        )
        .unwrap()
    }
    drop(f);
    drop(seen);
    par::map(&ALL, threads, |_, &s| evaluate(d, s, &xs));
}
pub(super) fn play(d: &Dirs, threads: usize) {
    let mut f = log(d, "play", "history bit arm wins draws losses calls cpu_us");
    let starts = knotrail_zero::arena::openings(&C4, 4);
    for s in ALL {
        let v = Suite::new(d, s, 100, 500);
        for (i, name) in v.names.iter().enumerate() {
            let games = games(&starts, threads, 242010, |x, k| {
                let (m, j) = v.act(i, x, k);
                (m, j, j % (NONE + 1) == NONE)
            });
            let sum = |j: usize| games.iter().map(|r| r.0[j]).sum::<usize>();
            writeln!(
                f,
                "{s} {i} {name} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                games.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap();
        }
        f.flush().unwrap()
    }
}
pub(super) fn progress(d: &Dirs, s: u64, xs: &[State]) {
    let mut f = log(
        d,
        &format!("progress-{s}"),
        "generation routing_step arm wins retained gained lost different_moves",
    );
    for (g, step) in [(10, 25), (25, 100), (50, 250), (100, 500)] {
        let v = Suite::new(d, s, g, step);
        let mut counts = [[0usize; 5]; COUNT];
        for &x in xs {
            let mut wins = [false; COUNT];
            let mut moves = [0; COUNT];
            for i in 0..COUNT {
                if i == 19 || i == 20 {
                    continue;
                }
                moves[i] = v.act(i, x, NONE).0;
                wins[i] = stamp(x, |z, k| v.act(i, z, k));
            }
            for (i, row) in counts.iter_mut().enumerate() {
                let base = if i < 19 { 0 } else { 21 };
                let compare = if i < 19 { 1 } else { 21 };
                let (a, b) = (wins[base], wins[i]);
                for (n, v) in
                    row.iter_mut()
                        .zip([b, b && a, b && !a, !b && a, moves[i] != moves[compare]])
                {
                    *n += usize::from(v)
                }
            }
        }
        for (i, name) in v.names.iter().enumerate() {
            if i == 19 || i == 20 {
                continue;
            }
            writeln!(
                f,
                "{g} {step} {name} {}",
                counts[i].map(|n| n.to_string()).join(" ")
            )
            .unwrap()
        }
    }
}
