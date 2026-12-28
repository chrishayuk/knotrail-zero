//! Examination only. No learner can see particular oracle outcomes.
use super::*;
use std::collections::BTreeMap;
type Counts = [usize; 10];
struct Row {
    fixed: u128,
    viable: u8,
    actions: Vec<Choice>,
    old: usize,
    calls: usize,
    wins: [bool; 10],
    first: [u8; 10],
}
pub(super) fn acceptable(b: &Bank, x: State, m: u8) -> bool {
    let t = C4.play(&x, m);
    if let Some(z) = C4.outcome(&t) {
        return z < 0.;
    }
    C4.moves(&t).as_slice().iter().all(|&r| {
        let u = C4.play(&t, r);
        C4.outcome(&u).is_none() && oracle::ceiling(&b.dict, u).1
    })
}
fn measure(a: &Suite, plain: &[Player], early: &[CompiledPolicy], x: State) -> Row {
    let b = &a.bank;
    let actions = b.choices(x);
    let (fixed, free) = oracle::ceiling(&b.dict, x);
    let mut viable = 0;
    if free {
        for c in &actions {
            if c.supporters as u128 & fixed != 0 || acceptable(b, x, c.m) {
                viable |= 1 << c.m
            }
        }
    }
    assert_eq!(free, viable != 0);
    let mut calls = 0;
    let mut first = [0; 10];
    let wins = std::array::from_fn(|i| {
        let mut budget = 5_000_000;
        first[i] = a.play(i, x, NONE).0;
        let win = prove(x, NONE, &mut budget, &|s, k| a.play(i, s, k)).expect("incomplete proof");
        if i == 0 {
            calls = 5_000_000 - budget
        }
        let check = Cross {
            b,
            rules: &a.rules[i],
            current: METHODS[i] == "now",
            plain,
        };
        let alt = backward(x, NONE, &mut HashMap::new(), &|s, k| match METHODS[i] {
            "small" => (rank(s, |m| a.small.raw(&C4, &s, m)).0, NONE),
            "skip" => {
                let j = b.old.select(&b.dict, &C4, &s);
                let (m, gap) = fast(&early[j], s);
                if gap >= a.threshold {
                    (m, j)
                } else {
                    check.decision(s, k)
                }
            }
            _ => check.decision(s, k),
        });
        assert_eq!(win, alt);
        assert!(!win || METHODS[i] == "small" || viable & (1 << first[i]) != 0);
        win
    });
    Row {
        fixed,
        viable,
        actions,
        old: b.old.select(&b.dict, &C4, &x),
        calls,
        wins,
        first,
    }
}
// An optimistic first-turn ceiling. Identical observations must pick the
// same proposal index. Subsequent decisions are free to use hindsight.
fn bounds(rows: &[Row], full: bool) -> (usize, usize, usize) {
    let mut counts = HashMap::new();
    for r in rows.iter().filter(|r| r.viable != 0 && r.actions.len() > 1) {
        let mut key = vec![r.old];
        for c in &r.actions {
            key.push(c.supporters);
            if full {
                key.extend_from_slice(&c.features[1..])
            }
        }
        let (n, w) = counts.entry(key).or_insert((0, [0; 5]));
        *n += 1;
        for (i, c) in r.actions.iter().enumerate() {
            w[i] += usize::from(r.viable & (1 << c.m) != 0)
        }
    }
    (
        counts.len(),
        counts.values().filter(|v| v.0 == 1).count(),
        counts.values().map(|v| *v.1.iter().max().unwrap()).sum(),
    )
}
fn report(out: &mut impl Write, name: &str, seed: u64, rows: &[Row]) {
    let n = |f: &dyn Fn(&Row) -> bool| rows.iter().filter(|r| f(r)).count();
    for (i, id) in METHODS.iter().enumerate() {
        let mut counts = Counts::default();
        for r in rows {
            let w = r.wins[i];
            for (j, yes) in [
                r.wins[0],
                r.fixed != 0,
                r.viable != 0,
                w,
                w && r.wins[0],
                w && r.wins[2],
                w && r.fixed == 0,
                r.first[i] == r.first[4],
                r.viable & (1 << r.first[i]) != 0,
                w && r.wins[..5].iter().all(|&z| z),
            ]
            .into_iter()
            .enumerate()
            {
                counts[j] += usize::from(yes)
            }
        }
        writeln!(
            out,
            "{name} {seed} {id} {}",
            counts.map(|x| x.to_string()).join(" ")
        )
        .unwrap()
    }
    for full in [false, true] {
        let (keys, singletons, max) = bounds(rows, full);
        writeln!(
            out,
            "{name} {seed} {} {keys} {singletons} {max}",
            if full { "features" } else { "votes" }
        )
        .unwrap()
    }
    for (class, test) in [
        ("agreement", 0),
        ("four_one", 4),
        ("three", 3),
        ("split", 2),
    ] {
        let mut counts = [0; 6];
        for r in rows.iter().filter(|r| r.viable != 0) {
            let size = r
                .actions
                .iter()
                .map(|c| c.supporters.count_ones())
                .max()
                .unwrap();
            if (match size {
                5 => 0,
                1 => 2,
                v => v,
            }) != test
            {
                continue;
            }
            for (j, z) in [
                true,
                r.wins[0],
                r.wins[2],
                r.wins[4],
                r.viable & (1 << r.first[4]) != 0,
                r.viable.count_ones() > 1,
            ]
            .into_iter()
            .enumerate()
            {
                counts[j] += usize::from(z)
            }
        }
        writeln!(
            out,
            "{name} {seed} {class} {}",
            counts.map(|x| x.to_string()).join(" ")
        )
        .unwrap()
    }
    for (lo, hi) in [(1, 16), (17, 64), (65, 512), (513, 5_000_000)] {
        let inside = |r: &Row| r.wins[0] && (lo..=hi).contains(&r.calls);
        writeln!(
            out,
            "{name} {seed} proof{lo} {} {} {}",
            n(&inside),
            n(&|r| inside(r) && r.wins[2]),
            n(&|r| inside(r) && r.wins[4])
        )
        .unwrap()
    }
}
fn add(used: &mut HashSet<State>, path: String) {
    for l in fs::read_to_string(path).unwrap().lines() {
        let (a, b) = l.split_once(' ').unwrap();
        used.insert(canonical(State {
            mine: a.parse().unwrap(),
            theirs: b.parse().unwrap(),
        }));
    }
}
fn independent(used: &mut HashSet<State>, a: &Suite, seed: u64) -> Vec<State> {
    let mut roots = vec![];
    let b = &a.bank;
    let mut rng = Rng::of(1754001, seed, 0);
    'game: for mut x in starts(&C4, Kind::Random, &[], 5000, rng.draw()) {
        let mut owners = [NONE; 2];
        for turn in 0..16 {
            if used.insert(canonical(x)) {
                let (z, n, _) = verify_with_limit(x, |_, t| a.play(0, t, NONE).0, 512);
                if n > 1
                    && (z == 'W'
                        || (0..5).any(|i| {
                            let (v, k, _) =
                                verify_with_limit(x, |_, t| b.dict.choose(&C4, &t, i), 512);
                            v == 'W' && k > 1
                        }))
                {
                    roots.push(x);
                    if roots.len() >= 300 {
                        return roots;
                    }
                    continue 'game;
                }
            }
            let last = &mut owners[turn % 2];
            let (mut m, k) = a.play(2, x, *last);
            *last = k;
            if rng.below(5) == 0 {
                let ms = C4.moves(&x);
                m = ms.m[rng.below(ms.n as usize)];
                *last = NONE
            }
            x = C4.play(&x, m);
            if C4.outcome(&x).is_some() {
                break;
            }
        }
    }
    panic!("too few independent wins")
}
pub(super) struct Archive {
    pub used: HashSet<State>,
    pub panels: Vec<(&'static str, Vec<State>)>,
    pub independent_roots: Vec<Vec<State>>,
}
pub(super) fn archive(d: &Dirs, threads: usize, key: u64) -> Archive {
    let (mut used, old) = original(threads);
    for s in ALL {
        add(&mut used, format!("work/select/boards-{s}"))
    }
    let prev = draw(
        &mut used,
        fs::read_to_string("results/select/stream.txt")
            .unwrap()
            .trim()
            .parse()
            .unwrap(),
        threads,
    );
    // These older panels are exposed comparisons. Record any accidental
    // reuse by the extension before excluding all probes from new draws.
    let mut overlap = (key == 0).then(|| log(d, "overlap", "seed source historical previous"));
    for s in ALL {
        for t in ["boards", "fit"] {
            let mut new = HashSet::new();
            add(&mut new, format!("{}/{t}-{s}", d.work));
            let count = |xs: &[State]| xs.iter().filter(|x| new.contains(&canonical(**x))).count();
            if let Some(out) = &mut overlap {
                writeln!(out, "{s} {t} {} {}", count(&old), count(&prev)).unwrap();
                out.flush().unwrap()
            }
            used.extend(new);
        }
    }
    let mut panels = vec![("historical", old), ("previous", prev)];
    for (i, id) in ["repeat1", "repeat2", "repeat3"].into_iter().enumerate() {
        panels.push((id, draw(&mut used, 1755001 + i as u64, threads)))
    }
    let mut independent_roots = vec![];
    for s in ALL {
        independent_roots.push(independent(&mut used, &Suite::new(d, s), s))
    }
    Archive {
        used,
        panels,
        independent_roots,
    }
}
pub(super) fn run(d: &Dirs, threads: usize, key: u64) {
    let Archive {
        mut used,
        mut panels,
        independent_roots,
    } = archive(d, threads, key);
    let mut out = if key == 0 {
        fs::File::create(format!("{}/panels.txt", d.out)).unwrap()
    } else {
        assert!(key > 10_000_000);
        panels = vec![("sealed", draw(&mut used, key, threads))];
        fs::File::create_new(format!("{}/sealed.txt", d.out)).unwrap()
    };
    for (name, roots) in panels {
        let mut clusters = vec![[0; 5]; roots.len()];
        for (j, s) in ALL.into_iter().enumerate() {
            let a = Suite::new(d, s);
            let plain: Vec<_> = a.bank.ps.iter().map(direct).collect();
            let early: Vec<_> = a.bank.ps[..2].iter().map(|p| p.compile(&C4)).collect();
            let batch =
                |xs: &[State]| par::map(xs, threads, |_, &x| measure(&a, &plain, &early, x));
            if name == "historical" {
                report(&mut out, "self", s, &batch(&independent_roots[j]))
            }
            let rows = batch(&roots);
            report(&mut out, name, s, &rows);
            for (r, counts) in rows.iter().zip(&mut clusters) {
                for (z, k) in [
                    r.wins[0],
                    r.wins[2],
                    r.wins[4],
                    r.viable != 0,
                    r.wins[4] && r.wins[0],
                ]
                .into_iter()
                .zip(counts)
                {
                    *k += usize::from(z)
                }
            }
        }
        let mut freq = BTreeMap::new();
        for x in clusters {
            *freq.entry(x).or_insert(0) += 1
        }
        for (k, n) in freq {
            writeln!(
                out,
                "{name} all cluster {} {n}",
                k.map(|j| j.to_string()).join(" ")
            )
            .unwrap()
        }
        println!("verified {name}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn conflicting_observations_bound_only_identical_inputs() {
        let example = |viable, feature| Row {
            fixed: 0,
            viable,
            old: 1,
            calls: 2,
            wins: [false; 10],
            first: [0; 10],
            actions: vec![
                Choice {
                    m: 0,
                    supporters: 15,
                    features: vec![15, feature],
                },
                Choice {
                    m: 1,
                    supporters: 16,
                    features: vec![16],
                },
            ],
        };
        let rows = [example(1, 32), example(2, 33), example(3, 32)];
        assert_eq!(bounds(&rows, false), (1, 0, 2));
        assert_eq!(bounds(&rows, true), (2, 1, 3));
    }
}
