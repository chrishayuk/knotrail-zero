// Packed observations are allowed to come from a different environment.
// Use an entirely separate repository, with no Othello edges or initial state.
pub fn create(path: &Path, data: &[u8]) {
    assert!(!path.exists());
    let v = sections(data);
    assert_eq!(v.len(), 5);
    assert_eq!(v[0].len(), v[2].len() * 12);
    assert_eq!(v[2].len(), v[3].len());
    let mut repo = Repository::create(path, Durability::System).unwrap();
    let mut store = Store::new();
    let mut edits = vec![
        constant(BOUND, u32::from_le_bytes(v[4].try_into().unwrap()) as Id),
        constant(TICK, 0),
        constant(MODE, 1),
    ];
    let mut idx = 600;
    for (&id, bytes) in [532, SIZES, 530, 531].iter().zip(&v) {
        let mut dep = vec![];
        for chunk in bytes.chunks(60000) {
            edits.push(node(idx, "column", &[("examples", Value::Bytes(chunk))]));
            dep.push(idx);
            idx += 1;
        }
        edits.extend([node(id, "bundle", &[]), row(id, &dep)]);
    }
    assert!(idx < 1000);
    for (id, label, deps) in [
        (SITES, "unpack", vec![532]),
        (PRIOR, "unpack", vec![530]),
        (TARGET, "unpack", vec![531]),
        (CURRENT, "result", vec![PRIOR]),
        (
            ASK,
            "invent",
            vec![SITES, SIZES, CURRENT, TARGET, MODE, BOUND, TICK],
        ),
        (TEST, "validate", vec![CURRENT, SIZES, TARGET, BOUND]),
    ] {
        edits.extend([node(id, label, &[]), row(id, &deps)]);
    }
    let root = commit(&store, &[], &edits).unwrap();
    let tip = repo.publish("main", &root, &[]).unwrap();
    root.admit(&mut store).unwrap();
    for (arm, mode) in [("pairs", 1), ("promote", 4), ("sham", 5)] {
        repo.branch(arm, "main").unwrap();
        let c = commit(&store, &[tip], &[constant(MODE, mode)]).unwrap();
        repo.publish(arm, &c, &[]).unwrap();
        c.admit(&mut store).unwrap();
    }
}
fn foreign(store: &Store<'_>, tip: Pin, input: &Path, output: &Path) {
    let data = fs::read(input).unwrap();
    let v = sections(&data);
    assert_eq!(v.len(), 3);
    let mut obs: Vec<_> = [532, SIZES, 530]
        .iter()
        .zip(v)
        .map(|(&id, bytes)| (id, bytes.iter().copied().map(i32::from).collect()))
        .collect();
    obs.push((531, vec![]));
    let pred = evaluate(store, tip, &[CURRENT], obs);
    fs::write(
        output,
        pred[0]
            .iter()
            .flat_map(|v| v.to_le_bytes())
            .collect::<Vec<_>>(),
    )
    .unwrap();
}

// Use only in the archived experiment after proving the proportionality.
// The score no longer reads the redundant term. The library still owns that
// predicate so discovery can refer to its identity after the optimisation.
fn fold(repo: &mut Repository, store: &mut Store<'_>) {
    let tip = repo.head("promote").unwrap().unwrap();
    let g = Graph::open(store, tip).unwrap();
    let w = |id| integer(&g.get(id).unwrap().record, "weight");
    assert_eq!((w(1025), w(1045)), (33656, 27763));
    assert_eq!(g.row(1045).unwrap().uses()[1].target, 1044);
    let parent = g.row(1045).unwrap().uses()[0].target;
    let edits = [
        node(
            1025,
            "add_term",
            &[("weight", Value::Int((w(1025) + 2 * w(1045)).into()))],
        ),
        node(1045, "result", &[("weight", Value::Int(0))]),
        row(1045, &[parent]),
    ];
    let c = commit(store, &[tip], &edits).unwrap();
    repo.branch("folded", "promote").unwrap();
    let new = repo.publish("folded", &c, &[]).unwrap();
    c.admit(store).unwrap();
    println!("{} {}", code(tip), code(new));
}
