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
