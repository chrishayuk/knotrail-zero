// Separately address every reference, term, source and application.
fn scalar(b: &mut Build, label: &str, x: &J) -> Id {
    b.node(body(label, &[("value", Value::Int(x.as_i64().unwrap()))]))
}
fn record_roles(b: &mut Build, v: &J) {
    let mut index = vec![];
    for c in v["clauses"].as_array().unwrap() {
        let p = scalar(b, "clause", &c[0]);
        let mut cond = vec![];
        for t in c[1].as_array().unwrap() {
            let pt = b.node(body(
                "offset",
                &[
                    ("dx", Value::Int(t[0].as_i64().unwrap())),
                    ("dy", Value::Int(t[1].as_i64().unwrap())),
                ],
            ));
            cond.push(("own", pt));
        }
        b.row(p, cond);
        index.push(("test", p));
    }
    let mut ids = vec![];
    for r in v["patterns"].as_array().unwrap() {
        let p = scalar(b, "binding", &r[0]);
        let mut links = vec![("ending", scalar(b, "kind", &r[1]))];
        let mut slots = BTreeMap::new();
        for c in r[2].as_array().unwrap() {
            let slot = *slots
                .entry(c.as_i64().unwrap())
                .or_insert_with(|| scalar(b, "variable", c));
            links.push(("argument", slot));
        }
        for t in r[3].as_array().unwrap() {
            let ex = b.node(body("example", &[]));
            let mut row = vec![];
            for m in t.as_array().unwrap() {
                row.push(("column", scalar(b, "file", m)))
            }
            b.row(ex, row);
            links.push(("anchor", ex));
        }
        for c in r[4].as_array().unwrap() {
            links.push(("proof", scalar(b, "origin_rule", c)))
        }
        if let Some(i) = r[5].as_u64() {
            links.push(("requires", ids[i as usize]));
        }
        b.row(p, links);
        ids.push(p);
        index.push(("retain", p));
        index.push(("allow", p));
    }
    b.row(ROOT + 2_000_000, index);
}
fn read_roles(g: &Graph) -> J {
    let val = |id| int(g.get(id).unwrap().record, "value");
    let mut ids = BTreeMap::new();
    let (mut terms, mut patterns, mut grants) = (vec![], vec![], vec![]);
    for e in links(g, ROOT + 2_000_000) {
        let tag = e.record.label;
        let p = target(&e, tag);
        if tag == "test" {
            let mut t = vec![];
            for link in links(g, p) {
                let z = g.get(target(&link, "own")).unwrap().record;
                t.push(json!([int(z, "dx"), int(z, "dy"), 1]));
            }
            terms.push(json!([val(p), t]));
        } else if tag == "allow" {
            let i: usize = ids[&p];
            grants[i] = e.id;
        } else {
            assert_eq!(tag, "retain");
            let (mut pat, mut examples, mut proofs) = (vec![], vec![], vec![]);
            let (mut kind, mut suffix) = (-1i64, -1i64);
            for l in links(g, p) {
                let name = l.record.label;
                let t = target(&l, name);
                match name {
                    "ending" => kind = val(t),
                    "argument" => pat.push(val(t)),
                    "proof" => proofs.push(val(t)),
                    "anchor" => examples.push(
                        links(g, t)
                            .iter()
                            .map(|e| val(target(e, "column")))
                            .collect::<Vec<_>>(),
                    ),
                    "requires" => suffix = ids[&t] as i64,
                    _ => panic!(),
                }
            }
            ids.insert(p, patterns.len());
            patterns.push(json!([val(p), kind, pat, examples, proofs, suffix]));
            grants.push(0);
        }
    }
    json!({"clauses":terms,"patterns":patterns,"edges":grants})
}
