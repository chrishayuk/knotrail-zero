// Factored response map. Nodes sharing an outcome but not a strategy stay distinct.
fn record_quiet(b: &mut Build, v: &J) {
    let program = v["strategy"].as_array().unwrap();
    let mut acts = vec![];
    for item in program {
        let m = item[0].as_i64().unwrap();
        acts.push(b.node(body("place", &[("file", Value::Int(m))])));
    }
    let mut roots = vec![];
    for (a, item) in acts.iter().zip(program) {
        let mut by = BTreeMap::new();
        for (j, y) in item[1].as_array().unwrap().iter().enumerate() {
            let i = y.as_i64().unwrap();
            if i >= 0 {
                *by.entry(i).or_insert(0i64) |= 1 << j;
            }
        }
        let mut edges = vec![];
        for (i, mask) in by {
            let group = b.node(body("replies", &[("files", Value::Int(mask))]));
            b.row(group, vec![("continue", acts[i as usize])]);
            edges.push(("when", group));
        }
        if !edges.is_empty() {
            b.row(*a, edges)
        }
        roots.push(("action", *a));
    }
    let mut reuse = BTreeMap::new();
    for row in v["rules"].as_array().unwrap() {
        let mut edges = vec![("justify", acts[row[1].as_u64().unwrap() as usize])];
        for ranges in row[0].as_array().unwrap() {
            let key = ranges.to_string();
            let mut tests = vec![];
            let id = *reuse.entry(key).or_insert_with(|| {
                let node = b.node(body("column", &[]));
                for pair in ranges.as_array().unwrap() {
                    let lo = pair[0].as_i64().unwrap();
                    let hi = pair[1].as_i64().unwrap();
                    tests.push((
                        "or",
                        b.node(body(
                            "range",
                            &[("lo", Value::Int(lo)), ("hi", Value::Int(hi))],
                        )),
                    ));
                }
                b.row(node, tests);
                node
            });
            edges.push(("require", id));
        }
        let grant = b.node(body(
            "grant",
            &[
                ("deny", Value::Int(row[2].as_i64().unwrap())),
                ("quiet", Value::Int(row[3].as_bool().unwrap() as i64)),
            ],
        ));
        b.row(grant, edges);
        roots.push(("allow", grant));
    }
    b.row(ROOT + 2_000_000, roots);
}
fn read_quiet(g: &Graph) -> J {
    let mut acts = vec![];
    let mut grants = vec![];
    let mut edges = vec![];
    let mut ids = BTreeMap::new();
    for e in links(g, ROOT + 2_000_000) {
        if e.record.label == "action" {
            let id = target(&e, "action");
            let r = g.get(id).unwrap().record;
            assert_eq!(r.label, "place");
            let mut files = vec![-1i64; 7];
            let choices = links(g, id);
            for item in &choices {
                let group = target(item, "when");
                let mask = int(g.get(group).unwrap().record, "files");
                let child = target(&links(g, group)[0], "continue");
                for j in 0..7 {
                    if mask & (1 << j) != 0 {
                        assert_eq!(files[j], -1);
                        files[j] = ids[&child]
                    }
                }
            }
            if choices.is_empty() {
                files.clear()
            }
            ids.insert(id, acts.len() as i64);
            acts.push(json!([int(r, "file"), files]));
        } else {
            let grant = target(&e, "allow");
            let r = g.get(grant).unwrap().record;
            let row = links(g, grant);
            assert_eq!(row.len(), 8);
            let mut tests = vec![];
            for link in &row[1..] {
                let mut set = vec![];
                for t in links(g, target(link, "require")) {
                    let interval = g.get(target(&t, "or")).unwrap().record;
                    set.push([int(interval, "lo"), int(interval, "hi")]);
                }
                tests.push(set);
            }
            let first = target(&row[0], "justify");
            edges.push(e.id);
            grants.push(json!([
                tests,
                ids[&first],
                int(r, "deny"),
                int(r, "quiet") == 1
            ]));
        }
    }
    json!({"rules":grants,"strategy":acts,"edges":edges})
}
