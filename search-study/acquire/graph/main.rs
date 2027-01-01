//! Zero V prototype. Run a whole column of candidate observations per tick.
//! The repository owns the acquired program, replay evidence, curriculum and cursor.
mod choice;
mod facts;
use knotrail::{compute::*, ordered2::*, pin, Id, Pin};
use std::{env, fs, path::Path};
const N: Id = 263;
const COUNT: Id = 264;
const LENGTH: Id = 265;
const BASE: Id = 266;
const SCORE: Id = 267;
const PROPOSE: Id = 268;
const GATE: Id = 269;
const STEP: Id = 270;
const TRAIN: usize = 3072;
const FIRST: Id = 300;
type V = Vec<i32>;
fn u(rec: &Record<'_>, key: &str) -> Id {
    if let Some(Value::Uint(x)) = rec.get(key) {
        x
    } else {
        panic!("missing {key}")
    }
}
fn residual(y: &[i32], s: &[i32], sizes: &[i32]) -> V {
    assert_eq!(y.len(), s.len());
    let mut r: V = y
        .iter()
        .zip(s)
        .map(|(&v, &q)| (1000. * (v as f64).ln_1p()).round() as i32 - q)
        .collect();
    let mut i = 0;
    for &n in sizes {
        let end = i + n as usize;
        let mean = r[i..end].iter().sum::<i32>() / n;
        for v in &mut r[i..end] {
            *v -= mean;
        }
        i = end;
    }
    assert_eq!(i, r.len());
    r
}
fn loss(r: &[i32]) -> i64 {
    r.iter().map(|&x| i64::from(x).pow(2)).sum()
}
// Compare only stored private examples. A lost maximum means no longer
// matching a most-visited action. These are not solved outcomes.
fn grade(y: &[i32], sizes: &[i32], parent: &[i32], trial: &[i32]) -> V {
    let mut i = 0;
    let mut gain = 0;
    let mut damage = 0;
    let split = sizes[..TRAIN].iter().sum::<i32>() as usize;
    for &n in sizes {
        let end = i + n as usize;
        if i >= split {
            let hits = |x: &[i32]| {
                let a = (i..end)
                    .max_by_key(|&a| (x[a], std::cmp::Reverse(a)))
                    .unwrap();
                y[a] == *y[i..end].iter().max().unwrap()
            };
            match (hits(parent), hits(trial)) {
                (true, false) => damage += 1,
                (false, true) => gain += 1,
                _ => {}
            }
        }
        i = end;
    }
    let change =
        loss(&residual(y, parent, sizes)[split..]) - loss(&residual(y, trial, sizes)[split..]);
    vec![(change / 100) as i32, gain, damage]
}
// Query the currently reachable vocabulary. Each column is an actual dependency.
// Use a deterministic rotation of the offer list after a failed revision.
fn propose(y: &[i32], sizes: &[i32], scores: &[i32], lib: &[&V], wave: usize) -> V {
    let n = sizes[..TRAIN].iter().sum::<i32>() as usize;
    let r = residual(&y[..n], &scores[..n], &sizes[..TRAIN]);
    let estimate = |a: &V, b: Option<&V>, exclude: bool| {
        let mut norm = 48i64;
        let mut g = 0i64;
        for i in 0..n {
            if a[i] != 0 && b.is_none_or(|x| (x[i] != 0) ^ exclude) {
                norm += 1;
                g += i64::from(r[i]);
            }
        }
        (g * g / norm, (g * 3 / (4 * norm)) as i32)
    };
    let mut rank: Vec<_> = lib
        .iter()
        .enumerate()
        .map(|(i, a)| (estimate(a, None, false).0, i))
        .collect();
    rank.sort_unstable_by(|x, y| y.cmp(x));
    let mut active: Vec<_> = rank.iter().take(22).map(|p| p.1).collect();
    // Previously acquired predicates may compete as operands, never mandatory.
    active.extend(N as usize..lib.len());
    for j in 0..8 {
        active.push((j * 31 + wave * 13) % N as usize);
    }
    active.sort_unstable();
    active.dedup();
    let mut offers = vec![];
    for &a in &active {
        for &b in &active {
            if a == b {
                continue;
            }
            let exclude = a > b;
            let (quality, w) = estimate(lib[a], Some(lib[b]), exclude);
            if w != 0 {
                offers.push((quality, a, b, exclude, w));
            }
        }
    }
    offers.sort_unstable_by(|a, b| b.cmp(a));
    let mut v = vec![];
    for (_, a, b, t, w) in offers.into_iter().take(4) {
        v.extend([a as i32, b as i32, t as i32, w]);
    }
    v
}
struct Ops;
impl Operations for Ops {
    type Value = V;
    type Error = String;
    fn version(&self) -> Pin {
        pin(b"zero-v-othello/1")
    }
    fn identity(&self, v: &V) -> Pin {
        pin(&v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<_>>())
    }
    fn dependence(&self, _: &Outgoing<'_>, _: &Occurrence<'_>) -> Dependence {
        Dependence::Value
    }
    fn run(&self, call: Call<'_, V>) -> Result<V, String> {
        let rec = &call.node.record;
        let x: Vec<_> = call.inputs.iter().map(|i| i.value().unwrap()).collect();
        if let Some(observed) = call.observed {
            return Ok(observed.clone());
        }
        Ok(match rec.label {
            "bundle" | "skip" | "discover" | "derive" | "access" | "empty_set" | "test" => {
                facts::run(rec.label, rec, &x)
            }
            "column" => {
                if let Some(Value::Bytes(b)) = rec.get("examples") {
                    b.iter().map(|&v| i32::from(v)).collect()
                } else {
                    return Err("column without evidence".into());
                }
            }
            "step" => vec![u(rec, "wave") as i32],
            "disabled" => vec![0; x[0].len()],
            "base" => x[0].iter().map(|v| v * 700).collect(),
            "and" | "except" => {
                let inv = i32::from(rec.label == "except");
                x[0].iter().zip(x[1]).map(|(a, b)| a & (b ^ inv)).collect()
            }
            "adjust" => {
                let Some(Value::Int(w)) = rec.get("weight") else {
                    return Err("bad weight".into());
                };
                x[0].iter()
                    .zip(x[1])
                    .map(|(a, b)| a + b * w as i32)
                    .collect()
            }
            "result" => x[0].clone(),
            "offers" | "decision" => {
                if x[0].is_empty() {
                    vec![]
                } else {
                    let next = if rec.label == "decision" {
                        choice::propose
                    } else {
                        propose
                    };
                    next(x[0], x[1], x[2], &x[4..], x[3][0] as usize)
                }
            }
            "qualify" | "count" => {
                if x[0].is_empty() {
                    vec![]
                } else {
                    let compare = if rec.label == "count" {
                        choice::grade
                    } else {
                        grade
                    };
                    compare(x[0], x[1], x[2], x[3])
                }
            }
            _ => return Err("bad operation".into()),
        })
    }
}
fn node(id: Id, name: &str, props: &[(&str, Value<'_>)]) -> Edit {
    Edit::PutNode(id, Body::new(name, 1, props).unwrap())
}
fn row(id: Id, deps: &[Id]) -> Edit {
    Edit::SetRow(
        id,
        deps.iter()
            .enumerate()
            .map(|(j, &target)| EdgeDecl {
                id: 1_000_000 + id * 10000 + j as Id,
                target,
                port: 0,
                weight: 1.,
                body: Body::new("read", 1, &[]).unwrap(),
            })
            .collect(),
    )
}
fn step(wave: Id, mode: Id) -> Edit {
    node(
        STEP,
        "step",
        &[("mode", Value::Uint(mode)), ("wave", Value::Uint(wave))],
    )
}
fn init(file: &Path, data: &[u8], mode: Id) {
    assert!(!file.exists() && mode < 6);
    let mut repo = Repository::create(file, Durability::System).unwrap();
    let store = Store::new();
    let sizes = &data[..4096];
    let n = sizes.iter().map(|&a| a as usize).sum::<usize>();
    assert_eq!(data.len(), 4096 + n * COUNT as usize);
    let mut edits = vec![
        step(0, mode),
        node(LENGTH, "column", &[("examples", Value::Bytes(sizes))]),
    ];
    for (i, b) in data[4096..].chunks_exact(n).enumerate() {
        edits.push(node(
            1 + i as Id,
            "column",
            &[("examples", Value::Bytes(b))],
        ));
    }
    edits.extend([
        node(BASE, "base", &[]),
        node(SCORE, "result", &[]),
        node(PROPOSE, if mode >= 3 { "decision" } else { "offers" }, &[]),
        node(GATE, if mode >= 3 { "count" } else { "qualify" }, &[]),
        row(BASE, &[N]),
        row(SCORE, &[BASE]),
        row(GATE, &[COUNT, LENGTH, BASE, BASE]),
    ]);
    let mut inputs = vec![COUNT, LENGTH, SCORE, STEP];
    inputs.extend(1..=N);
    edits.push(row(PROPOSE, &inputs));
    let c = commit(&store, &[], &edits).unwrap();
    repo.publish("main", &c, &[]).unwrap();
}
fn execute(store: &Store<'_>, tip: Pin, data: Option<&[u8]>, id: Id) -> V {
    let graph = Graph::open(store, tip).unwrap();
    let mut exec = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    let mut obs = vec![];
    if let Some(bytes) = data {
        assert!(bytes.len().is_multiple_of(N as usize));
        for (i, b) in bytes.chunks_exact(bytes.len() / N as usize).enumerate() {
            obs.push((1 + i as Id, b.iter().map(|&x| i32::from(x)).collect()));
        }
        obs.extend([(COUNT, vec![]), (LENGTH, vec![])]);
    }
    exec.observe(&graph, obs).unwrap();
    exec.value(0, id).unwrap().clone()
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let path = Path::new(&args[2]);
    if args[1].starts_with("facts-") {
        facts::driver(&args, path);
        return;
    }
    if args[1] == "init" {
        init(path, &fs::read(&args[3]).unwrap(), args[4].parse().unwrap());
        return;
    }
    let mut repo = Repository::open(path, Durability::System).unwrap();
    let mut store = repo.load(Verify::Now).unwrap();
    let mut tip = repo.head("main").unwrap().unwrap();
    if args[1] == "history" {
        loop {
            let graph = Graph::open(&store, tip).unwrap();
            let state = graph.get(STEP).unwrap();
            let wave = u(&state.record, "wave");
            if wave == 0 {
                assert!(graph.parents().unwrap().is_empty());
                break;
            }
            let parent = graph.parents().unwrap()[0];
            let mut picked = 99;
            for j in 0..4 {
                let Some(p) = repo.head(&format!("trial/{}/{j}", wave - 1)).unwrap() else {
                    break;
                };
                let trial = Graph::open(&store, p).unwrap();
                assert_eq!(trial.parents().unwrap().len(), 1);
                assert_eq!(trial.parents().unwrap()[0], parent);
                let id = FIRST + 2 * (wave - 1);
                let op = trial.get(id).unwrap();
                let neg = match op.record.label {
                    "and" => 0,
                    "except" => 1,
                    _ => panic!("unexpected predicate"),
                };
                let adj = trial.get(id + 1).unwrap();
                let Some(Value::Int(weight)) = adj.record.get("weight") else {
                    panic!()
                };
                let deps = trial.row(id).unwrap();
                let a = deps.uses()[0].target;
                let b = deps.uses()[1].target;
                let promoted = !u(&state.record, "mode").is_multiple_of(3);
                assert_eq!(
                    trial
                        .row(PROPOSE)
                        .unwrap()
                        .uses()
                        .iter()
                        .any(|e| e.target == id),
                    promoted
                );
                assert_eq!(trial.row(SCORE).unwrap().uses()[0].target, id + 1);
                if p == tip {
                    picked = j;
                }
                println!("trial {} {j} {id} {a} {b} {neg} {weight}", wave - 1);
            }
            if picked == 99 {
                let old = Graph::open(&store, parent).unwrap();
                assert_eq!(
                    graph.row(SCORE).unwrap().uses()[0].target,
                    old.row(SCORE).unwrap().uses()[0].target
                );
            }
            println!(
                "step {} {picked} {}",
                wave - 1,
                tip.iter().map(|x| format!("{x:02x}")).collect::<String>()
            );
            tip = parent;
        }
        return;
    }
    if args[1] == "ablate" {
        let id: Id = args[5].parse().unwrap();
        let graph = Graph::open(&store, tip).unwrap();
        assert!(matches!(
            graph.get(id).unwrap().record.label,
            "and" | "except"
        ));
        let data = fs::read(&args[3]).unwrap();
        let original = execute(&store, tip, Some(&data), SCORE);
        let trial = commit(&store, &[tip], &[node(id, "disabled", &[])]).unwrap();
        let pin = trial.pin();
        trial.admit(&mut store).unwrap();
        let result = execute(&store, pin, Some(&data), SCORE);
        assert_eq!(repo.head("main").unwrap(), Some(tip));
        assert_eq!(execute(&store, tip, Some(&data), SCORE), original);
        fs::write(
            &args[4],
            result
                .iter()
                .flat_map(|v| v.to_le_bytes())
                .collect::<Vec<_>>(),
        )
        .unwrap();
        return;
    }
    if args[1] == "predict" {
        let data = fs::read(&args[3]).unwrap();
        let mut scores = vec![];
        loop {
            let s = execute(&store, tip, Some(&data), SCORE);
            scores.extend(s.iter().flat_map(|x| x.to_le_bytes()));
            let graph = Graph::open(&store, tip).unwrap();
            let Some(p) = graph.parents().unwrap().first().copied() else {
                break;
            };
            tip = p;
        }
        fs::write(&args[4], scores).unwrap();
        return;
    }
    assert_eq!(args[1], "step");
    for _ in 0..args[3].parse::<usize>().unwrap() {
        let graph = Graph::open(&store, tip).unwrap();
        let state = graph.get(STEP).unwrap();
        let wave = u(&state.record, "wave");
        let mode = u(&state.record, "mode"); // 0 flat, 1 promoted, 2 protected
        let curr = graph.row(SCORE).unwrap().uses()[0].target;
        let lib: Vec<_> = graph
            .row(PROPOSE)
            .unwrap()
            .uses()
            .iter()
            .map(|e| e.target)
            .collect();
        let options = execute(&store, tip, None, PROPOSE);
        let mut best = 0;
        let mut win = None;
        let (offers, rest) = options.as_chunks::<4>();
        assert!(rest.is_empty());
        for (j, offer) in offers.iter().enumerate() {
            let [a, b, t, w] = [
                lib[4 + offer[0] as usize],
                lib[4 + offer[1] as usize],
                offer[2] as Id,
                offer[3] as i64 as Id,
            ];
            let id = FIRST + 2 * wave;
            let mut deps = lib.clone();
            if !mode.is_multiple_of(3) {
                deps.push(id);
            }
            let edits = vec![
                step(wave + 1, mode),
                node(id, if t == 1 { "except" } else { "and" }, &[]),
                node(id + 1, "adjust", &[("weight", Value::Int(w as i64))]),
                row(id, &[a, b]),
                row(id + 1, &[curr, id]),
                row(SCORE, &[id + 1]),
                row(GATE, &[COUNT, LENGTH, curr, id + 1]),
                row(PROPOSE, &deps),
            ];
            let branch = format!("trial/{wave}/{j}");
            let c = commit(&store, &[tip], &edits).unwrap();
            let held = repo.head(&branch).unwrap();
            if held != Some(c.pin()) {
                if held.is_none() {
                    repo.branch(&branch, "main").unwrap();
                }
                repo.publish(&branch, &c, &[]).unwrap();
                c.admit(&mut store).unwrap();
            }
            let pin = repo.head(&branch).unwrap().unwrap();
            let grade = execute(&store, pin, None, GATE);
            println!(
                "offer {wave} {j} {id} {a} {b} {t} {} {} {} {}",
                w as i64, grade[0], grade[1], grade[2]
            );
            if grade[0] > best && (mode % 3 != 2 || grade[2] == 0) {
                best = grade[0];
                win = Some((edits, j));
            }
        }
        let (edits, j) = win.unwrap_or_else(|| (vec![step(wave + 1, mode)], 99));
        let c = commit(&store, &[tip], &edits).unwrap();
        let next = repo.publish("main", &c, &[]).unwrap();
        if j != 99 {
            assert_eq!(Some(next), repo.head(&format!("trial/{wave}/{j}")).unwrap());
        }
        if j == 99 {
            c.admit(&mut store).unwrap();
        }
        tip = next;
        println!(
            "step {wave} {j} {}",
            tip.iter().map(|x| format!("{x:02x}")).collect::<String>()
        );
    }
}
