// Shared suffixes have their own identity. Each parent supplies relative addresses.
fn phrase(b: &mut Build, cache: &mut BTreeMap<Vec<i64>, Id>, steps: &[i64]) -> Id {
    let relative: Vec<i64> = steps.iter().map(|x| x - steps[0]).collect();
    if let Some(id) = cache.get(&relative) {
        return *id;
    }
    let id = if steps.len() == 1 {
        b.node(body("double", &[]))
    } else {
        let refute = steps.len() % 2 == 0;
        let next = if refute { 1 } else { 2 };
        let child = phrase(b, cache, &steps[next..]);
        let node = b.node(body(
            if refute { "veto" } else { "force" },
            &[
                ("next", Value::Int(relative[next])),
                ("block", Value::Int(relative[1])),
            ],
        ));
        b.row(node, vec![("then", child)]);
        node
    };
    cache.insert(relative, id);
    id
}
fn record_tactical(b: &mut Build, v: &J) {
    let mut cache = BTreeMap::new();
    let mut uses = vec![];
    for row in v["rules"].as_array().unwrap() {
        let seq: Vec<i64> = serde_json::from_value(row[0].clone()).unwrap();
        let id = phrase(b, &mut cache, &seq);
        let op = b.node(body(
            "permission",
            &[("arms", Value::Int(row[1].as_i64().unwrap()))],
        ));
        b.row(op, vec![("call", id)]);
        uses.push(("allow", op));
    }
    b.row(ROOT + 2_000_000, uses)
}
fn read_tactical(g: &Graph) -> J {
    let mut rows = vec![];
    for u in links(g, ROOT + 2_000_000) {
        let grant = target(&u, "allow");
        let mode = int(g.get(grant).unwrap().record, "arms");
        let mut id = target(&links(g, grant)[0], "call");
        let mut ids = vec![];
        let mut seq = vec![0i64];
        loop {
            assert!(ids.len() < 6);
            ids.push(id);
            let node = g.get(id).unwrap().record;
            let origin = *seq.last().unwrap();
            match node.label {
                "double" => break,
                "force" => seq.push(origin + int(node, "block")),
                "veto" => assert_eq!(seq.len(), 1),
                _ => panic!("unknown step"),
            }
            seq.push(origin + int(node, "next"));
            id = target(&links(g, id)[0], "then");
        }
        rows.push(json!([seq, mode, u.id, ids]));
    }
    json!(rows)
}
