//! Retrospective provenance of the exact 007D union. No persistent keys.
use super::*;
use std::collections::BTreeMap;
pub(super) type Archive = BTreeMap<u64, Vec<(State, [bool; 5])>>;
fn audit(d: &Dirs, s: u64, xs: &[(State, [bool; 5])]) {
    let mut w = log(d, &format!("inventory-{s}"), "source checkpoint cases won");
    let mut ever = vec![0usize; xs.len()];
    let mut test = |family: usize, kind: &str, id: &str, act: &dyn Fn(State, usize) -> Move| {
        let mut total = 0;
        for (j, (x, t)) in xs.iter().enumerate() {
            let win = stamp(*x, act);
            if family == 1 && id == "100" {
                assert_eq!(win, t[3])
            }
            if win {
                ever[j] |= 1 << family;
                total += 1
            }
        }
        writeln!(w, "{kind} {id} {} {total}", xs.len()).unwrap()
    };
    visit(s, &mut test);
    let mut hist = BTreeMap::new();
    for ((_, t), mask) in xs.iter().zip(ever) {
        *hist.entry((t.map(usize::from), mask)).or_insert(0usize) += 1
    }
    let mut out = log(
        d,
        &format!("origin-{s}"),
        "historical a b gen100 bank earlier_families count",
    );
    for ((t, mask), n) in hist {
        writeln!(out, "{} {mask} {n}", t.map(|v| v.to_string()).join(" ")).unwrap()
    }
}
pub(super) fn inspect(d: &Dirs, archive: &Archive, threads: usize) {
    assert_eq!(archive.values().map(Vec::len).sum::<usize>(), 36);
    par::map(&ALL, threads, |_, &s| {
        audit(d, s, archive.get(&s).map_or(&[], Vec::as_slice))
    });
}

pub(super) fn visit(
    s: u64,
    test: &mut impl FnMut(usize, &str, &str, &dyn Fn(State, usize) -> Move),
) {
    let a = Agent::new(s);
    let dir = if s > 3 { "repair" } else { "capability" };
    for id in ["slow", "pre", "merge", "fast", "wake"] {
        for g in 0..=500 {
            if (g == 0 && id != "slow") || (id != "wake" && g % 25 != 0) {
                continue;
            }
            let m = crate::args::load_mind(&format!("work/{dir}/R-{s}-500/{g}-{id}.model"));
            let cp = m.policy.compile(&C4);
            test(0, id, &g.to_string(), &|x, _| (fast(&cp, x).0, NONE));
        }
    }
    for g in [100, 200, 300, 400, 500] {
        let text =
            fs::read_to_string(format!("results/specialise/players/teacher-{s}-{g}.zero")).unwrap();
        let (policies, selector) = decode(&text).unwrap();
        let dict = Dictionary::new(&C4, &policies);
        test(1, "teacher", &g.to_string(), &|x, _| {
            let j = selector.select(&dict, &C4, &x);
            (dict.choose(&C4, &x, j), j)
        })
    }
    for id in ["select", "generalise", "adversary"] {
        let paths = fs::read_dir(format!("results/{id}/rules"))
            .unwrap()
            .map(|r| r.unwrap().path())
            .collect::<BTreeSet<_>>();
        for path in paths {
            let name = path.file_stem().unwrap().to_str().unwrap();
            if !name.starts_with(&format!("{s}-"))
                || name.ends_with("-critic")
                || name.ends_with("-threshold")
                || name.ends_with("-small")
                || name.ends_with("-gate")
                || name.ends_with("-copy")
            {
                continue;
            }
            let rule = Rule::parse(&fs::read_to_string(&path).unwrap(), a.b.width()).unwrap();
            test(2, id, name, &|x, k| rule.act(&a.b, x, k))
        }
    }
    let suite = Suite::new(
        &Dirs {
            out: "results/generalise".into(),
            work: "work/generalise".into(),
        },
        s,
    );
    for arm in ["random", "middle", "reverse"] {
        for g in [250, 500, 750, 1000] {
            let policy = Learned::load(
                &format!("results/continue/rules/{arm}-{s}-{g}.txt"),
                a.b.width(),
            );
            test(3, arm, &g.to_string(), &|x, k| {
                policy.act(&suite, x, k, FULL)
            })
        }
    }
    for name in ROUTES {
        for g in CHECKPOINTS {
            let policy = a.load(&main_study(), s, g, name, true);
            test(4, name, &g.to_string(), &|x, k| a.act(&policy, x, k))
        }
    }
    // The imitation pilot has two feature vectors. It is not a standard rule.
    let base = read_rule(&previous_study(), s, 1000, "replay", &a.b);
    let copy = Rule::parse(
        &fs::read_to_string(file(&previous_study(), s, 1000, "copy")).unwrap(),
        2 * a.b.width(),
    )
    .unwrap();
    test(2, "adversary", "copy", &|x, k| {
        let options = a.b.choices(x);
        let old = a.b.old.select(&a.b.dict, &C4, &x);
        let best = base.pick(&options, old, k);
        let Some(other) = options.iter().find(|v| v.m != best.0) else {
            return best;
        };
        let main = options.iter().find(|v| v.m == best.0).unwrap();
        let value = main
            .features
            .iter()
            .copied()
            .chain(other.features.iter().map(|i| i + a.b.width()))
            .map(|i| copy.weights[i])
            .sum::<f64>();
        if value > 0. {
            base.pick(std::slice::from_ref(other), old, k)
        } else {
            best
        }
    });
    let group = Group::new(&source_run(), s);
    for j in 1..=6 {
        test(5, "sixth", &j.to_string(), &|x, k| group.act(j, x, k));
    }
    let (ex, rules) = load(&previous(), s);
    for j in [1, 2, 4] {
        test(5, "handoff", LABELS[j], &|x, k| ex.act(x, k, rules[j]));
    }
}
