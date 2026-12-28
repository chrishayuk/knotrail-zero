use super::*;
fn cases(d: &Dirs, seed: u64, g: u32) -> Vec<(String, Player)> {
    let mut rows = vec![];
    for name in ["full", "early", "sleep", "sparse", "tree", "rand"] {
        rows.push((name.to_owned(), player(&plan(d, seed, g, name))))
    }
    if g != 500 {
        return rows;
    }
    let mut add = |label: &str| rows.push((label.to_owned(), player(&plan(d, seed, 100, label))));
    add("reference");
    if seed == 101 {
        for name in ["joint", "off", "term"] {
            add(name)
        }
    }
    let mut full = plan(d, seed, g, "full");
    let mut control = |label: String, rule: Rule| {
        full.rule = rule;
        rows.push((label, player(&full)));
    };
    control("fixed".into(), Rule::phase(21, Rule::Leaf(1)));
    control("legal".into(), Rule::AllLegal);
    for i in 0..8 {
        control(format!("hash{i}"), Rule::Partition(1400100 + i));
    }
    for k in (4..=40).step_by(4) {
        control(format!("cut{k}"), Rule::phase(k, Rule::Leaf(1)));
    }
    rows
}
pub(super) fn matches(d: &Dirs, threads: usize) {
    let mut out = log(d, "matches", "seed method stream wins draws losses cpu_us");
    for s in ALL {
        let mut list = cases(d, s, 500);
        list.push(("original".into(), gate::load(&archive(), s, 500, "route")));
        for (name, p) in list {
            for stream in [1200013, 1200014] {
                let a = play_match(&C4, &p, &Player::rollout(100), 2401, 4, stream, threads);
                writeln!(
                    out,
                    "{s} {name} {stream} {} {} {} {:.4}",
                    a.wins,
                    a.draws,
                    a.losses,
                    1e6 * a.cpu[0] / a.moves[0] as f64
                )
                .unwrap();
            }
            out.flush().unwrap()
        }
    }
}
fn open_roots() -> Vec<(String, State)> {
    let mut roots = vec![];
    for file in ["roots", "more-roots"] {
        for line in fs::read_to_string(format!("results/capability/{file}.txt"))
            .unwrap()
            .lines()
            .skip(1)
        {
            let f: Vec<_> = line.split_whitespace().collect();
            roots.push((
                format!("{}{}", f[0], f[1]),
                State {
                    mine: f[2].parse().unwrap(),
                    theirs: f[3].parse().unwrap(),
                },
            ))
        }
    }
    assert_eq!(roots.len(), 1800);
    roots
}
pub(super) fn open(d: &Dirs, threads: usize) {
    let roots = open_roots();
    let mut out = log(d, "proof", "seed step method wins_by_root");
    for s in ALL {
        for g in [200, 300, 400, 500] {
            let old = gate::load(&archive(), s, g, "route");
            for (name, p) in cases(d, s, g) {
                let status: String = par::map(&roots, threads, |_, (_, r)| {
                    let result = check(&p, *r);
                    if name == "full" {
                        assert_eq!(result, check(&old, *r));
                    }
                    result.0
                })
                .into_iter()
                .collect();
                writeln!(out, "{s} {g} {name} {status}").unwrap();
            }
            out.flush().unwrap()
        }
    }
}
// A second outcome implementation. Iterate columns in reverse, determine
// terminal outcomes directly on the two bitboards and memoise transpositions.
// Share only the frozen decision function with the standard verifier.
fn independent(p: &Player, s: State, cache: &mut HashMap<State, bool>) -> bool {
    if let Some(&won) = cache.get(&s) {
        return won;
    }
    let line = |b: u64| {
        [1, 7, 8, 9].into_iter().any(|i| {
            let pair = b & (b >> i);
            pair & (pair >> (2 * i)) != 0
        })
    };
    let drop = |bits: u64, c: u8| (0..6).map(|r| 1u64 << (8 * r + c)).find(|b| b & bits == 0);
    let col = pick(p, s);
    assert!(col < 7);
    let a = s.mine | drop(s.mine | s.theirs, col).unwrap();
    let mut won = line(a);
    if !won {
        let mut replies = 0;
        for c in (0..7).rev() {
            if let Some(b) = drop(a | s.theirs, c) {
                replies += 1;
                let theirs = s.theirs | b;
                if line(theirs)
                    || (a | theirs).count_ones() == 42
                    || !independent(p, State { mine: a, theirs }, cache)
                {
                    cache.insert(s, false);
                    return false;
                }
            }
        }
        won = replies > 0;
    }
    cache.insert(s, won);
    won
}
fn exclude(d: &Dirs) -> HashSet<State> {
    let old = Dirs {
        out: "results/repair".into(),
        work: "work/repair".into(),
    };
    let mut seen = measure::exclude(&old);
    let mut remove = |s| {
        seen.insert(canonical(s));
    };
    for (_, s) in open_roots() {
        remove(s)
    }
    for s in ALL {
        for root in boards(s) {
            remove(root)
        }
        for (file, columns) in [
            (format!("results/capability/sets-{s}.txt"), vec![3, 6]),
            (format!("results/capability/edges-{s}.txt"), vec![1]),
            (format!("{}/disagreements.txt", d.out), vec![1]),
        ] {
            for row in fs::read_to_string(file).unwrap().lines().skip(1) {
                let f: Vec<_> = row.split_whitespace().collect();
                for &i in &columns {
                    remove(State {
                        mine: f[i].parse().unwrap(),
                        theirs: f[i + 1].parse().unwrap(),
                    })
                }
            }
        }
        let cap = archive();
        let path = pairs(&cap, s);
        let prior = direct(&read(&path, 0, "slow").policy);
        let current = direct(&read(&path, 100, "slow").policy);
        for a in anchors(&source(&cap, s), s)
            .iter()
            .filter(|a| a.slot < 2 && a.old)
        {
            if let Some(f) = locate::failure(a, &prior, &current) {
                remove(f.own[f.first]);
            }
        }
    }
    seen
}
// Deliberately separate from the open runner. Keep only aggregates.
pub(super) fn sealed(d: &Dirs, threads: usize) {
    use knotrail_zero::tactics::{tasks, Level, Set};
    let mut seen = exclude(d);
    let candidates: Vec<_> = ALL.map(|s| (s, cases(d, s, 500))).into_iter().collect();
    let mut out = BufWriter::new(
        fs::File::create_new(format!("{}/sealed.txt", d.out))
            .expect("refusing to overwrite qualification"),
    );
    writeln!(
        out,
        "seed method roots baseline kept lost gained total neither"
    )
    .unwrap();
    out.flush().unwrap();
    let roots: Vec<_> = tasks(&C4, Set::Sealed, 800, crate::direct::LIMIT, threads)
        .into_iter()
        .filter(|t| t.level == Level::Force && seen.insert(canonical(t.s)))
        .map(|t| t.s)
        .take(600)
        .collect();
    assert!(!roots.is_empty());
    for (s, models) in candidates {
        let mut verified = BTreeMap::new();
        for (name, p) in models {
            let wins = par::map(&roots, threads, |_, &r| {
                let win = check(&p, r).0 == 'W';
                assert_eq!(win, independent(&p, r, &mut HashMap::new()));
                win
            });
            verified.insert(name, wins);
        }
        let total = |v: &[bool]| v.iter().filter(|&&x| x).count();
        for (name, v) in &verified {
            let (a, b) = if matches!(name.as_str(), "off" | "term" | "joint") {
                (&verified["joint"], &verified["off"])
            } else {
                (&verified["reference"], &verified["early"])
            };
            let kept = (0..roots.len()).filter(|&i| a[i] && v[i]).count();
            let novel = (0..roots.len()).filter(|&i| !a[i] && !b[i] && v[i]).count();
            writeln!(
                out,
                "{s} {name} {} {} {kept} {} {} {} {novel}",
                roots.len(),
                total(a),
                total(a) - kept,
                total(v) - kept,
                total(v)
            )
            .unwrap()
        }
        out.flush().unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn independent_verdict_agrees_on_legal_positions() {
        let p = player(&plain(Policy::default()));
        let mut rng = Rng::new(11);
        let mut count = 0;
        for _ in 0..400 {
            let mut r = C4.start();
            while C4.ply(&r) < 23 && C4.outcome(&r).is_none() {
                let moves = C4.moves(&r);
                r = C4.play(&r, moves.as_slice()[rng.below(moves.n as usize)]);
            }
            if C4.outcome(&r).is_none() {
                assert_eq!(
                    check(&p, r).0 == 'W',
                    independent(&p, r, &mut HashMap::new())
                );
                count += 1;
            }
        }
        assert!(count > 50)
    }
}
