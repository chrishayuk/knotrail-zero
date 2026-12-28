//! Do later outcomes depend reproducibly on a collection of decisions?
use super::*;
const SIZE: usize = 8;
const GROUPS: usize = 48;
const N: usize = 256;

fn dirs(args: &[String]) -> ConfigDir {
    let c = ConfigDir {
        out: arg(args, "out", "results/strategy".into()),
        work: arg(args, "work", "work/strategy".into()),
        threads: arg(args, "threads", 8),
    };
    for path in [&c.out, &c.work] {
        fs::create_dir_all(path).unwrap()
    }
    c
}
// Greedy disjoint clusters based on overlap of active, distinguishing
// historical move terms. Do not use evaluation outcomes for clustering.
fn clusters(p: &Policy, pool: &[Lesson], shuffled: &[usize]) -> Vec<usize> {
    let sig: Vec<_> = pool.iter().map(|l| signature(p, l)).collect();
    let mut todo = shuffled.to_vec();
    let mut out = vec![];
    while let Some(i) = todo.pop() {
        let score = |j: usize| {
            let mut n = 0;
            let mut u = 0;
            for (&a, &b) in sig[i].iter().zip(&sig[j]) {
                n += usize::from(a && b);
                u += usize::from(a || b);
            }
            n * 1_000_000 / u.max(1)
        };
        todo.sort_by_cached_key(|&j| score(j));
        out.push(i);
        for _ in 1..SIZE {
            out.push(todo.pop().unwrap())
        }
    }
    out
}
fn groups_at(dir: &ConfigDir, seed: u64, g: usize, stream: u64) {
    let name = format!("groups-{seed}-{g}");
    let p = source(seed, g);
    let cp = p.compile(&C4);
    let opp = direct(&p);
    let mut book = dir.book(&name, &p);
    let base = book.tip;
    let mut rng = Rng::of(stream, seed, g as u64);
    let mut seen = HashSet::new();
    let mut pool = vec![];
    while pool.len() < SIZE * GROUPS {
        let path = game(&cp, rng.draw());
        if path.len() < SIZE {
            continue;
        }
        let start = rng.below(path.len() + 1 - SIZE);
        let block = &path[start..start + SIZE];
        if block
            .iter()
            .any(|e| e.l.share.len() < 2 || seen.contains(&canonical(e.l.s)))
        {
            continue;
        }
        for e in block {
            assert!(seen.insert(canonical(e.l.s)));
            pool.push(e.l.clone())
        }
    }
    let order: Vec<_> = (0..pool.len()).collect();
    let mut random = order.clone();
    shuffle(&mut random, rng.draw());
    let mut by_term = clusters(&p, &pool, &random);
    // Randomize the pairing of clusters to avoid preferentially pairing neighbours.
    let mut sets: Vec<_> = by_term.as_chunks::<SIZE>().0.to_vec();
    shuffle(&mut sets, rng.draw());
    by_term = sets.into_iter().flatten().collect();
    let mut tapes = vec![];
    for _ in 0..2 {
        let mut tape = Tape {
            batches: vec![],
            keys: vec![],
            roots: vec![],
        };
        for i in 0..4 {
            let n = if i < 2 { 64 - SIZE } else { 64 };
            tape.batches.push(
                collect(&cp, rng.draw(), n, &mut seen)
                    .into_iter()
                    .map(|e| e.l)
                    .collect(),
            );
            tape.keys.push(rng.draw());
        }
        tape.roots = probes(rng.draw(), &mut seen, N);
        assert_eq!(tape.roots.len(), N);
        tapes.push(tape)
    }
    let mut f = assess::writer(
        &dir.out,
        &name,
        "grouping group training_stream points2_a points2_b parent trial members",
    );
    let mut data = assess::writer(
        &dir.out,
        &format!("pool-{seed}-{g}"),
        "mine theirs search_shares",
    );
    for l in &pool {
        writeln!(data, "{} {} {:?}", l.s.mine, l.s.theirs, l.share).unwrap()
    }
    for (arm, ids) in [("Sequence", order), ("Random", random), ("Terms", by_term)] {
        let chunks = ids.as_chunks::<SIZE>().0;
        for (rep, tape) in tapes.iter().enumerate() {
            let models = par::map(chunks, dir.threads, |_, id| {
                let ls = id.map(|i| pool[i].clone());
                continue_group(&p, tape, &ls)
            });
            let checked: Vec<_> = models.into_iter().map(|q| trial(&mut book, q)).collect();
            let scores = par::map(&checked, dir.threads, |_, (q, _)| {
                let a = direct(q);
                [
                    points(&a, &opp, &tapes[0].roots),
                    points(&a, &opp, &tapes[1].roots),
                ]
            });
            for (j, [a, b]) in scores.iter().enumerate() {
                let members = chunks[j].map(|i| i.to_string()).join(" ");
                writeln!(
                    f,
                    "{arm} {j} {rep} {a} {b} {} {} {members}",
                    hex(&base),
                    checked[j].1
                )
                .unwrap()
            }
            assert_eq!(base, book.tip);
        }
    }
    let mut roots = assess::writer(&dir.work, &name, "mine theirs");
    let mut all: Vec<_> = seen.into_iter().collect();
    all.sort();
    for s in all {
        writeln!(roots, "{} {}", s.mine, s.theirs).unwrap()
    }
    println!("{name} done");
}
pub fn groups(args: &[String]) {
    let dir = dirs(args);
    for seed in 1..=3 {
        for g in WINDOWS {
            groups_at(&dir, seed, g, arg(args, "stream", 991_016))
        }
    }
}
mod slow;
pub use slow::consolidate;
pub(crate) fn exclude_history(mut seen: HashSet<State>) -> HashSet<State> {
    for g in 0..15 {
        for s in 1..=3 {
            assess::roots(&mut seen, &format!("work/retention/{s}/{g}.lessons"), 1);
        }
    }
    for (name, skip) in [
        ("results/future/answers.txt", 1),
        ("results/rehearsal/answers.txt", 1),
        ("results/retention/answers.txt", 4),
        ("results/context/questions.txt", 0),
    ] {
        for row in fs::read_to_string(name).unwrap().lines().skip(1) {
            let mut it = row.split_whitespace().skip(skip);
            seen.insert(canonical(State {
                mine: it.next().unwrap().parse().unwrap(),
                theirs: it.next().unwrap().parse().unwrap(),
            }));
        }
    }
    assess::roots(&mut seen, "work/retention/long-boards", 0);
    for s in 1..=3 {
        for row in fs::read_to_string(format!("work/future/stream-{s}-Uniform.txt"))
            .unwrap()
            .lines()
            .skip(1)
        {
            let (a, b) = row.split_once(' ').unwrap();
            seen.insert(canonical(State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }));
        }
    }
    seen
}
pub(crate) fn battery(threads: usize, seen: HashSet<State>, key: u64) -> assess::Battery {
    let mut seen = exclude_history(seen);
    println!("excluding {} roots", seen.len());
    let (exam, tasks) = crate::retain::population::population(threads, &mut seen, key);
    assess::Battery { exam, tasks }
}
mod conditional;
pub use conditional::conditional;
pub use conditional::proof::proof;
pub use conditional::trace;
pub use slow::confirm;
