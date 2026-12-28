//! Draw after freezing. Keep joint counts and clusters, never examination boards.
use super::*;
fn keys(d: &Dirs) -> Vec<u64> {
    let v: Vec<_> = fs::read_to_string(format!("{}/streams.txt", d.out))
        .unwrap()
        .split_whitespace()
        .map(|v| v.parse().unwrap())
        .collect();
    assert_eq!(v.len(), 4);
    assert_eq!(v.iter().collect::<BTreeSet<_>>().len(), 4);
    v
}
pub(super) fn previous_tables(s: u64) -> Vec<Plan> {
    let d = previous_run();
    let mut past = vec![ab(), Plan::fixed(&[1, 2, 3])];
    for arm in ["strict", "free"] {
        let n = fs::read_to_string(format!("{}/train-{s}.txt", d.out))
            .unwrap()
            .lines()
            .filter(|x| x.starts_with(arm) && x.split_whitespace().nth(7) == Some("1"))
            .count();
        for i in 1..=n {
            past.push(Plan::read(&d, s, &format!("{arm}-accepted-{i}")))
        }
    }
    past
}
struct Row {
    wins: Vec<bool>,
    component: bool,
    old: bool,
    past: bool,
    external: bool,
    history: bool,
}
fn inspect(p: &Shared, x: State, plans: &[Plan], previous: &[Plan]) -> Row {
    let memo = RefCell::new(HashMap::new());
    let options = |y, k| {
        *memo
            .borrow_mut()
            .entry((y, k))
            .or_insert_with(|| p.options(y, k))
    };
    let test = |plan: &Plan| stamp(x, |y, k| plan.act(&options(y, k)));
    let wins: Vec<_> = plans.iter().map(test).collect();
    let old = stamp(x, |y, k| options(y, k).actions[4]);
    let mut r = Row {
        component: false,
        old,
        past: false,
        external: false,
        history: false,
        wins,
    };
    if !r.wins[0] && r.wins.iter().any(|&v| v) {
        r.component = old
            || (1..=3).any(|i| stamp(x, |y, k| options(y, k).actions[i]))
            || (0..5).any(|i| stamp(x, |y, k| options(y, k).solos[i]));
        r.past = previous.iter().any(test)
    }
    r
}
fn history(d: &Dirs, s: u64, xs: &[State]) -> Vec<Vec<usize>> {
    let p = bank(s);
    let ts = tables(d, s);
    let mut unique: Vec<Plan> = vec![];
    let ids: Vec<_> = ts
        .iter()
        .map(|(_, _, v)| {
            unique.iter().position(|u| v.0 == u.0).unwrap_or_else(|| {
                unique.push(*v);
                unique.len() - 1
            })
        })
        .collect();
    assert_eq!(unique[0].0, Plan::fixed(&[]).0);
    let previous = previous_tables(s);
    let mut rows: Vec<_> = xs
        .iter()
        .map(|&x| inspect(&p, x, &unique, &previous))
        .collect();
    let mut check = |external: bool, act: &dyn Fn(State, usize) -> Move| {
        for (&x, r) in xs.iter().zip(&mut rows) {
            if r.wins[0] || !r.wins.iter().any(|&v| v) {
                continue;
            }
            let field = if external {
                &mut r.external
            } else {
                &mut r.history
            };
            if !*field {
                *field = stamp(x, act)
            }
        }
    };
    outside(s, |_, f| check(true, f));
    inventory::visit(s, &mut |_, _, _, f| check(false, f));
    let get = |name: &str| {
        ids[ts
            .iter()
            .position(|(id, n, _)| id == name && *n == 0)
            .unwrap()]
    };
    let ab_id = get("ab");
    let mut traces=log(d,&format!("audit-{s}"),"variant step panel won kept_entry gained lost historic896 recovered discovery composition from_ab lost_ab kept100 added100 trans_gain trans_loss");
    let endpoints = ts.iter().filter(|(_, step, _)| *step == 0).count();
    let mut scores = vec![Vec::with_capacity(endpoints); xs.len()];
    let mut last = BTreeMap::new();
    for ((name, step, _), &id) in ts.iter().zip(&ids) {
        let base = if name.starts_with("team") || name.starts_with("ab-") || name == "archive" {
            ab_id
        } else if name == "prune" {
            get("archive")
        } else if name.starts_with("strict-") {
            get("strict")
        } else {
            0
        };
        let before = last.insert(name, id).unwrap_or(base);
        for (panel, chunk) in rows.as_chunks::<600>().0.iter().enumerate() {
            let mut n = [0usize; 14];
            for (i, r) in chunk.iter().enumerate() {
                let win = r.wins[id];
                let e = r.wins[0];
                let a = r.wins[ab_id];
                let g = win && !e;
                let known = r.component || r.history || r.external || r.past;
                let flags = [
                    win,
                    win && e,
                    g,
                    e && !win,
                    g && r.history,
                    g && known,
                    g && !known,
                    g && !r.component,
                    win && !a,
                    a && !win,
                    win && r.old,
                    win && r.old && !e,
                    win && !r.wins[before],
                    !win && r.wins[before],
                ];
                for (z, b) in n.iter_mut().zip(flags) {
                    *z += usize::from(b)
                }
                if *step == 0 {
                    scores[600 * panel + i].push(usize::from(win))
                }
            }
            writeln!(
                traces,
                "{name} {step} {panel} {}",
                n.map(|v| v.to_string()).join(" ")
            )
            .unwrap()
        }
    }
    println!("history {s}: {} distinct plans", unique.len());
    scores
}
pub(in super::super) fn qualify(d: &Dirs, threads: usize) {
    let prev = previous_run();
    let mut seen = blocked(&prev);
    assert_eq!(seen.len(), 7_089_170);
    for key in keys(&prev) {
        draw(&mut seen, key, threads);
    }
    assert_eq!(seen.len(), 7_091_570);
    let mut roots = vec![];
    let mut ledger = log(d, "draws", "panel excluded_before excluded_after");
    for (i, key) in keys(d).into_iter().enumerate() {
        let n = seen.len();
        roots.extend(draw(&mut seen, key, threads));
        assert_eq!(seen.len(), n + 600);
        writeln!(ledger, "{i} {n} {}", seen.len()).unwrap()
    }
    drop(seen);
    drop(ledger);
    let scores = par::map(&ALL, threads, |_, &s| history(d, s, &roots));
    let tags = tables(d, ALL[0])
        .into_iter()
        .filter(|(_, n, _)| *n == 0)
        .map(|t| t.0)
        .collect::<Vec<_>>();
    let mut w = log(d, "clusters", &format!("panel {} count", tags.join(" ")));
    for panel in 0..4 {
        let mut hist = BTreeMap::new();
        for i in 600 * panel..600 * (panel + 1) {
            let mut totals = vec![0usize; tags.len()];
            for run in &scores {
                assert_eq!(run[i].len(), tags.len());
                for (z, v) in totals.iter_mut().zip(&run[i]) {
                    *z += v
                }
            }
            *hist.entry(totals).or_insert(0usize) += 1
        }
        for (values, n) in hist {
            writeln!(
                w,
                "{panel} {} {n}",
                values
                    .iter()
                    .map(|v| v.to_string())
                    .collect::<Vec<_>>()
                    .join(" ")
            )
            .unwrap()
        }
    }
}
pub(in super::super) fn compare(d: &Dirs, threads: usize, key: u64) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut w = log(
        d,
        &format!("match-{key}"),
        "history method wins draws losses calls cpu_us",
    );
    for s in ALL {
        let p = bank(s);
        let ts = tables(d, s);
        for name in [
            "entry",
            "ab",
            "entry-whole",
            "entry-cell",
            "first",
            "last",
            "team10",
            "archive",
        ] {
            let plan = endpoint(&ts, name);
            let scores = games(&openings, threads, key, |x, k| {
                let (m, j) = if name == "entry" {
                    p.a.entry.act(&p.a.b, x, k)
                } else {
                    plan.act(&p.options(x, k))
                };
                (m, j, j == NONE)
            });
            let sum = |k: usize| scores.iter().map(|r| r.0[k]).sum::<usize>();
            writeln!(
                w,
                "{s} {name} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                scores.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap()
        }
        w.flush().unwrap()
    }
}
