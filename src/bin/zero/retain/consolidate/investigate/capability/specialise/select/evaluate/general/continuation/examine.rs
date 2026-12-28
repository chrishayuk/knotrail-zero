//! Diagnostic only. All decisions on the shortest refuting prefix must
//! preserve a switching win up to (but excluding) the final own decision.
use super::*;
use std::collections::BTreeMap;
fn roots(path: String) -> Vec<State> {
    fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(|l| {
            let (x, y) = l.split_once(' ').unwrap();
            State {
                mine: x.parse().unwrap(),
                theirs: y.parse().unwrap(),
            }
        })
        .collect()
}
fn first_loss(a: &Suite, root: State) -> Option<(usize, bool, bool)> {
    if !oracle::ceiling(&a.bank.dict, root).1
        || prove(root, NONE, &mut 5_000_000, &|x, k| a.play(4, x, k)).unwrap()
    {
        return None;
    }
    let mut todo = VecDeque::from([(root, NONE, 1)]);
    let mut seen = HashSet::new();
    while let Some((x, k, depth)) = todo.pop_front() {
        if !seen.insert((x, k)) {
            continue;
        }
        let (m, next) = a.play(4, x, k);
        if !panels::acceptable(&a.bank, x, m) {
            assert!(a
                .bank
                .choices(x)
                .iter()
                .any(|c| c.m != m && panels::acceptable(&a.bank, x, c.m)));
            return Some((
                depth,
                k != NONE && k != next,
                a.bank.choices(root).len() == 1,
            ));
        }
        let t = C4.play(&x, m);
        if C4.outcome(&t).is_none() {
            for &reply in C4.moves(&t).as_slice() {
                let u = C4.play(&t, reply);
                assert!(C4.outcome(&u).is_none());
                todo.push_back((u, next, depth + 1))
            }
        }
    }
    unreachable!("a verified failure must have a first losing decision")
}
pub(super) fn locate(d: &Dirs, threads: usize) {
    let mut out = log(
        d,
        "failures",
        "population seed decision losses changed_owner unanimous_opening",
    );
    let mut total = 0;
    let mut opening = 0;
    for id in ["repeat1", "repeat2", "repeat3", "sealed"] {
        let xs = roots(format!("{}/{id}", d.work));
        assert_eq!(xs.len(), 600);
        for seed in ALL {
            let a = Suite::new(&previous(), seed);
            let mut counts = BTreeMap::new();
            for (depth, change, agreed) in par::map(&xs, threads, |_, &r| first_loss(&a, r))
                .into_iter()
                .flatten()
            {
                let row = counts.entry(depth).or_insert([0usize; 3]);
                row[0] += 1;
                row[1] += usize::from(change);
                row[2] += usize::from(agreed);
                total += 1;
                opening += usize::from(depth == 1)
            }
            for (k, [n, m, u]) in counts {
                writeln!(out, "{id} {seed} {k} {n} {m} {u}").unwrap()
            }
            out.flush().unwrap()
        }
    }
    assert_eq!((total, opening), (827, 205))
}

