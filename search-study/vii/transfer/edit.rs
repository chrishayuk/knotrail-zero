// New study-specific calls. Original scores, activations and qualification
// operators are unchanged. Inputs contain no evaluation outcomes.
fn reconfigure(repo: &mut Repository, store: &mut Store<'_>, raw: &[u8]) {
    let head = repo.head("main").unwrap().unwrap();
    let g = Graph::open(store, head).unwrap();
    let ids = links(&g, ASK);
    let chunks = sections(raw);
    let mut edits = vec![];
    if !chunks[0].is_empty() {
        assert!(chunks[0].len() <= 64);
        assert_eq!(chunks[0].len(), chunks[1].len() * 2);
        edits.push(column(PRIORITY, chunks[0]));
        edits.push(column(HISTORY_LOG, chunks[1]));
    }
    if !chunks[2].is_empty() {
        for (j, bytes) in chunks[2].as_chunks::<4>().0.iter().enumerate() {
            let id = ids[8 + j];
            assert_eq!(id, 4000 + 2 * j as Id);
            let w = i32::from_le_bytes(*bytes);
            edits.push(node(
                id + 1,
                "add_term",
                &[("weight", Value::Int(w.into()))],
            ));
        }
    }
    let c = commit(store, &[head], &edits).unwrap();
    let pin = repo.publish("main", &c, &[]).unwrap();
    c.admit(store).unwrap();
    report(store, pin)
}
