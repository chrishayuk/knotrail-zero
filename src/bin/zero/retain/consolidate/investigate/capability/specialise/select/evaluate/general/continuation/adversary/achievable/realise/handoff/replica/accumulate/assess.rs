use super::*;
use std::collections::BTreeMap;
const NAMES: [&str; 12] = [
    "entry",
    "historical",
    "a",
    "b",
    "ab",
    "hab",
    "strict-10",
    "strict-100",
    "strict-500",
    "free-10",
    "free-100",
    "free-500",
];
fn plans(d: &Dirs, s: u64) -> Vec<Plan> {
    let mut out = vec![
        Plan::fixed(&[]),
        Plan::fixed(&[1]),
        Plan::fixed(&[2]),
        Plan::fixed(&[3]),
        Plan::fixed(&[2, 3]),
        Plan::fixed(&[1, 2, 3]),
    ];
    for name in &NAMES[6..] {
        out.push(Plan::read(d, s, name))
    }
    out
}
struct Row {
    old: bool,
    bank: bool,
    results: Vec<bool>,
}
fn row(x: State, p: &Shared, reference: &PlayerSet, plans: &[Plan]) -> Row {
    let old = stamp(x, |y, j| Rule::base().act(&p.a.b, y, j));
    let bank = oracle::ceiling(&p.a.b.dict, x).1;
    let memo = RefCell::new(HashMap::new());
    let results = plans
        .iter()
        .map(|plan| {
            stamp(x, |y, k| {
                let mut map = memo.borrow_mut();
                let options = map.entry((y, k)).or_insert_with(|| {
                    let opt = p.options(y, k);
                    for i in 0..4 {
                        assert_eq!(opt.actions[i], reference.act(i, y, k))
                    }
                    assert_eq!(opt.actions[4], Rule::base().act(&p.a.b, y, k));
                    opt
                });
                plan.act(options)
            })
        })
        .collect::<Vec<_>>();
    assert!(bank || (!results[0] && !old));
    Row { old, bank, results }
}
fn check(joint: &BTreeMap<[usize; 6], usize>, s: u64, i: usize) {
    let text = fs::read_to_string(format!("{}/joint-{i}.txt", parent().out)).unwrap();
    let old = text
        .lines()
        .skip(1)
        .filter_map(|line| {
            let v = line
                .split_whitespace()
                .map(|x| x.parse::<usize>().unwrap())
                .collect::<Vec<_>>();
            (v[0] == s as usize).then(|| (v[1..7].try_into().unwrap(), v[7]))
        })
        .collect::<BTreeMap<_, _>>();
    assert_eq!(&old, joint)
}
fn panel(
    d: &Dirs,
    xs: &[State],
    threads: usize,
    which: &str,
    i: usize,
    archive: &mut inventory::Archive,
) {
    let mut out=log(d,&format!("{which}-{i}"),"history method old bank entry target won kept_entry kept_old gains loss overlap_new outside_target beyond_five restored_old");
    let mut change = log(
        d,
        &format!("{which}-path-{i}"),
        "history arm published trial total gained lost kept_entry never_lost_entry returned_entry",
    );
    let mut joint_out = log(
        d,
        &format!("{which}-joint-{i}"),
        "history old bank entry historical a b ab hab strict free count",
    );
    let mut clusters = vec![[0usize; NAMES.len()]; xs.len()];
    for s in ALL {
        let p = Shared::new(s);
        let reference = PlayerSet::new(&parent(), s);
        let mut variants = plans(d, s);
        let mut sequence = vec![];
        for arm in ["strict", "free"] {
            let log = fs::read_to_string(format!("{}/train-{s}.txt", d.out)).unwrap();
            let mut prev = 0;
            for l in log.lines().skip(1) {
                let t = l.split_whitespace().collect::<Vec<_>>();
                if t[0] != arm || t[7] != "1" {
                    continue;
                }
                let k = t[8];
                let step = t[1];
                sequence.push((arm, k.to_owned(), step.to_owned(), prev));
                prev = variants.len();
                variants.push(Plan::read(d, s, &format!("{arm}-accepted-{k}")))
            }
            let final_id = if arm == "strict" { 8 } else { 11 };
            assert_eq!(variants[prev].0, variants[final_id].0)
        }
        let rows = par::map(xs, threads, |_, &x| row(x, &p, &reference, &variants));
        let mut joint = BTreeMap::new();
        let mut details = BTreeMap::new();
        for (r, c) in rows.iter().zip(&mut clusters) {
            let v = &r.results;
            *joint
                .entry([r.bank, r.old, v[0], v[1], v[2], v[3]].map(usize::from))
                .or_insert(0usize) += 1;
            *details
                .entry(
                    [
                        r.old, r.bank, v[0], v[1], v[2], v[3], v[4], v[5], v[8], v[11],
                    ]
                    .map(usize::from),
                )
                .or_insert(0usize) += 1;
            for (n, &w) in c.iter_mut().zip(v) {
                *n += usize::from(w)
            }
        }
        if which == "replay" {
            check(&joint, s, i);
            for (&x, row) in xs.iter().zip(&rows) {
                let v = &row.results;
                if !v[0] && v[1..4].contains(&true) {
                    archive
                        .entry(s)
                        .or_default()
                        .push((x, [v[1], v[2], v[3], row.old, row.bank]))
                }
            }
        }
        for (flags, n) in details {
            writeln!(
                joint_out,
                "{s} {} {n}",
                flags.map(|x| x.to_string()).join(" ")
            )
            .unwrap()
        }
        for (j, name) in NAMES.iter().enumerate() {
            let mut sums = [0usize; 13];
            for r in &rows {
                let v = &r.results;
                let e = v[0];
                let u = v[..4].contains(&true);
                let w = v[j];
                let fields = [
                    r.old,
                    r.bank,
                    e,
                    u,
                    w,
                    w && e,
                    w && r.old,
                    w && !e,
                    e && !w,
                    w && !e && u,
                    w && !u,
                    w && !r.bank,
                    w && !e && r.old,
                ];
                for (n, b) in sums.iter_mut().zip(fields) {
                    *n += usize::from(b)
                }
            }
            writeln!(out, "{s} {name} {}", sums.map(|x| x.to_string()).join(" ")).unwrap()
        }
        for (j, (arm, k, step, prev)) in sequence.iter().enumerate() {
            let mut n = [0usize; 6];
            for r in &rows {
                let a = r.results[*prev];
                let b = r.results[NAMES.len() + j];
                let held = b && r.results[0];
                let intact = held
                    && sequence[..j]
                        .iter()
                        .enumerate()
                        .all(|(l, v)| v.0 != *arm || r.results[NAMES.len() + l]);
                for (t, v) in n
                    .iter_mut()
                    .zip([b, b && !a, a && !b, held, intact, held && !intact])
                {
                    *t += usize::from(v)
                }
            }
            writeln!(
                change,
                "{s} {arm} {k} {step} {}",
                n.map(|x| x.to_string()).join(" ")
            )
            .unwrap()
        }
        out.flush().unwrap();
        println!("checked {which} {i} {s}")
    }
    let mut freq = BTreeMap::new();
    for values in clusters {
        *freq.entry(values).or_insert(0usize) += 1
    }
    let mut counts = log(
        d,
        &format!("{which}-clusters-{i}"),
        &format!("{} count", NAMES.join(" ")),
    );
    for (v, n) in freq {
        writeln!(counts, "{} {n}", v.map(|x| x.to_string()).join(" ")).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize, fresh: bool) {
    let (mut seen, which, base) = if fresh {
        (blocked(d), "sealed", d.out.clone())
    } else {
        let src = parent();
        let mut used = blocked(&src);
        for (name, _) in REFITS {
            let part = branch(&src, name);
            add_roots(&mut used, &part, "sixth");
            add_roots(&mut used, &part, "lessons")
        }
        (used, "replay", src.out)
    };
    let keys = fs::read_to_string(format!("{base}/streams.txt")).unwrap();
    let nums = keys
        .split_whitespace()
        .map(|k| k.parse::<u64>().unwrap())
        .collect::<Vec<_>>();
    assert_eq!(nums.len(), if fresh { 4 } else { 8 });
    assert_eq!(nums.iter().collect::<BTreeSet<_>>().len(), nums.len());
    let mut ledger = fs::File::create_new(format!("{}/{which}-draws.txt", d.out)).unwrap();
    writeln!(ledger, "panel excluded_before excluded_after").unwrap();
    let mut archive = inventory::Archive::new();
    for (i, key) in nums.into_iter().enumerate() {
        let n = seen.len();
        let xs = draw(&mut seen, key, threads);
        assert_eq!(seen.len(), n + 600);
        writeln!(ledger, "{i} {n} {}", seen.len()).unwrap();
        panel(d, &xs, threads, which, i, &mut archive);
    }
    if !fresh {
        assert_eq!(seen.len(), 7_089_170);
        let mut ids = seen.into_iter().collect::<Vec<_>>();
        ids.sort_unstable();
        let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
        for x in ids {
            f.write_all(&x.mine.to_le_bytes()).unwrap();
            f.write_all(&x.theirs.to_le_bytes()).unwrap()
        }
        f.flush().unwrap();
        inventory::inspect(d, &archive, threads)
    }
}
pub(super) fn play(d: &Dirs, threads: usize, key: u64) {
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls extra cpu_us",
    );
    for s in ALL {
        let p = Shared::new(s);
        let reference = PlayerSet::new(&parent(), s);
        let variants = plans(d, s);
        for id in [0, 1, 2, 3, 4, 5, 8, 11, 12] {
            let scores = games(&openings, threads, key, |x, k| {
                let (m, j) = match id {
                    0 => p.a.entry.act(&p.a.b, x, k),
                    12 => reference.act(1, x, k),
                    _ => variants[id].act(&p.options(x, k)),
                };
                (m, j, j == NONE)
            });
            let sum = |k: usize| scores.iter().map(|r| r.0[k]).sum::<usize>();
            let name = NAMES.get(id).copied().unwrap_or("separate");
            writeln!(
                out,
                "{s} {name} {} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6),
                scores.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
}