const IDS: [&str; 11] = [
    "original", "start", "250", "500", "750", "middle", "random", "reverse", "flat", "clear",
    "value",
];
fn alternate(
    a: &Suite,
    plain: &[Player],
    l: &Learned,
    x: State,
    k: usize,
    mode: usize,
) -> (u8, usize) {
    let b = &a.bank;
    let mut groups = [0usize; 7];
    for (j, p) in plain.iter().enumerate() {
        groups[pick(p, x) as usize] |= 1 << j
    }
    let mut choices = vec![];
    for (i, &mask) in groups.iter().enumerate().filter(|(_, v)| **v > 0) {
        let mut features = vec![mask];
        for (side, state) in [x, x.turned()].into_iter().enumerate() {
            if mask != 31 {
                b.dict
                    .active_at(&C4, &state, i as u8, |t| features.push(32 + t * 2 + side))
            }
        }
        choices.push(Choice {
            m: i as u8,
            supporters: mask,
            features,
        })
    }
    l.pick(
        &a.rules[4],
        &choices,
        b.old.select(&b.dict, &C4, &x),
        k,
        mode,
    )
}
fn panel(d: &Dirs, xs: &[State], name: &str, out: &mut impl Write, threads: usize) {
    let mut clusters = vec![[0usize; IDS.len() + 3]; 600];
    for seed in ALL {
        let a = Suite::new(&previous(), seed);
        let plain: Vec<_> = a.bank.ps.iter().map(direct).collect();
        let options: Vec<_> = IDS
            .iter()
            .map(|&id| {
                let arm = if matches!(id, "reverse" | "random") {
                    id
                } else {
                    "middle"
                };
                let mode = match id {
                    "flat" => FLAT,
                    "clear" => CLEAR,
                    "value" => VALUE,
                    _ => FULL,
                };
                let g = id.parse().unwrap_or(1000);
                (Learned::load(&path(d, arm, seed, g), a.bank.width()), mode)
            })
            .collect();
        let results = par::map(xs, threads, |_, &x| {
            let (mask, free) = oracle::ceiling(&a.bank.dict, x);
            let mut viable = [None; 7];
            let mut wins = [false; IDS.len()];
            let mut opening = [false; IDS.len()];
            for (i, (l, mode)) in options.iter().enumerate() {
                let act = |r, j| match i {
                    0 => a.play(0, r, j),
                    1 => a.play(4, r, j),
                    _ => l.act(&a, r, j, *mode),
                };
                let ok = prove(x, NONE, &mut 5_000_000, &act).expect("incomplete player proof");
                let rev = backward(x, NONE, &mut HashMap::new(), &|r, j| {
                    if i < 2 {
                        Cross {
                            b: &a.bank,
                            rules: &a.rules[4 * i],
                            current: false,
                            plain: &plain,
                        }
                        .decision(r, j)
                    } else {
                        alternate(&a, &plain, l, r, j, *mode)
                    }
                });
                assert_eq!(ok, rev);
                let m = act(x, NONE).0;
                wins[i] = ok;
                opening[i] = free
                    && *viable[m as usize].get_or_insert_with(|| panels::acceptable(&a.bank, x, m));
                assert!(!ok || opening[i])
            }
            (free, mask != 0, wins, opening)
        });
        for (i, id) in IDS.iter().enumerate() {
            let mut v = [0; 9];
            for (r, (free, fixed, w, open)) in results.iter().enumerate() {
                let ok = w[i];
                for (j, z) in [
                    *free,
                    *fixed,
                    ok,
                    w[0] && ok,
                    w[1] && ok,
                    !fixed && ok,
                    open[i],
                    ok && w[5],
                    ok && w[1..=5].iter().all(|&x| x),
                ]
                .into_iter()
                .enumerate()
                {
                    v[j] += usize::from(z)
                }
                clusters[r][i] += usize::from(ok);
                if i == 5 {
                    clusters[r][IDS.len()] += usize::from(*free);
                    clusters[r][IDS.len() + 1] += usize::from(w[0] && ok);
                    clusters[r][IDS.len() + 2] += usize::from(w[1] && ok);
                }
            }
            writeln!(
                out,
                "{name} {seed} {id} {}",
                v.map(|x| x.to_string()).join(" ")
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
    let mut hist = BTreeMap::new();
    for x in clusters {
        *hist.entry(x).or_insert(0) += 1
    }
    for (k, n) in hist {
        writeln!(
            out,
            "{name} all cluster {} {n}",
            k.map(|z| z.to_string()).join(" ")
        )
        .unwrap()
    }
}
pub(super) fn sealed(d: &Dirs, threads: usize) {
    let data = fs::read(format!("{}/exclude", d.work)).unwrap();
    assert!(data.len().is_multiple_of(16) && !data.is_empty());
    let mut seen: HashSet<_> = data
        .as_chunks::<16>()
        .0
        .iter()
        .map(|b| State {
            mine: u64::from_le_bytes(b[..8].try_into().unwrap()),
            theirs: u64::from_le_bytes(b[8..].try_into().unwrap()),
        })
        .collect();
    for s in ALL {
        for id in ARMS {
            seen.extend(
                roots(format!("{}/{id}-{s}", d.work))
                    .into_iter()
                    .map(canonical),
            )
        }
    }
    let keys: Vec<u64> = fs::read_to_string(format!("{}/streams.txt", d.out))
        .unwrap()
        .split_whitespace()
        .map(|v| v.parse().unwrap())
        .collect();
    assert_eq!(keys.len(), 2);
    assert_ne!(keys[0], keys[1]);
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/sealed.txt", d.out)).unwrap());
    for (id, key) in ["A", "B"].into_iter().zip(keys) {
        let xs = draw(&mut seen, key, threads);
        panel(d, &xs, id, &mut f, threads);
        f.flush().unwrap();
        println!("verified {id}")
    }
}
