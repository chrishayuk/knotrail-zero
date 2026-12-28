use super::*;
use knotrail_zero::policy::{CompiledPolicy, Policy};
const METHODS: [&str; 18] = [
    "ab",
    "shared",
    "ten",
    "quarter",
    "template",
    "adaptive",
    "route",
    "hold",
    "canonical",
    "frame",
    "plain25",
    "tied25",
    "plain50",
    "tied50",
    "plain100",
    "tied100",
    "plain_pool",
    "tied_one",
];
const BANKS: usize = 10;
struct Suite {
    model: sharing::Player,
    students: Vec<CompiledPolicy>,
}
impl Suite {
    fn load(d: &Dirs, s: u64) -> Self {
        let mut students = vec![];
        for g in prospective::STEPS {
            for tied in [false, true] {
                let raw = fs::read_to_string(prospective::path(d, s, tied, g)).unwrap();
                students.push(Policy::from_text(&raw).unwrap().compile(&C4));
            }
        }
        Self {
            model: sharing::Player::load(d, s),
            students,
        }
    }
    fn act(&self, i: usize, x: State, k: usize) -> Move {
        if i < BANKS {
            return self.model.act(METHODS[i], x, k);
        }
        let (j, pair) = match METHODS[i] {
            "plain_pool" => (4, true),
            "tied_one" => (5, false),
            _ => (i - BANKS, i % 2 == 1),
        };
        let p = &self.students[j];
        let r = reflect(x);
        let mut best = (f64::NEG_INFINITY, 0);
        for &m in C4.moves(&x).as_slice() {
            let mut v = p.raw(&x, C4.landing(&x, m));
            if pair {
                v += p.raw(&r, C4.landing(&r, 6 - m))
            }
            if v > best.0 || (pair && x > r && v == best.0) {
                best = (v, m)
            }
        }
        (best.1, NONE)
    }
}
type Wins = [bool; METHODS.len()];
struct Row {
    wins: Wins,
    mirror: Wins,
    same: Wins,
    old: bool,
}
fn one(d: &Dirs, s: u64, xs: &[State], stage: &str) {
    let suite = Suite::load(d, s);
    let mut rows = Vec::new();
    for &x in xs {
        let y = reflect(x);
        let mut r = Row {
            wins: [false; METHODS.len()],
            mirror: [false; METHODS.len()],
            same: [false; METHODS.len()],
            old: false,
        };
        for (i, &name) in METHODS.iter().enumerate() {
            let memo = RefCell::new(HashMap::new());
            let act = |u, k| {
                *memo
                    .borrow_mut()
                    .entry((u, k))
                    .or_insert_with(|| suite.act(i, u, k))
            };
            r.wins[i] = stamp(x, act);
            r.mirror[i] = stamp(y, act);
            r.same[i] = act(x, NONE).0 == 6 - act(y, NONE).0;
            if name == "frame" && x != y {
                assert!(r.same[i]);
                assert_eq!(r.wins[i], r.mirror[i])
            }
        }
        rows.push(r)
    }
    // Reference inventory is strictly the 896 recorded configurations for this seed.
    let mut pending = rows
        .iter()
        .enumerate()
        .filter_map(|(i, r)| (!r.wins[0] && !r.wins[1] && r.wins.iter().any(|a| *a)).then_some(i))
        .collect::<Vec<_>>();
    inventory::visit(s, &mut |_, _, _, f| {
        pending.retain(|&i| {
            rows[i].old = stamp(xs[i], f);
            !rows[i].old
        })
    });
    let mut out = log(
        d,
        &format!("{stage}-{s}"),
        "panel index wins reflected same_move known_outside_union",
    );
    let bits = |v: Wins| {
        v.iter()
            .enumerate()
            .fold(0u32, |m, (i, &b)| m | (u32::from(b) << i))
    };
    for (i, r) in rows.into_iter().enumerate() {
        writeln!(
            out,
            "{} {} {} {} {} {}",
            i / 600,
            i % 600,
            bits(r.wins),
            bits(r.mirror),
            bits(r.same),
            usize::from(r.old)
        )
        .unwrap();
    }
    println!("{stage} history {s} complete")
}
pub(super) fn evaluate(d: &Dirs, threads: usize, stage: &str) {
    discover::verify(&parent_study());
    let xs = if stage == "spent" {
        read_states(&format!("{}/spent", d.work))
    } else {
        let mut seen = blocked(d);
        let n = seen.len();
        assert!(n > 7_117_554);
        let xs = panels(d, &mut seen, threads);
        assert_eq!(seen.len(), n + 2400);
        let mut ledger = log(d, "draws", "panel roots symmetric excluded_after");
        for (i, v) in xs.as_chunks::<600>().0.iter().enumerate() {
            writeln!(
                ledger,
                "{i} 600 {} {}",
                v.iter().filter(|&&x| x == reflect(x)).count(),
                n + 600 * (i + 1)
            )
            .unwrap();
        }
        xs
    };
    assert_eq!(xs.len(), 2400);
    let mut methods = log(d, &format!("{stage}-methods"), "bit method");
    for (i, m) in METHODS.iter().enumerate() {
        writeln!(methods, "{i} {m}").unwrap()
    }
    par::map(&ALL, threads, |_, &s| one(d, s, &xs, stage));
}
pub(super) fn play(d: &Dirs, threads: usize, key: u64) {
    discover::verify(&parent_study());
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history player wins draws losses calls cpu_us",
    );
    for s in ALL {
        let suite = Suite::load(d, s);
        for (i, name) in METHODS.iter().enumerate() {
            let scores = games(&openings, threads, key, |x, k| {
                let (m, j) = suite.act(i, x, k);
                (m, j, j % (NONE + 1) == NONE)
            });
            let sum = |i: usize| scores.iter().map(|v| v.0[i]).sum::<usize>();
            writeln!(
                out,
                "{s} {name} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                scores.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap();
        }
        out.flush().unwrap();
    }
}
