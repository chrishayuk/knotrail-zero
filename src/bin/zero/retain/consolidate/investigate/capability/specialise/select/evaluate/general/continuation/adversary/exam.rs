//! External evaluation. No solver data is passed to training.
use super::*;
use std::collections::BTreeMap;
const NAMES: [&str; 12] = [
    "original",
    "start",
    "uniform",
    "cover",
    "history",
    "challenger",
    "worst",
    "value",
    "250",
    "500",
    "750",
    "replay",
];
fn group(d: &Dirs, xs: &[State], id: &str, out: &mut impl Write, threads: usize) {
    let mut clusters = vec![[0usize; 15]; xs.len()];
    for seed in ALL {
        let a = Suite::new(&previous(), seed);
        let b = &a.bank;
        let plain: Vec<_> = b.ps.iter().map(direct).collect();
        let rules = NAMES.map(|name| match name {
            "original" => Rule::base(),
            "start" => a.rules[4].clone(),
            _ => {
                let date = name.parse().ok();
                read_rule(
                    d,
                    seed,
                    date.unwrap_or(1000),
                    if date.is_some() { "replay" } else { name },
                    b,
                )
            }
        });
        let values = par::map(xs, threads, |_, &x| {
            let (fixed, free) = oracle::ceiling(&b.dict, x);
            let mut opened = [false; 12];
            let mut won = [false; 12];
            let mut available = [None; 7];
            for (i, r) in rules.iter().enumerate() {
                let cross = Cross {
                    b,
                    rules: r,
                    current: false,
                    plain: &plain,
                };
                let ok = prove(x, NONE, &mut 5_000_000, &|s, k| r.act(b, s, k))
                    .expect("incomplete proof");
                assert_eq!(ok, cross.test(x, NONE, &mut HashMap::new()));
                let m = r.act(b, x, NONE).0;
                opened[i] = free
                    && *available[m as usize].get_or_insert_with(|| panels::acceptable(b, x, m));
                assert!(!ok || opened[i]);
                won[i] = ok
            }
            (free, fixed != 0, won, opened)
        });
        for (i, name) in NAMES.iter().enumerate() {
            let mut counts = [0usize; 9];
            for (r, &(free, fixed, w, o)) in values.iter().enumerate() {
                for (j, flag) in [
                    free,
                    fixed,
                    w[i],
                    w[i] && w[0],
                    w[i] && w[1],
                    w[i] && !fixed,
                    o[i],
                    w[i] && w[2],
                    w[i] && w[1] && w[8..].iter().all(|&v| v),
                ]
                .into_iter()
                .enumerate()
                {
                    counts[j] += usize::from(flag)
                }
                clusters[r][i] += usize::from(w[i]);
                if i == 11 {
                    clusters[r][12] += usize::from(free);
                    clusters[r][13] += usize::from(w[0] && w[i]);
                    clusters[r][14] += usize::from(w[1] && w[i]);
                }
            }
            writeln!(
                out,
                "{id} {seed} {name} {}",
                counts.map(|v| v.to_string()).join(" ")
            )
            .unwrap();
        }
        out.flush().unwrap()
    }
    let mut freq = BTreeMap::new();
    for x in clusters {
        *freq.entry(x).or_insert(0) += 1
    }
    for (v, n) in freq {
        writeln!(
            out,
            "{id} all cluster {} {n}",
            v.map(|x| x.to_string()).join(" ")
        )
        .unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let mut seen = exclusion();
    for i in 0..2 {
        let old = old_boards(&format!("{}/prior-{i}", d.work));
        let count = seen.len();
        seen.extend(old);
        assert_eq!(seen.len(), count + 600);
    }
    for seed in ALL {
        for arm in METHODS {
            seen.extend(old_boards(&format!("{}/{arm}-{seed}", d.work)))
        }
    }
    let keys: Vec<u64> = fs::read_to_string(format!("{}/streams.txt", d.out))
        .unwrap()
        .split_whitespace()
        .map(|v| v.parse().unwrap())
        .collect();
    assert!(keys.len() == 2 && keys[0] != keys[1]);
    for s in ALL {
        seen.extend(old_boards(&format!("{}/pilot-{s}", d.work)));
    }
    let mut out = BufWriter::new(fs::File::create_new(format!("{}/sealed.txt", d.out)).unwrap());
    for (id, key) in ["A", "B"].into_iter().zip(keys) {
        let xs = draw(&mut seen, key, threads);
        group(d, &xs, id, &mut out, threads);
        out.flush().unwrap();
        println!("verified {id}")
    }
}
