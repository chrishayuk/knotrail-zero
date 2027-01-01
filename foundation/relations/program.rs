// Each ordered operand, coefficient and proof occurrence remains addressable.
fn emit(b: &mut Build, x: &J) -> Id {
    if let Some(n) = x.as_i64() {
        return b.node(body("integer", &[("value", Value::Int(n))]));
    }
    let id = b.node(body("sequence", &[("value", Value::Int(i64::MIN))]));
    let row = x
        .as_array()
        .unwrap()
        .iter()
        .map(|v| ("operand", emit(b, v)))
        .collect();
    b.row(id, row);
    id
}
const LABELS: [&str; 6] = [
    "rules",
    "clauses",
    "observations",
    "pairs",
    "bins",
    "limits",
];
fn record_roles(b: &mut Build, v: &J) {
    let mut index = vec![];
    for name in LABELS {
        for r in v[name].as_array().unwrap() {
            let p = emit(b, r);
            index.push((name, p));
            if name == "rules" {
                index.push(("grant", p));
            }
        }
    }
    b.row(ROOT + 2_000_000, index);
}
fn expand(g: &Graph, id: Id) -> J {
    let x = int(g.get(id).unwrap().record, "value");
    if x != i64::MIN {
        return json!(x);
    }
    J::Array(
        links(g, id)
            .iter()
            .map(|e| expand(g, target(e, "operand")))
            .collect(),
    )
}
fn read_roles(g: &Graph) -> J {
    let mut out = json!({"edges":[]});
    for k in LABELS {
        out[k] = json!([]);
    }
    let mut ids = BTreeMap::new();
    for e in links(g, ROOT + 2_000_000) {
        let tag = e.record.label;
        let p = target(&e, tag);
        if tag == "grant" {
            let i: usize = ids[&p];
            out["edges"][i] = json!(e.id);
        } else {
            if tag == "rules" {
                ids.insert(p, out[tag].as_array().unwrap().len());
                out["edges"].as_array_mut().unwrap().push(json!(0));
            }
            out[tag].as_array_mut().unwrap().push(expand(g, p));
        }
    }
    out
}
