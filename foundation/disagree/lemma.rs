// The root calls bound applications, each sharing the same four predicate nodes.
fn record_fragment(b: &mut Build, v: &J) {
    let roles = ["safe_landing", "sole_demand", "unanswered", "double_finish"];
    let program = b.node(body("force", &[]));
    let checks = roles
        .into_iter()
        .map(|role| ("require", b.node(body(role, &[]))))
        .collect();
    b.row(program, checks);
    let mut bindings = vec![];
    for pair in v["bindings"].as_array().unwrap() {
        let call = b.node(body(
            "bind",
            &[
                ("block", Value::Int(pair[0].as_i64().unwrap())),
                ("counter", Value::Int(pair[1].as_i64().unwrap())),
            ],
        ));
        b.row(call, vec![("invoke", program)]);
        bindings.push(("apply", call));
    }
    b.row(ROOT + 2_000_000, bindings);
}
fn read_fragment(g: &Graph) -> J {
    let uses = links(g, ROOT + 2_000_000);
    let calls:Vec<_>=uses.iter().map(|e|{
        let id=target(e,"apply");
        let r=g.get(id).unwrap().record;
        let invokes=links(g,id);
        let pid=target(&invokes[0],"invoke");
        assert_eq!(g.get(pid).unwrap().record.label,"force");
        let predicates:Vec<_>=links(g,pid).iter().map(|p|g.get(target(p,"require")).unwrap().record.label.to_owned()).collect();
        json!({"node":id,"invoke":pid,"edge":e.id,"body":predicates,"offset":[int(r,"block"),int(r,"counter")]})
    }).collect();
    json!(calls)
}
