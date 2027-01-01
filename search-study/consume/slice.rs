// Make a fresh learning repository with the same live programme and historical
// policy evidence. Omit the discovery curriculum. Only the original repository
// retains all past proposals and the origin of the acquired directions.
fn extract(store: &Store<'_>, tip: Pin, path: &Path) {
    assert!(!path.exists());
    let g = Graph::open(store, tip).unwrap();
    assert_eq!(g.row(MASK).unwrap().uses()[0].target, WITNESS);
    let mut todo = vec![ASK, TEST];
    let mut edits = vec![];
    let mut seen = std::collections::BTreeSet::new();
    while let Some(id) = todo.pop() {
        if !seen.insert(id) {
            continue;
        }
        let rec = g.get(id).unwrap().record;
        assert!(!matches!(
            rec.label,
            "derive" | "prior_witness" | "directions" | "withheld"
        ));
        assert!(!matches!(id,300..=307|402..=407|EVENTS|TABLE|HISTORY));
        edits.push(Edit::PutNode(id, Body::from(rec)));
        let mut deps: Vec<_> = g.row(id).unwrap().uses().iter().map(|e| e.target).collect();
        if id == WITNESS {
            assert_eq!(deps[2], 307);
            deps[2] = 4;
        }
        if !deps.is_empty() {
            edits.push(row(id, &deps));
            todo.extend(deps);
        }
    }
    assert!(seen.contains(&4) && seen.contains(&WITNESS));
    let mut r = Repository::create(path, Durability::System).unwrap();
    let init = Store::new();
    let c = commit(&init, &[], &edits).unwrap();
    let hash = r.publish("main", &c, &[]).unwrap();
    println!("{} {} {}", code(tip), code(hash), seen.len());
}
fn refresh(repo: &mut Repository, store: &mut Store<'_>, arm: &str, evidence: &[u8]) {
    let tip = repo.head(arm).unwrap().unwrap();
    let v = sections(evidence);
    assert_eq!(v.len(), 7);
    let mut edits = vec![constant(
        BOUND,
        u32::from_le_bytes(v[6].try_into().unwrap()) as Id,
    )];
    let mut idx = 9000;
    for (&id, bytes) in [1, 2, MOV, SIZES, 530, 531].iter().zip(v) {
        let mut deps = vec![];
        for chunk in bytes.chunks(60000) {
            deps.push(idx);
            edits.push(node(idx, "column", &[("examples", Value::Bytes(chunk))]));
            idx += 1;
        }
        edits.push(row(id, &deps));
    }
    let c = commit(store, &[tip], &edits).unwrap();
    let new = repo.publish(arm, &c, &[]).unwrap();
    println!("{} {}", code(tip), code(new));
}
