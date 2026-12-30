// Learning within the graph, using first changes as evidence.
// The supplied witness language is the older PERSIST language.
const EVENTS: Id = 740;
const SIZE: Id = 741;
const STUDY: Id = 742;
const WITNESS: Id = 743;
const VALIDATE: Id = 744;

fn mine(x: &[&V]) -> V {
    let n = x[4][0] as usize;
    let cases = words(x[0])
        .zip(words(x[1]))
        .zip(words(x[2]))
        .map(|((a, b), m)| (a, b, m))
        .take(n);
    crate::relations::learn(cases, x[3])
        .into_iter()
        .flatten()
        .collect()
}
fn close(x: &[&V]) -> V {
    let rules = crate::relations::Rules::new(
        x[3..]
            .iter()
            .map(|v| std::array::from_fn(|j| v[j] as i8 as i32))
            .collect(),
    );
    words(x[0])
        .zip(words(x[1]))
        .zip(words(x[2]))
        .flat_map(|((a, b), m)| {
            rules
                .complete(a, b, m, 64, true)
                .to_le_bytes()
                .map(i32::from)
        })
        .collect()
}
fn validate(x: &[&V]) -> V {
    let mut z = vec![0; 4];
    let mut at = 0;
    for (i, (base, m)) in words(x[0]).zip(words(x[1])).enumerate() {
        let n = x[2][at] as usize;
        at += 1;
        if i >= 6144 {
            let mut changes = 0;
            for q in 0..n {
                changes |= 1u64 << x[2][at + 2 * q];
            }
            z[0] += base.count_ones() as i32;
            z[1] += (base & changes).count_ones() as i32;
            z[2] += (m & !base).count_ones() as i32;
            z[3] += (m & changes & !base).count_ones() as i32;
        }
        at += 2 * n;
    }
    assert_eq!(at, x[2].len());
    z
}
fn survey(repo: &mut Repository, store: &mut Store<'_>, evidence: &[u8]) {
    let parts = sections(evidence);
    assert_eq!(parts.len(), 3);
    assert_eq!(parts[0].len(), 8 * 8192);
    let base = repo.head("curriculum").unwrap().unwrap();
    let g = Graph::open(store, base).unwrap();
    let restore: Vec<_> = [1, 2]
        .map(|id| {
            row(
                id,
                &g.row(id)
                    .unwrap()
                    .uses()
                    .iter()
                    .map(|e| e.target)
                    .collect::<Vec<_>>(),
            )
        })
        .to_vec();
    let mut edits = vec![
        node(ASK, "quiet", &[]),
        node(TEST, "quiet", &[]),
        node(HISTORY, "quiet", &[]),
    ];
    let mut next = 751;
    for (&id, bytes) in [1, 2, EVENTS].iter().zip(parts) {
        let mut cols = vec![];
        for chunk in bytes.chunks(60000) {
            cols.push(next);
            edits.push(node(next, "column", &[("examples", Value::Bytes(chunk))]));
            next += 1;
        }
        edits.extend([node(id, "bundle", &[]), row(id, &cols)]);
    }
    assert!(next < 800);
    let c = commit(store, &[base], &edits).unwrap();
    repo.branch("changes", "curriculum").unwrap();
    let blank = repo.publish("changes", &c, &[]).unwrap();
    c.admit(store).unwrap();
    for (arm, seed) in [("plain", 4), ("site", 300), ("link", 407), ("chain", 307)] {
        let mut winner = None;
        let mut highest = 0;
        for blocks in [128, 512, 1536] {
            let study = vec![
                node(STUDY, "directions", &[]),
                row(STUDY, &[1, 2, seed, EVENTS, SIZE]),
                constant(SIZE, blocks * 4),
            ];
            let branch = format!("survey/{arm}/{blocks}");
            let c = commit(store, &[blank], &study).unwrap();
            repo.branch(&branch, "changes").unwrap();
            let pin = repo.publish(&branch, &c, &[]).unwrap();
            c.admit(store).unwrap();
            let catalog = evaluate(store, pin, &[STUDY], vec![]).pop().unwrap();
            let mut rows = vec![1, 2, seed];
            let mut links = vec![];
            for (idx, v) in catalog.as_chunks::<10>().0.iter().enumerate() {
                let id = 800 + idx as Id;
                rows.push(id);
                links.push(node(
                    id,
                    "column",
                    &[("examples", Value::Bytes(&v.map(|a| a as u8)))],
                ));
            }
            links.extend([
                node(WITNESS, "closure", &[]),
                row(WITNESS, &rows),
                node(VALIDATE, "withheld", &[]),
                row(VALIDATE, &[seed, WITNESS, EVENTS]),
            ]);
            let c = commit(store, &[pin], &links).unwrap();
            let tip = repo.publish(&branch, &c, &[]).unwrap();
            c.admit(store).unwrap();
            let stats = evaluate(store, tip, &[VALIDATE], vec![]).pop().unwrap();
            println!(
                "trial {arm} {blocks} {} {} {} {} {} {}",
                catalog.len() / 10,
                stats[0],
                stats[1],
                stats[2],
                stats[3],
                code(tip)
            );
            if stats[3] == 0 && stats[2] > highest {
                highest = stats[2];
                winner = Some((branch, tip, blocks, catalog));
            }
        }
        let (branch, tip, n, catalog) = winner.unwrap_or(("changes".into(), blank, 0, vec![]));
        for q in catalog.as_chunks::<10>().0 {
            println!(
                "row {arm} {}",
                q.iter().map(i32::to_string).collect::<Vec<_>>().join(" ")
            );
        }
        for (suffix, mode) in [("", 2), ("-reuse", 4), ("-sham", 5)] {
            if arm != "chain" && !suffix.is_empty() {
                continue;
            }
            let name = format!("learned-{arm}{suffix}");
            let mut run = restore.clone();
            // Keep the observation columns and proposal history reachable on the
            // survey branch. Teacher inputs are not consulted by the live detector.
            run.extend([
                constant(MODE, mode),
                constant(TICK, 0),
                node(STUDY, "quiet", &[]),
                node(VALIDATE, "quiet", &[]),
            ]);
            for (id, label, deps) in [
                (MASK, "result", vec![if n > 0 { WITNESS } else { seed }]),
                (SITES, "probes", vec![1, 2, MASK, SIZES, MOV, MODE]),
                (CURRENT, "result", vec![PRIOR]),
                (
                    ASK,
                    "invent",
                    vec![SITES, SIZES, CURRENT, TARGET, MODE, BOUND, TICK],
                ),
                (TEST, "validate", vec![CURRENT, SIZES, TARGET, BOUND]),
            ] {
                run.extend([node(id, label, &[]), row(id, &deps)]);
            }
            let c = commit(store, &[tip], &run).unwrap();
            repo.branch(&name, &branch).unwrap();
            let deployed = repo.publish(&name, &c, &[]).unwrap();
            c.admit(store).unwrap();
            println!("adopt {name} {n} {}", code(deployed));
        }
    }
}

