use super::*;
pub(super) const SHORT: [&str; 10] = [
    "flat",
    "joint",
    "shuffle1",
    "shuffle2",
    "shuffle3",
    "shuffle4",
    "shuffle5",
    "grow",
    "growshuffle",
    "growflat",
];
pub(super) const LONG: [&str; 6] = ["flat", "joint", "shuffle1", "grow", "growshuffle", "base"];
fn groups(sets: &[Set], method: &str, seed: u64, g: u32) -> Vec<Vec<usize>> {
    let n = sets.iter().map(|s| s.states.len()).sum();
    let mut ix: Vec<_> = (0..n).collect();
    if method.contains("flat") {
        return ix.into_iter().map(|i| vec![i]).collect();
    }
    if method.contains("shuffle") {
        let variant = method.chars().last().unwrap().to_digit(10).unwrap_or(1);
        let mut r = Rng::of(seed, 1300000 + u64::from(variant), u64::from(g));
        for i in (1..n).rev() {
            ix.swap(i, r.below(i + 1))
        }
    }
    let mut it = ix.into_iter();
    sets.iter()
        .map(|s| it.by_ref().take(s.states.len()).collect())
        .collect()
}
fn lessons(sets: &[Set], p: &Player) -> Vec<Lesson> {
    sets.iter()
        .flat_map(|s| &s.states)
        .map(|&s| {
            let mv = pick(p, s);
            Lesson {
                s,
                share: C4
                    .moves(&s)
                    .as_slice()
                    .iter()
                    .map(|&m| f64::from(m == mv))
                    .collect(),
            }
        })
        .collect()
}
fn grow(m: &Mind, ls: &[Lesson], g: u32) -> Mind {
    let mut out = m.clone();
    let cfg = teach::Cfg {
        passes: 0,
        grow: 8,
        beam: 12,
        cells: 5,
        ..teach::Cfg::new(1)
    };
    teach::grow_fixed(&C4, &mut out.policy, ls, &cfg, 1000 + g, 0);
    assert_eq!(out.policy.terms[..m.policy.terms.len()], m.policy.terms);
    assert!(out.policy.terms.len() <= m.policy.terms.len() + 8);
    out
}
fn record(sets: &[Set], p: &Player, g: u32, log: &mut impl Write) {
    for (i, set) in sets.iter().enumerate() {
        for (j, s) in set.states.iter().enumerate() {
            writeln!(
                log,
                "{g} {i} {j} {} {} {} {} {} {}",
                set.root.mine,
                set.root.theirs,
                set.line,
                s.mine,
                s.theirs,
                pick(p, *s)
            )
            .unwrap();
        }
    }
}
fn membership(ids: &[Vec<usize>], name: &str, g: u32, log: &mut impl Write) {
    let map = ids
        .iter()
        .map(|a| a.iter().map(usize::to_string).collect::<Vec<_>>().join(","))
        .collect::<Vec<_>>()
        .join("/");
    writeln!(log, "{g} {name} {map}").unwrap();
}
fn report(sets: &[Set], ls: &[Lesson], m: &Mind) -> (usize, usize, usize, usize) {
    let p = direct(&m.policy);
    let mut n = 0;
    let (mut correct, mut all, mut wins, mut multi) = (0, 0, 0, 0);
    for set in sets {
        let k = set.states.len();
        let ok = ls[n..n + k]
            .iter()
            .filter(|l| pick(&p, l.s) == C4.moves(&l.s).as_slice()[teach::first(&l.share)])
            .count();
        n += k;
        correct += ok;
        all += usize::from(ok == k);
        if check(&p, set.root).0 == 'W' {
            wins += 1;
            multi += usize::from(k > 1)
        }
    }
    (correct, all, wins, multi)
}
pub(super) fn run(d: &Dirs, seed: u64) {
    let path = pairs(d, seed);
    let path_out = folder(d, seed);
    fs::create_dir(&path_out).expect("use fresh output directories");
    let bank = anchors(&source(d, seed), seed);
    let train: Vec<_> = bank
        .iter()
        .copied()
        .filter(|a| a.old && a.slot < 2)
        .collect();
    let teacher = direct(&read(&path, 0, "slow").policy);
    let base = read(&path, 100, "slow");
    let reference = initial_repair(d, seed, &bank);
    save(&path_out, 100, "reference", &reference);
    let mut data = log(
        d,
        &format!("sets-{seed}"),
        "step group member root_mine root_theirs witness mine theirs target_zero_based",
    );
    let mut maps = log(
        d,
        &format!("membership-{seed}"),
        "step method row_indices_by_group",
    );
    let mut trials=log(d,&format!("trials-{seed}"),"step method failures sets multi examples decisions_right sets_right wins multi_wins policy_terms trial");
    let mut book =
        Evaluator::create(Path::new(&format!("{path_out}/private.knotrail")), &C4).unwrap();
    book.install_mind(&base, "unrepaired step 100").unwrap();
    let (sets, failed) = locate_sets(&train, &teacher, &direct(&base.policy), true);
    record(&sets, &teacher, 100, &mut data);
    let ls = lessons(&sets, &teacher);
    let expanded = grow(&base, &ls, 100);
    let mut snapshots = vec![("sleep", base.clone()), ("reference", reference.clone())];
    for name in SHORT {
        let mut m = if name.starts_with("grow") {
            expanded.clone()
        } else {
            base.clone()
        };
        let ids = groups(&sets, name, seed, 100);
        membership(&ids, name, 100, &mut maps);
        teach::sets::fit(&C4, &mut m.policy, &ls, &ids, 16, 0.025);
        snapshots.push((name, m));
    }
    for (name, m) in snapshots {
        let pin = private(&mut book, &m);
        let (right, full, wins, multi) = report(&sets, &ls, &m);
        writeln!(
            trials,
            "100 {name} {failed} {} {} {} {right} {full} {wins} {multi} {} {pin}",
            sets.len(),
            sets.iter().filter(|s| s.states.len() > 1).count(),
            ls.len(),
            m.policy.terms.len()
        )
        .unwrap();
        save(&path_out, 100, name, &m);
    }
    println!("seed {seed} {} sets from {failed} failures", sets.len());
    drop(book);
    let p = direct(&reference.policy);
    let bank = bank_for(&path, &p);
    let train: Vec<_> = bank.iter().copied().filter(|a| a.slot < 2).collect();
    let mut minds = vec![reference.clone(); LONG.len()];
    let mut books: Vec<_> = LONG
        .iter()
        .map(|name| {
            let mut b =
                Evaluator::create(Path::new(&format!("{path_out}/{name}.knotrail")), &C4).unwrap();
            b.install_mind(&reference, "reference").unwrap();
            b
        })
        .collect();
    for g in (125..=500).step_by(25) {
        let common = read(&path, g, "slow");
        let (sets, failed) = locate_sets(&train, &p, &direct(&common.policy), false);
        assert!(!sets.is_empty());
        record(&sets, &p, g, &mut data);
        let ls = lessons(&sets, &p);
        for ((name, m), book) in LONG.iter().zip(&mut minds).zip(&mut books) {
            long::restore(&path, g, m);
            if *name != "base" {
                if g == 125 && name.starts_with("grow") {
                    *m = grow(m, &ls, g)
                }
                let ids = groups(&sets, name, seed, g);
                membership(&ids, name, g, &mut maps);
                teach::sets::fit(&C4, &mut m.policy, &ls, &ids, 8, 0.008);
            }
            assert!(m.policy.terms.len() <= reference.policy.terms.len() + 88);
            let pin = private(book, m);
            let (right, full, wins, multi) = report(&sets, &ls, m);
            writeln!(
                trials,
                "{g} {name} {failed} {} {} {} {right} {full} {wins} {multi} {} {pin}",
                sets.len(),
                sets.iter().filter(|s| s.states.len() > 1).count(),
                ls.len(),
                m.policy.terms.len()
            )
            .unwrap();
            if g % 100 == 0 {
                save(&path_out, g, name, m)
            }
        }
        trials.flush().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shuffle_changes_only_membership() {
        let set = |k| Set {
            root: C4.start(),
            line: String::new(),
            states: vec![C4.start(); k],
        };
        let s = [set(3), set(2), set(4)];
        let a = groups(&s, "joint", 101, 100);
        let b = groups(&s, "shuffle1", 101, 100);
        assert_ne!(a, b);
        assert_eq!(b.iter().map(Vec::len).collect::<Vec<_>>(), [3, 2, 4]);
        let mut flat = b.concat();
        flat.sort_unstable();
        assert_eq!(flat, a.concat());
    }
}
