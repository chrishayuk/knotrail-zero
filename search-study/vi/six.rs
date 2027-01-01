// An ordered library separate from the scoring dependencies. Its output can
// change future proposal order without a path to the deployed score.
#[cfg(gate)]
#[path = "continuation.rs"]
mod continuation;
const INDEX: Id = 520;
const HISTORY_LOG: Id = 521;
const PRIORITY: Id = 522;
const SALT: Id = 523;
const FAMILIES: [&str; 13] = [
    "source", "A", "B", "P", "C", "D", "S", "random", "single", "optim", "ungated", "safe", "G",
];
#[cfg(not(reuse))]
fn directory(x: &[&V]) -> V {
    let mut v = vec![x[0][0]];
    // Column data contains two byte-sized signal indices per proposal.
    for row in &x[1..] {
        for [a, b] in row.as_chunks::<2>().0 {
            let key = a * 48 + b;
            if !v[1..].contains(&key) {
                v.push(key)
            }
        }
    }
    v
}
// Separate operator version for the condition-transfer study. Each entry
// carries the proposed pair and a one-based index into the imported graph.
#[cfg(reuse)]
fn directory(x: &[&V]) -> V {
    let mut values = vec![x[0][0]];
    assert_eq!(x.len(), 3);
    assert_eq!(x[1].len(), 2 * x[2].len());
    for ([a, b], g) in x[1].as_chunks::<2>().0.iter().zip(x[2].iter()) {
        values.push(a * 48 + b + g * 2304);
    }
    values
}
fn mix(r: &mut u64) -> u64 {
    *r = r.wrapping_add(0x9e3779b97f4a7c15);
    let mut a = *r;
    a = (a ^ (a >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    a = (a ^ (a >> 27)).wrapping_mul(0x94d049bb133111eb);
    a ^ (a >> 31)
}
fn shuffled(n: usize, r: &mut u64) -> Vec<usize> {
    let mut p = (0..n).collect::<Vec<_>>();
    for j in (1..n).rev() {
        p.swap(j, mix(r) as usize % (j + 1));
    }
    p
}
// Scratch accelerator. Examine all supplied coordinates on a deterministic
// 1/16 slice of discovery games' rows. Re-rank afresh for the second block.
fn screen(
    base: Vec<Term>,
    wave: usize,
    sites: &[i32],
    sizes: &[i32],
    logits: &[f64],
    targets: &[i32],
) -> Vec<Term> {
    let (gradient, _) = derivative(logits, targets, sizes);
    let mut points = vec![];
    let mut p = 0;
    for (i, &n) in sizes.iter().enumerate() {
        if i % 16 == 7 * wave {
            for j in p..p + n as usize {
                points.push((j, 1. / n as f32));
            }
        }
        p += n as usize;
    }
    let mut order = base
        .into_iter()
        .enumerate()
        .map(|(j, t)| {
            let mut slope = 0f32;
            let mut curv = 0f32;
            for &(i, w) in &points {
                let x = count(&sites[i * 12..i * 12 + 12], t.left, t.right) as f32;
                slope += gradient[i] * x;
                curv += w * x * x;
            }
            let merit = slope * slope / (curv + 192.);
            (merit, j, t)
        })
        .collect::<Vec<_>>();
    order.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    order.into_iter().take(64).map(|t| t.2).collect()
}
fn menu(base: Vec<Term>, m: i32, wave: usize, book: &[i32], available: usize) -> Vec<Term> {
    let mode = FAMILIES[m as usize];
    if matches!(mode, "source" | "S") {
        return base;
    }
    let mut seed = book[0] as u64 + wave as u64 * 65537;
    let mut priority = book[1..]
        .iter()
        .map(|&key| {
            base.iter()
                .position(|t| (t.left * 48 + t.right) as i32 == key % 2304)
                .unwrap()
        })
        .collect::<Vec<_>>();
    if mode == "optim" {
        assert!(!priority.is_empty());
        return priority.iter().map(|&i| base[i]).collect();
    }
    priority.truncate(32);
    if mode == "random" {
        let mut s = book[0] as u64 + 991;
        priority = shuffled(base.len(), &mut s)[..priority.len()].to_vec()
    }
    if mode == "single" {
        priority = base
            .iter()
            .enumerate()
            .filter_map(|(i, t)| (t.left == t.right).then_some(i))
            .collect()
    }
    if matches!(mode, "A" | "B") {
        priority.clear()
    }
    for i in shuffled(base.len(), &mut seed) {
        if !priority.contains(&i) {
            priority.push(i)
        }
        if priority.len() == 64 {
            break;
        }
    }
    let mut out = priority.into_iter().map(|i| base[i]).collect::<Vec<_>>();
    #[cfg(reuse)]
    {
        assert_eq!(mode, "P");
        for (term, key) in out.iter_mut().zip(&book[1..]) {
            assert_eq!((term.left * 48 + term.right) as i32, key % 2304);
            term.gate = key / 2304 - 1;
            assert!(term.gate < available as i32);
        }
    }
    if matches!(mode, "D" | "safe") && available > 0 {
        // Reuse a response from the current, already qualified graph.
        for t in &mut out[48..] {
            t.gate = (mix(&mut seed) as usize % available) as i32;
        }
    }
    assert_eq!(out.len(), 64);
    out
}
fn consequence(x: &[&V]) -> V {
    let mut out = grade(x);
    let mut i = 0;
    let mut total = 0.;
    let mut hits = 0i32;
    for (j, &n) in x[1].iter().enumerate() {
        let end = i + n as usize;
        if j >= x[3][0] as usize {
            let k = (i..end)
                .max_by_key(|&a| (x[0][a], std::cmp::Reverse(a)))
                .unwrap();
            total += x[2][k] as f64 / x[2][i..end].iter().sum::<i32>() as f64;
            hits += i32::from(x[2][k] == *x[2][i..end].iter().max().unwrap());
        }
        i = end;
    }
    let mean = total / (x[1].len() - x[3][0] as usize) as f64;
    out.extend(((mean * 1e12).round() as u64).to_le_bytes().map(i32::from));
    out.extend((hits as u64).to_le_bytes().map(i32::from));
    out
}
fn column(id: Id, data: &[u8]) -> Edit {
    node(id, "column", &[("examples", Value::Bytes(data))])
}
fn add(consumer: Id, parent: Id, t: [i32; 4], inputs: &[Id]) -> [Edit; 4] {
    let [a, b, g, w] = t;
    let mut deps = vec![SITES];
    if g >= 0 {
        deps.push(inputs[8 + g as usize]);
    }
    [
        node(
            consumer,
            "consumer",
            &[
                ("left", Value::Uint(a as Id)),
                ("right", Value::Uint(b as Id)),
                ("gate", Value::Int(g.into())),
            ],
        ),
        row(consumer, &deps),
        node(
            consumer + 1,
            "add_term",
            &[("weight", Value::Int(w.into()))],
        ),
        row(consumer + 1, &[parent, consumer]),
    ]
}
fn bootstrap(path: &Path, mode: &str, raw: &[u8]) {
    assert!(!path.exists());
    let v = sections(raw);
    assert_eq!(v.len(), 12);
    let tag = FAMILIES.iter().position(|&s| s == mode).unwrap();
    let u32v = |i: usize| u32::from_le_bytes(v[i].try_into().unwrap()) as Id;
    let mut edits = vec![
        constant(BOUND, u32v(6)),
        constant(TICK, 0),
        constant(MODE, tag as Id),
        constant(SALT, u32v(7)),
        constant(525, 1),
        node(4, "disabled", &[]),
        row(4, &[1]),
    ];
    let mut idx = 3000;
    for (&id, data) in [1, 2, MOV, SIZES, 530, 531].iter().zip(&v) {
        let mut dep = vec![];
        for bytes in data.chunks(60000) {
            edits.push(column(idx, bytes));
            dep.push(idx);
            idx += 1
        }
        edits.extend([node(id, "bundle", &[]), row(id, &dep)]);
    }
    let mut mask = vec![1, 2, 4];
    assert_eq!(v[8].len(), 80);
    for (j, r) in v[8].as_chunks::<10>().0.iter().enumerate() {
        mask.push(800 + j as Id);
        edits.push(column(800 + j as Id, r))
    }
    let mut sources = vec![SALT];
    if !v[9].is_empty() {
        edits.push(column(PRIORITY, v[9]));
        sources.push(PRIORITY)
    }
    if !v[10].is_empty() {
        edits.push(column(HISTORY_LOG, v[10]));
        sources.push(HISTORY_LOG)
    }
    let mut lib = vec![SITES, SIZES, CURRENT, TARGET, MODE, BOUND, TICK, INDEX];
    let mut prev = PRIOR;
    for (j, q) in v[11].as_chunks::<16>().0.iter().enumerate() {
        let term =
            std::array::from_fn(|i| i32::from_le_bytes(q[4 * i..4 * i + 4].try_into().unwrap()));
        let id = (if cfg!(reuse) { 4000 } else { 1000 }) + 2 * j as Id;
        edits.extend(add(id, prev, term, &lib));
        prev = id + 1;
        lib.push(id)
    }
    for (id, label, deps) in [
        (PRIOR, "unpack", vec![530]),
        (TARGET, "unpack", vec![531]),
        (INDEX, "vi_index", sources),
        (MASK, "closure", mask),
        (SITES, "probes", vec![1, 2, MASK, SIZES, MOV, 525]),
        (CURRENT, "result", vec![prev]),
        (ASK, "vi_invent", lib),
        (TEST, "vi_test", vec![CURRENT, SIZES, TARGET, BOUND]),
    ] {
        edits.extend([node(id, label, &[]), row(id, &deps)])
    }
    let mut repo = Repository::create(path, Durability::System).unwrap();
    let store = Store::new();
    let c = commit(&store, &[], &edits).unwrap();
    let p = repo.publish("main", &c, &[]).unwrap();
    println!("initial {mode} {}", code(p));
}
fn links(g: &Graph<'_>, id: Id) -> Vec<Id> {
    g.row(id).unwrap().uses().iter().map(|e| e.target).collect()
}
fn report(store: &Store<'_>, tip: Pin) {
    let g = Graph::open(store, tip).unwrap();
    let inputs = links(&g, ASK);
    let generation = u(&g.get(TICK).unwrap().record, "value");
    let stats = evaluate(store, tip, &[CURRENT, TEST, INDEX], vec![]);
    let mut iter = words(&stats[1]);
    let checksum = pin(&stats[0]
        .iter()
        .flat_map(|x| x.to_le_bytes())
        .collect::<Vec<u8>>());
    println!(
        "snapshot {} {} {} {} {} {} {}",
        generation,
        code(tip),
        code(checksum),
        iter.next().unwrap(),
        iter.next().unwrap(),
        iter.next().unwrap(),
        stats[2].len() - 1
    );
    for &id in &inputs[8..] {
        let c = g.get(id).unwrap();
        println!(
            "term {} {} {} {} {} {}",
            id,
            u(&c.record, "left"),
            u(&c.record, "right"),
            integer(&c.record, "gate"),
            links(&g, id).get(1).copied().unwrap_or(0),
            integer(&g.get(id + 1).unwrap().record, "weight")
        );
    }
}
fn advance(repo: &mut Repository, store: &mut Store<'_>) {
    let tip = repo.head("main").unwrap().unwrap();
    let g = Graph::open(store, tip).unwrap();
    let t = u(&g.get(TICK).unwrap().record, "value");
    let mode = FAMILIES[u(&g.get(MODE).unwrap().record, "value") as usize];
    let inputs = links(&g, ASK);
    let parent = links(&g, CURRENT)[0];
    let q = evaluate(store, tip, &[ASK, TEST], vec![]);
    let stats = words(&q[1]).collect::<Vec<_>>();
    #[cfg(gate)]
    let mut judge = continuation::Judge::new(store, tip, &g);
    let mut best = stats[0];
    let mut selected = None;
    println!(
        "offer {}",
        q[0].iter()
            .map(i32::to_string)
            .collect::<Vec<_>>()
            .join(" ")
    );
    for (j, rate) in [2, 1, 3].iter().enumerate() {
        let mut edits = vec![constant(TICK, t + 1)];
        let mut lib = inputs.clone();
        let mut score = parent;
        for (i, &[a, b, gate, w]) in q[0][1..].as_chunks::<4>().0.iter().enumerate() {
            let id = 1200 + t * 20 + 2 * i as Id;
            edits.extend(add(id, score, [a, b, gate, w * rate / 2], &inputs));
            score = id + 1;
            lib.push(id)
        }
        edits.extend([row(CURRENT, &[score]), row(ASK, &lib)]);
        #[cfg(gate)]
        edits.push(continuation::augment(
            &Graph::open(store, tip).unwrap(),
            &q[0][1..],
            *rate,
        ));
        let c = commit(store, &[tip], &edits).unwrap();
        let trial = format!("private/{t}/{j}");
        repo.branch(&trial, "main").unwrap();
        let p = repo.publish(&trial, &c, &[]).unwrap();
        c.admit(store).unwrap();
        let v = words(&evaluate(store, p, &[TEST], vec![])[0]).collect::<Vec<_>>();
        println!("trial {j} {} {} {} {}", v[0], v[1], v[2], code(p));
        let improves = v[0] < best && (mode != "safe" || v[1] >= stats[1]);
        #[cfg(gate)]
        let improves = judge.consider(store, p, improves);
        if improves {
            best = v[0];
            selected = Some((edits, j, p))
        }
    }
    let (edits, j, check) = selected.unwrap_or_else(|| (vec![constant(TICK, t + 1)], 99, tip));
    let c = commit(store, &[tip], &edits).unwrap();
    let new = repo.publish("main", &c, &[]).unwrap();
    if j == 99 {
        c.admit(store).unwrap();
    } else {
        assert_eq!(new, check)
    }
    println!("advance {t} {j} {}", code(new));
    report(store, new)
}
pub fn experiment(a: &[String]) {
    let file = Path::new(&a[2]);
    if a[1] == "vi-init" {
        bootstrap(file, &a[3], &fs::read(&a[4]).unwrap());
        return;
    }
    let mut r = Repository::open(file, Durability::System).unwrap();
    let mut st = r.load(Verify::Now).unwrap();
    let tip = r.head("main").unwrap().unwrap();
    match a[1].as_str() {
        "vi-step" => {
            for _ in 0..a[3].parse::<usize>().unwrap() {
                advance(&mut r, &mut st)
            }
        }
        #[cfg(gate)]
        "vi-enrol" => continuation::enrol(&mut r, &mut st, a),
        "vi-mute" => {
            // Disable only direct score contributions. Activations remain
            // available to any subsequent terms.
            let pair = [a[3].parse::<Id>().unwrap(), a[4].parse::<Id>().unwrap()];
            let g = Graph::open(&st, tip).unwrap();
            let mut zero = vec![];
            let mut undo = vec![];
            for &id in &links(&g, ASK)[8..] {
                let x = g.get(id).unwrap();
                if [u(&x.record, "left"), u(&x.record, "right")] == pair {
                    let w = integer(&g.get(id + 1).unwrap().record, "weight");
                    for (v, actions) in [(0, &mut zero), (w, &mut undo)] {
                        actions.push(node(
                            id + 1,
                            "add_term",
                            &[("weight", Value::Int(v.into()))],
                        ));
                    }
                }
            }
            assert!(!zero.is_empty());
            let before = evaluate(&st, tip, &[CURRENT, TEST], vec![]);
            let mut h = tip;
            for edits in [zero, undo] {
                let c = commit(&st, &[h], &edits).unwrap();
                h = r.publish("main", &c, &[]).unwrap();
                c.admit(&mut st).unwrap();
                report(&st, h);
            }
            assert_eq!(before, evaluate(&st, h, &[CURRENT, TEST], vec![]));
        }
        "vi-show" => report(&st, tip),
        "vi-retain" | "vi-cut" => {
            let before = evaluate(&st, tip, &[CURRENT, TEST, ASK, INDEX], vec![]);
            let mut head = tip;
            for (i, deps) in [vec![SALT], vec![SALT, PRIORITY]].iter().enumerate() {
                let c = commit(&st, &[head], &[row(INDEX, deps)]).unwrap();
                head = r.publish("main", &c, &[]).unwrap();
                c.admit(&mut st).unwrap();
                let after = evaluate(&st, head, &[CURRENT, TEST, ASK, INDEX], vec![]);
                assert_eq!(before[0..2], after[0..2]);
                assert_eq!(before[3] == after[3], i == 1);
                if i == 1 {
                    assert_eq!(before[2], after[2]);
                }
                println!(
                    "rewire {i} {} {}",
                    code(head),
                    code(pin(&after[2]
                        .iter()
                        .flat_map(|n| n.to_le_bytes())
                        .collect::<Vec<_>>()))
                );
                report(&st, head);
                if a[1] == "vi-cut" {
                    break;
                }
            }
        }
        "vi-check" => {
            let b = fs::read(&a[3]).unwrap();
            let obs = sections(&b);
            let mut changes: Vec<_> = [1, 2, MOV, SIZES, 530]
                .iter()
                .zip(obs)
                .map(|(&id, x)| (id, x.iter().copied().map(i32::from).collect()))
                .collect();
            changes.push((531, vec![]));
            let values = evaluate(&st, tip, &[CURRENT, MASK], changes);
            fs::write(
                &a[4],
                values[0]
                    .iter()
                    .flat_map(|x| x.to_le_bytes())
                    .chain(values[1].iter().map(|&i| i as u8))
                    .collect::<Vec<_>>(),
            )
            .unwrap()
        }
        _ => panic!("bad VI command"),
    }
}
