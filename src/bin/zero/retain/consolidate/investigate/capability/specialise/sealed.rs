//! Single use after freezing every trained player. No per-root output.
//! Only the exclusion filter sees old populations.
use super::*;
use knotrail_zero::tactics::{tasks, tasks_from, Level, Set as Population};
pub(super) fn exclusions(d: &Dirs, threads: usize) -> HashSet<State> {
    let mut seen = measure::exclude(&Dirs {
        out: "results/repair".into(),
        work: "work/repair".into(),
    });
    let mut add = |path: String, i: usize, header: bool| {
        for line in fs::read_to_string(path)
            .unwrap()
            .lines()
            .skip(usize::from(header))
        {
            let f: Vec<_> = line.split_whitespace().collect();
            seen.insert(canonical(State {
                mine: f[i].parse().unwrap(),
                theirs: f[i + 1].parse().unwrap(),
            }));
        }
    };
    for name in ["roots", "more-roots"] {
        add(format!("results/capability/{name}.txt"), 2, true);
    }
    add("results/route/disagreements.txt".into(), 1, true);
    add(format!("{}/questions.txt", d.out), 0, true);
    for s in ALL {
        add(format!("{}/boards", pairs(&archive(), s)), 0, false);
        for arm in ["teacher", "phase"] {
            add(format!("{}/{arm}-{s}-500/boards", d.work), 0, false)
        }
        for j in [3, 6] {
            add(format!("results/capability/sets-{s}.txt"), j, true)
        }
        add(format!("results/capability/edges-{s}.txt"), 1, true);
    }
    // Regenerate the earlier candidate population for exclusion only.
    // No policy runs on those roots.
    for t in tasks(&C4, Population::Sealed, 800, crate::direct::LIMIT, threads) {
        seen.insert(canonical(t.s));
    }
    seen
}
// Cross-check using reverse order, independent landing and win detection,
// and ordinary individually compiled policies for the specialist decisions.
fn alternate(p: &Player, plain: &[Player], s: State, cache: &mut HashMap<State, bool>) -> bool {
    if let Some(&ok) = cache.get(&s) {
        return ok;
    }
    let m = match p {
        Player::Specialists(dict, rule) => pick(&plain[rule.select(dict, &C4, &s)], s),
        _ => pick(p, s),
    };
    let four = |x: u64| {
        [1, 7, 8, 9]
            .into_iter()
            .any(|i| x & (x >> i) & (x >> (2 * i)) & (x >> (3 * i)) != 0)
    };
    let land = |b: u64, c: u8| (0..6).map(|y| 1u64 << (8 * y + c)).find(|&v| v & b == 0);
    let mine = s.mine | land(s.mine | s.theirs, m).unwrap();
    let mut ok = four(mine);
    if !ok && (mine | s.theirs).count_ones() < 42 {
        ok = (0..7).rev().all(|c| {
            let Some(bit) = land(mine | s.theirs, c) else {
                return true;
            };
            let theirs = s.theirs | bit;
            !four(theirs)
                && (mine | theirs).count_ones() < 42
                && alternate(p, plain, State { mine, theirs }, cache)
        })
    }
    cache.insert(s, ok);
    ok
}
pub(super) fn run(d: &Dirs, threads: usize, key: u64) {
    assert!(key > 10_000_000);
    let mut out = BufWriter::new(
        fs::File::create_new(format!("{}/sealed.txt", d.out))
            .expect("reserved evaluation already recorded"),
    );
    writeln!(out,"seed step method roots baseline kept lost acquired total continuous against_sleep100 new_outside_bank").unwrap();
    out.flush().unwrap();
    let mut seen = exclusions(d, threads);
    let roots: Vec<_> = tasks_from(&C4, key, 1100, crate::direct::LIMIT, threads)
        .into_iter()
        .filter(|t| t.level == Level::Force && seen.insert(canonical(t.s)))
        .map(|t| t.s)
        .take(600)
        .collect();
    assert_eq!(roots.len(), 600);
    for s in ALL {
        let mut base = HashMap::new();
        let mut continuous = HashMap::new();
        for g in (100..=500).step_by(100) {
            let (ps, _) = load(d, s, g, "teacher");
            let dict = Dictionary::new(&C4, &ps);
            let ordinary: Vec<_> = ps.iter().map(direct).collect();
            let phases: Vec<_> = load(d, s, g, "phase").0.iter().map(direct).collect();
            let mut all = HashMap::new();
            for (name, p) in evaluate::methods(d, s, g) {
                let plain = if name == "phase" { &phases } else { &ordinary };
                let values = par::map(&roots, threads, |_, &r| {
                    let win = check(&p, r).0 == 'W';
                    assert_eq!(win, alternate(&p, plain, r, &mut HashMap::new()));
                    win
                });
                all.insert(name, values);
            }
            let ceiling = par::map(&roots, threads, |_, &r| oracle::ceiling(&dict, r));
            all.insert("whole", ceiling.iter().map(|x| x.0 != 0).collect());
            all.insert("flexible", ceiling.iter().map(|x| x.1).collect());
            if g == 100 {
                base = all.clone();
                continuous = base.clone()
            }
            for name in [
                "teacher", "phase", "first", "latest", "equal", "mid", "random", "sleep", "whole",
                "flexible",
            ] {
                let early = &base[name];
                let now = &all[name];
                let mut counts = [0usize; 8];
                for i in 0..600 {
                    if !matches!(name, "sleep" | "phase") {
                        assert!(!now[i] || all["flexible"][i])
                    }
                    let remains = continuous.get_mut(name).unwrap();
                    remains[i] &= now[i];
                    for (j, v) in [
                        early[i],
                        early[i] && now[i],
                        early[i] && !now[i],
                        !early[i] && now[i],
                        now[i],
                        remains[i],
                        base["sleep"][i] && now[i],
                        now[i] && !all["whole"][i],
                    ]
                    .into_iter()
                    .enumerate()
                    {
                        counts[j] += usize::from(v)
                    }
                }
                writeln!(
                    out,
                    "{s} {g} {name} 600 {}",
                    counts.map(|v| v.to_string()).join(" ")
                )
                .unwrap();
            }
        }
        out.flush().unwrap();
    }
}
