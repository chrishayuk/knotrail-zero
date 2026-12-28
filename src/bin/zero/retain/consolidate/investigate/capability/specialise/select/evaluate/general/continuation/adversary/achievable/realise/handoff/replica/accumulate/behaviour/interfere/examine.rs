use super::*;
use context::Model;
pub(super) struct PanelRow {
    pub(super) result: Vec<bool>,
    original: bool,
    component: bool,
    old: bool,
    ever: bool,
}
pub(super) fn models(d: &Dirs, s: u64) -> (Vec<String>, Vec<Model>, Vec<bool>) {
    let mut names = vec!["entry".to_string(), "ab".into(), "archive".into()];
    let mut models = vec![];
    let mut accepted = vec![false; 3];
    let data = fs::read_to_string(format!("{}/fit-{s}.txt", d.out)).unwrap();
    let extra = fs::read_to_string(format!("{}/lock-{s}.txt", d.out)).unwrap();
    for line in data.lines().skip(1).chain(extra.lines().skip(1)) {
        let row: Vec<_> = line.split_whitespace().collect();
        let id = row[0];
        accepted.push(row[13] == "1");
        names.push(id.into());
        models.push(Model::read(&format!("{}/rules/{s}-{id}.txt", d.out)))
    }
    (names, models, accepted)
}
fn measure(p: &Shared, x: State, plans: &[Plan], models: &[Model], past: &[Plan]) -> PanelRow {
    let memo = RefCell::new(HashMap::new());
    let get = |x, k| {
        *memo.borrow_mut().entry((x, k)).or_insert_with(|| Node {
            x,
            k,
            c: p.options(x, k),
        })
    };
    let judge = |v: &Plan| stamp(x, |y, k| v.act(&get(y, k).c));
    let mut result: Vec<_> = plans.iter().map(judge).collect();
    for m in models {
        result.push(stamp(x, |y, k| m.direct(p, get(y, k))))
    }
    let original = stamp(x, |y, k| get(y, k).c.actions[4]);
    let mut r = PanelRow {
        result,
        original,
        component: false,
        old: false,
        ever: false,
    };
    if !r.result[0] && r.result.iter().any(|&v| v) {
        r.component = original
            || (1..=3).any(|i| stamp(x, |y, k| get(y, k).c.actions[i]))
            || (0..5).any(|i| stamp(x, |y, k| get(y, k).c.solos[i]));
        r.old = r.component || r.result[1] || r.result[2] || past.iter().any(judge);
    }
    r
}
fn one(d: &Dirs, s: u64, xs: &[State], campaign: Campaign) -> Vec<Vec<bool>> {
    let p = bank(s);
    let prior = tables(&prior_run(), s);
    let plans = [Plan::fixed(&[]), ab(), endpoint(&prior, "archive")];
    let (names, models, accepted) = campaign.roster(d, s);
    let mut past = super::super::qualify::previous_tables(s);
    for (_, _, v) in prior {
        if !past.iter().any(|u| u.0 == v.0) {
            past.push(v)
        }
    }
    let mut trials: Vec<_> = xs
        .iter()
        .map(|&x| measure(&p, x, &plans, &models, &past))
        .collect();
    let mut check = |external: bool, act: &dyn Fn(State, usize) -> Move| {
        for (&x, r) in xs.iter().zip(&mut trials) {
            if r.result[0] || !r.result.iter().any(|&v| v) {
                continue;
            }
            let win = if external { &mut r.old } else { &mut r.ever };
            if !*win {
                *win = stamp(x, act)
            }
        }
    };
    outside(s, |_, f| check(true, f));
    inventory::visit(s, &mut |_, _, _, f| check(false, f));
    if let Campaign::Trust = campaign {
        for m in models_for_previous(s) {
            check(true, &|x, k| {
                m.direct(
                    &p,
                    Node {
                        x,
                        k,
                        c: p.options(x, k),
                    },
                )
            })
        }
        trust::mirrors(d, s, xs, &names, &models, &trials);
    }
    let mut f=log(d,&format!("audit-{s}"),"method panel wins kept_ab added_ab lost_ab kept_entry added_entry lost_entry historic896 recovery discovery composition old kept_old gained_step lost_step");
    let mut prev = 1;
    for (id, name) in names.iter().enumerate() {
        if name == "lock1" {
            prev = 1
        }
        for (panel, group) in trials.as_chunks::<600>().0.iter().enumerate() {
            let mut n = [0usize; 15];
            for r in group {
                let w = r.result[id];
                let e = r.result[0];
                let a = r.result[1];
                let g = w && !e;
                let prior = r.result[if name.starts_with("step") || name.starts_with("lock") {
                    prev
                } else {
                    1
                }];
                let flags = [
                    w,
                    w && a,
                    w && !a,
                    a && !w,
                    w && e,
                    g,
                    e && !w,
                    g && r.ever,
                    g && (r.ever || r.old),
                    g && !r.ever && !r.old,
                    g && !r.component,
                    r.original,
                    w && r.original,
                    w && !prior,
                    !w && prior,
                ];
                for (z, b) in n.iter_mut().zip(flags) {
                    *z += usize::from(b)
                }
            }
            writeln!(f, "{name} {panel} {}", n.map(|a| a.to_string()).join(" ")).unwrap();
        }
        if accepted[id] {
            prev = id
        }
    }
    println!("qualified {s}");
    trials.into_iter().map(|r| r.result).collect()
}
fn models_for_previous(s: u64) -> Vec<Model> {
    models(&trust::prior(), s).1
}
#[derive(Clone, Copy)]
pub(super) enum Campaign {
    Interfere,
    Trust,
}
impl Campaign {
    fn roster(self, d: &Dirs, s: u64) -> (Vec<String>, Vec<Model>, Vec<bool>) {
        match self {
            Self::Interfere => models(d, s),
            Self::Trust => trust::roster(d, s),
        }
    }
}
pub(super) fn seal(d: &Dirs, threads: usize) {
    examine(d, threads, Campaign::Interfere)
}
pub(super) fn examine(d: &Dirs, threads: usize, campaign: Campaign) {
    let mut seen = blocked(d);
    assert_eq!(
        seen.len(),
        match campaign {
            Campaign::Interfere => 7_093_970,
            Campaign::Trust => 7_112_754,
        }
    );
    let stream = fs::read_to_string(format!("{}/streams.txt", d.out)).unwrap();
    let mut logbook = log(d, "draws", "panel excluded_before excluded_after");
    let mut xs = vec![];
    for (i, k) in stream.split_whitespace().enumerate() {
        let n = seen.len();
        xs.extend(draw(&mut seen, k.parse().unwrap(), threads));
        assert_eq!(seen.len(), n + 600);
        writeln!(logbook, "{i} {n} {}", seen.len()).unwrap()
    }
    drop(logbook);
    drop(seen);
    assert_eq!(xs.len(), 2400);
    let scores = par::map(&ALL, threads, |_, &s| one(d, s, &xs, campaign));
    let (names, _, _) = campaign.roster(d, ALL[0]);
    let mut out = log(d, "clusters", &format!("panel {} count", names.join(" ")));
    for b in 0..4 {
        let mut h = BTreeMap::new();
        for i in 600 * b..600 * (b + 1) {
            let mut totals = vec![0usize; names.len()];
            for run in &scores {
                for (z, &v) in totals.iter_mut().zip(&run[i]) {
                    *z += usize::from(v)
                }
            }
            *h.entry(totals).or_insert(0usize) += 1
        }
        for (v, n) in h {
            writeln!(
                out,
                "{b} {} {n}",
                v.iter()
                    .map(|x| x.to_string())
                    .collect::<Vec<_>>()
                    .join(" ")
            )
            .unwrap()
        }
    }
}
pub(super) fn play(d: &Dirs, threads: usize, key: u64) {
    matches(d, threads, key, Campaign::Interfere)
}
pub(super) fn matches(d: &Dirs, threads: usize, key: u64, campaign: Campaign) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut w = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls cpu_us",
    );
    for s in ALL {
        let p = bank(s);
        let (names, models, _) = campaign.roster(d, s);
        let archive = endpoint(&tables(&prior_run(), s), "archive");
        let base = ab();
        let methods: &[&str] = match campaign {
            Campaign::Trust => &["entry", "ab", "full", "n1", "n2", "n5", "draft", "adaptive"],
            Campaign::Interfere => &[
                "entry", "ab", "archive", "votes", "depth4", "step10", "support", "lock10",
            ],
        };
        for &name in methods {
            let id = names.iter().position(|v| v == name).unwrap();
            let scores = games(&openings, threads, key, |x, k| {
                let (m, j) = match id {
                    0 => p.a.entry.act(&p.a.b, x, k),
                    1 => base.act(&p.options(x, k)),
                    2 => archive.act(&p.options(x, k)),
                    _ => models[id - 3].direct(
                        &p,
                        Node {
                            x,
                            k,
                            c: p.options(x, k),
                        },
                    ),
                };
                (m, j, j == NONE)
            });
            let sum = |i: usize| scores.iter().map(|r| r.0[i]).sum::<usize>();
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
pub(super) fn recommend(d: &Dirs, args: &[String]) {
    let s = arg(args, "history", 101u64);
    let name = arg(args, "arm", "step10".to_string());
    let p = portable::load_bank(&arg(
        args,
        "file",
        format!("results/accumulate/players/{s}.zero"),
    ));
    let m = Model::read(&arg(
        args,
        "rules",
        format!("{}/rules/{s}-{name}.txt", d.out),
    ));
    let decide = |x, k| {
        m.direct(
            &p,
            Node {
                x,
                k,
                c: p.options(x, k),
            },
        )
    };
    let mut x = C4.start();
    let mut k = NONE;
    for c in arg(args, "start", String::new()).bytes() {
        x = portable::apply(x, portable::column(c))
    }
    for c in arg(args, "replies", String::new()).bytes() {
        assert!(C4.outcome(&x).is_none());
        let (a, j) = decide(x, k);
        x = portable::apply(portable::apply(x, a), portable::column(c));
        k = j
    }
    assert!(C4.outcome(&x).is_none());
    let (a, j) = decide(x, k);
    println!("move {} owner {j}", a + 1)
}