// Replay a stored private alternative using independent execution choices.
// No refutations or targets are supplied at audit time.
fn replay_survey(store: &Store<'_>, tip: Pin, path: &Path, output: &Path) {
    let g = Graph::open(store, tip).unwrap();
    let mut library = vec![];
    for edge in g.row(WITNESS).unwrap().uses().iter().skip(3) {
        let record = g.get(edge.target).unwrap();
        let Some(Value::Bytes(s)) = record.record.get("examples") else {
            panic!()
        };
        library.push(std::array::from_fn(|i| s[i] as i8 as i32));
    }
    println!("{library:?}");
    let rules = crate::relations::Rules::new(library);
    let data = fs::read(path).unwrap();
    let mut obs: Vec<_> = [1, 2]
        .iter()
        .zip(sections(&data))
        .map(|(&id, bytes)| (id, bytes.iter().copied().map(i32::from).collect()))
        .collect();
    obs.extend([(STUDY, vec![]), (VALIDATE, vec![])]);
    let heads = evaluate(store, tip, &[1, 2, 300, 407, 307, WITNESS], obs);
    let data: Vec<_> = heads.iter().map(|v| words(v).collect::<Vec<_>>()).collect();
    let seed = g.row(WITNESS).unwrap().uses()[2].target;
    let mut report = vec![];
    for (i, &a) in data[0].iter().enumerate() {
        let b = data[1][i];
        for (id, base) in [
            (4, 0),
            (300, data[2][i]),
            (407, data[3][i]),
            (307, data[4][i]),
        ] {
            let recurse = rules.complete(a, b, base, 64, true);
            if id == seed {
                assert_eq!(recurse, data[5][i]);
            }
            for m in [
                base,
                rules.complete(a, b, base, 1, false),
                rules.complete(a, b, base, 1, true),
                recurse,
            ] {
                report.extend(m.to_le_bytes());
            }
        }
    }
    fs::write(output, report).unwrap();
}
