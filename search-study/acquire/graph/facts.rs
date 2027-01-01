//! Generic pair grammar for a new target on the same sealed trajectories.
use super::*;
const A: Id = 1;
const B: Id = 2;
const REFUTE: Id = 3;
const ZERO: Id = 4;
const DIR: [(i32, i32); 8] = [
    (-1, -1),
    (0, -1),
    (1, -1),
    (1, 0),
    (1, 1),
    (0, 1),
    (-1, 1),
    (-1, 0),
];
fn words(v: &[i32]) -> impl Iterator<Item = u64> + '_ {
    v.as_chunks::<8>()
        .0
        .iter()
        .map(|b| u64::from_le_bytes(std::array::from_fn(|i| b[i] as u8)))
}
fn views(a: u64, b: u64, known: u64) -> [u64; 48] {
    let mut v = [0; 48];
    for (i, (dx, dy)) in DIR.iter().copied().enumerate() {
        let keep = match dx {
            1 => 0x7f7f7f7f7f7f7f7f,
            -1 => 0xfefefefefefefefe,
            _ => u64::MAX,
        };
        let shift = |m: u64| {
            m.rotate_right((dx + dy * 8).rem_euclid(64) as u32)
                & keep
                & match dy {
                    1 => u64::MAX >> 8,
                    -1 => u64::MAX << 8,
                    _ => u64::MAX,
                }
        };
        v[i] = !shift(!0);
        v[8 + i] = shift(a);
        v[16 + i] = shift(b);
        v[24 + i] = shift(!(a | b));
        v[32 + i] = shift(known & a);
        v[40 + i] = shift(known & b);
    }
    v
}
fn orbit(a: usize, b: usize) -> Vec<(usize, usize)> {
    let mut pairs = vec![];
    for r in [0, 2, 4, 6] {
        for sign in [1, 7] {
            let transform = |p: usize| p / 8 * 8 + (p % 8 * sign + r) % 8;
            let (x, y) = (transform(a), transform(b));
            pairs.push((x.min(y), x.max(y)));
        }
    }
    pairs.sort_unstable();
    pairs.dedup();
    pairs
}
fn mask(v: &[u64; 48], p: &[(usize, usize)]) -> u64 {
    p.iter().fold(0, |m, &(a, b)| m | (v[a] & v[b]))
}
fn proposals(x: &[&V]) -> V {
    // absolute colour is irrelevant, test the same relationship from both perspectives.
    let mut data = vec![];
    for ((((a, b), known), parent), refute) in words(x[0])
        .zip(words(x[1]))
        .zip(words(x[2]))
        .zip(words(x[3]))
        .zip(words(x[4]))
        .take(TRAIN)
    {
        for (own, other) in [(a, b), (b, a)] {
            data.push((views(own, other, known), own & !parent, refute));
        }
    }
    let mut pool = vec![];
    let limit = if x[5][0] == 0 { 32 } else { 48 };
    for a in 0..limit {
        for b in a..limit {
            let rule = orbit(a, b);
            if rule[0] != (a, b) {
                continue;
            }
            let mut gain = 0;
            let mut errors = 0;
            for (v, possible, refuted) in &data {
                let claimed = mask(v, &rule) & possible;
                errors += (claimed & refuted).count_ones();
                gain += claimed.count_ones();
            }
            if gain > 0 {
                pool.push((errors, std::cmp::Reverse(gain), a, b));
            }
        }
    }
    pool.sort_unstable();
    let mut offers = vec![];
    for (errors, std::cmp::Reverse(gain), a, b) in pool.into_iter().take(4) {
        offers.extend([a as i32, b as i32, gain as i32, errors as i32]);
    }
    offers
}
pub fn run(label: &str, rec: &Record<'_>, x: &[&V]) -> V {
    match label {
        "bundle" => x.iter().flat_map(|v| v.iter().copied()).collect(),
        "skip" => x[3].clone(),
        "empty_set" => vec![0; x[0].len()],
        "access" => vec![u(rec, "mode") as i32],
        "discover" => proposals(x),
        "derive" => {
            let p = orbit(u(rec, "a") as usize, u(rec, "b") as usize);
            let mut out = vec![];
            for (((a, b), known), parent) in words(x[0])
                .zip(words(x[1]))
                .zip(words(x[2]))
                .zip(words(x[3]))
            {
                let z = parent
                    | (a & mask(&views(a, b, known), &p))
                    | (b & mask(&views(b, a, known), &p));
                out.extend(z.to_le_bytes().map(i32::from));
            }
            out
        }
        "test" => {
            let (mut new, mut errors) = (0, 0);
            for (i, ((parent, trial), refuted)) in words(x[0])
                .zip(words(x[1]))
                .zip(words(x[2]))
                .enumerate()
                .skip(TRAIN)
            {
                assert_eq!(parent & !trial, 0);
                if i < 4096 {
                    new += (trial & !parent).count_ones();
                }
                errors += (trial & refuted).count_ones();
            }
            vec![new as i32, errors as i32]
        }
        _ => panic!("unknown spatial operation"),
    }
}
fn create(file: &Path, data: &[u8], mode: Id) {
    assert!(!file.exists() && mode < 3);
    let depth = data.len() / (4096 * 8 * 3);
    assert!(matches!(depth, 1 | 9));
    assert_eq!(data.len(), 4096 * 8 * 3 * depth);
    let mut repo = Repository::create(file, Durability::System).unwrap();
    let store = Store::new();
    let mut edits = vec![
        node(STEP, "access", &[("mode", Value::Uint(mode))]),
        node(ZERO, "empty_set", &[]),
        row(ZERO, &[A]),
        node(SCORE, "result", &[]),
        row(SCORE, &[ZERO]),
        node(PROPOSE, "discover", &[]),
        row(PROPOSE, &[A, B, ZERO, ZERO, REFUTE, STEP]),
        node(GATE, "test", &[]),
        row(GATE, &[ZERO, ZERO, REFUTE]),
    ];
    for (i, column) in data.chunks_exact(4096 * 8 * depth).enumerate() {
        let mut chunks = vec![];
        for (j, v) in column.as_chunks::<{ 4096 * 8 }>().0.iter().enumerate() {
            let id = if depth == 1 {
                1 + i as Id
            } else {
                10 + (i * depth + j) as Id
            };
            edits.push(node(id, "column", &[("examples", Value::Bytes(v))]));
            chunks.push(id);
        }
        if depth > 1 {
            edits.extend([node(1 + i as Id, "bundle", &[]), row(1 + i as Id, &chunks)]);
        }
    }
    repo.publish("main", &commit(&store, &[], &edits).unwrap(), &[])
        .unwrap();
}
fn read(store: &Store<'_>, pin: Pin, id: Id, data: Option<&[u8]>) -> V {
    let graph = Graph::open(store, pin).unwrap();
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    let mut obs = vec![];
    if id != PROPOSE {
        obs.push((PROPOSE, vec![]));
    }
    if let Some(bytes) = data {
        assert!(bytes.len().is_multiple_of(16));
        for (i, v) in bytes.chunks_exact(bytes.len() / 2).enumerate() {
            obs.push((1 + i as Id, v.iter().copied().map(i32::from).collect()));
        }
        obs.extend([(REFUTE, vec![]), (GATE, vec![])]);
    }
    session.observe(&graph, obs).unwrap();
    session.value(0, id).unwrap().clone()
}
pub fn driver(args: &[String], path: &Path) {
    if args[1] == "facts-init" {
        create(path, &fs::read(&args[3]).unwrap(), args[4].parse().unwrap());
        return;
    }
    let mut repo = Repository::open(path, Durability::System).unwrap();
    let mut store = repo.load(Verify::Now).unwrap();
    let mut tip = repo.head("main").unwrap().unwrap();
    if args[1] == "facts-revise" {
        // Reuse a losing private proposal on top of the complete stored chain.
        // Write just the body. Its inputs and all subsequent nodes stay intact.
        let id: Id = args[3].parse().unwrap();
        let trial = repo
            .head(&format!("facts/{id}/{}", args[4]))
            .unwrap()
            .unwrap();
        let prev = Graph::open(&store, tip).unwrap();
        let other = Graph::open(&store, trial).unwrap();
        let targets = |g: &Graph<'_>| {
            g.row(id)
                .unwrap()
                .uses()
                .iter()
                .map(|e| e.target)
                .collect::<Vec<_>>()
        };
        assert_eq!(targets(&prev), targets(&other));
        let old = prev.get(id).unwrap().record;
        let new = other.get(id).unwrap().record;
        assert_eq!((old.label, new.label), ("derive", "derive"));
        let edit = Edit::PutNode(id, Body::from(new));
        let undo = Edit::PutNode(id, Body::from(old));
        let short = |p: Pin| p.iter().map(|x| format!("{x:02x}")).collect::<String>();
        let c = commit(&store, &[tip], &[edit]).unwrap();
        repo.branch("amended", "main").unwrap();
        let amended = repo.publish("amended", &c, &[]).unwrap();
        c.admit(&mut store).unwrap();
        let c = commit(&store, &[amended], &[undo]).unwrap();
        repo.branch("restored", "amended").unwrap();
        let restored = repo.publish("restored", &c, &[]).unwrap();
        assert_eq!(repo.head("main").unwrap(), Some(tip));
        println!(
            "{} {} {} {}",
            short(tip),
            short(trial),
            short(amended),
            short(restored)
        );
        return;
    }
    if args[1] == "facts-read" {
        let input = fs::read(&args[3]).unwrap();
        let mut result = vec![];
        for branch in ["main", "amended", "restored"] {
            let pin = repo.head(branch).unwrap().unwrap();
            result.extend(
                read(&store, pin, SCORE, Some(&input))
                    .iter()
                    .map(|&n| n as u8),
            );
        }
        fs::write(&args[4], result).unwrap();
        return;
    }
    if args[1] == "facts-drop" {
        let data = fs::read(&args[3]).unwrap();
        let graph = Graph::open(&store, tip).unwrap();
        let last = graph.row(SCORE).unwrap().uses()[0].target;
        let mut result = vec![];
        for omitted in FIRST..=last {
            let c = commit(&store, &[tip], &[node(omitted, "skip", &[])]).unwrap();
            let branch = c.pin();
            c.admit(&mut store).unwrap();
            result.extend(
                read(&store, branch, SCORE, Some(&data))
                    .iter()
                    .map(|&a| a as u8),
            );
        }
        assert_eq!(repo.head("main").unwrap(), Some(tip));
        fs::write(&args[4], result).unwrap();
        return;
    }
    if args[1] == "facts-predict" {
        let observation = fs::read(&args[3]).unwrap();
        let mut scores = vec![];
        loop {
            scores.extend(
                read(&store, tip, SCORE, Some(&observation))
                    .iter()
                    .map(|&v| v as u8),
            );
            let graph = Graph::open(&store, tip).unwrap();
            let Some(p) = graph.parents().unwrap().first().copied() else {
                break;
            };
            tip = p;
        }
        fs::write(&args[4], scores).unwrap();
        return;
    }
    assert_eq!(args[1], "facts-step");
    for _ in 0..args[3].parse::<usize>().unwrap() {
        let graph = Graph::open(&store, tip).unwrap();
        let mode = u(&graph.get(STEP).unwrap().record, "mode");
        let parent = graph.row(SCORE).unwrap().uses()[0].target;
        let id = if parent == ZERO { FIRST } else { parent + 1 };
        let src = graph.row(PROPOSE).unwrap().uses()[2].target;
        let next = match mode {
            0 => ZERO,
            1 => FIRST,
            _ => id,
        };
        let offers = read(&store, tip, PROPOSE, None);
        let mut best = 0;
        let mut winner = None;
        for (j, &[a, b, gain, bad]) in offers.as_chunks::<4>().0.iter().enumerate() {
            let edits = vec![
                node(
                    id,
                    "derive",
                    &[("a", Value::Uint(a as Id)), ("b", Value::Uint(b as Id))],
                ),
                row(id, &[A, B, src, parent]),
                row(SCORE, &[id]),
                row(GATE, &[parent, id, REFUTE]),
                row(PROPOSE, &[A, B, next, id, REFUTE, STEP]),
            ];
            let name = format!("facts/{id}/{j}");
            let c = commit(&store, &[tip], &edits).unwrap();
            let head = repo.head(&name).unwrap();
            if head != Some(c.pin()) {
                if head.is_none() {
                    repo.branch(&name, "main").unwrap();
                }
                repo.publish(&name, &c, &[]).unwrap();
                c.admit(&mut store).unwrap();
            }
            let p = repo.head(&name).unwrap().unwrap();
            let q = read(&store, p, GATE, None);
            println!(
                "trial {id} {j} {src} {a} {b} {gain} {bad} {} {}",
                q[0], q[1]
            );
            if bad == 0 && q[1] == 0 && q[0] > best {
                best = q[0];
                winner = Some((edits, j, p));
            }
        }
        let Some((edits, j, p)) = winner else {
            println!("stop {id}");
            break;
        };
        let c = commit(&store, &[tip], &edits).unwrap();
        tip = repo.publish("main", &c, &[]).unwrap();
        assert_eq!(tip, p);
        println!(
            "accept {id} {j} {}",
            tip.iter().map(|x| format!("{x:02x}")).collect::<String>()
        );
    }
}
