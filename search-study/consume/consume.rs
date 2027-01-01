//! Stored feature acquisition, private qualification, and deployment.
use super::*;
use crate::observer::{count, probe, Historical};
const MOV: Id = 501;
const SIZES: Id = 502;
const PRIOR: Id = 503;
const TARGET: Id = 504;
const TABLE: Id = 505;
const HISTORY: Id = 506;
const MASK: Id = 507;
const SITES: Id = 508;
const CURRENT: Id = 509;
const ASK: Id = 510;
const TEST: Id = 511;
const MODE: Id = 512;
const BOUND: Id = 513;
const TICK: Id = 514;
const FIX: f64 = 1_000_000.;
const MODES: [&str; 6] = ["ordinary", "repeat", "review", "witness", "promote", "sham"];
fn words(data: &[i32]) -> impl Iterator<Item = u64> + '_ {
    data.as_chunks::<8>()
        .0
        .iter()
        .map(|v| u64::from_le_bytes(v.map(|x| x as u8)))
}
fn floats(data: &[i32]) -> impl Iterator<Item = f64> + '_ {
    data.iter().map(|&w| w as f64 / FIX)
}
fn integer(r: &Record<'_>, key: &str) -> i32 {
    if let Some(Value::Int(v)) = r.get(key) {
        v.try_into().unwrap()
    } else {
        panic!("missing signed property")
    }
}
fn derivative(scores: &[f64], target: &[i32], sizes: &[i32]) -> (Vec<f32>, f64) {
    let mut v = Vec::with_capacity(scores.len());
    let mut start = 0;
    let mut loss = 0.;
    for &size in sizes {
        let end = start + size as usize;
        let max = scores[start..end]
            .iter()
            .copied()
            .fold(f64::NEG_INFINITY, f64::max);
        let total = target[start..end].iter().sum::<i32>() as f64;
        let z = scores[start..end]
            .iter()
            .map(|x| (x - max).exp())
            .sum::<f64>();
        for j in start..end {
            let logit = scores[j] - max;
            let q = f64::from(target[j]) / total;
            v.push((q - logit.exp() / z) as f32);
            loss += q * (z.ln() - logit);
        }
        start = end;
    }
    (v, loss / sizes.len() as f64)
}
#[derive(Clone, Copy)]
struct Term {
    left: usize,
    right: usize,
    gate: i32,
}
fn emit(x: &[&V]) -> V {
    let split = x[5][0] as usize;
    let sizes = &x[1][..split];
    let n = sizes.iter().sum::<i32>() as usize;
    let m = x[4][0];
    let wave = x[6][0] as usize;
    let mut logits: Vec<_> = floats(&x[2][..n]).collect();
    let y = &x[3][..n];
    let mut terms = vec![];
    for i in 0..48 {
        terms.push(Term {
            left: i,
            right: i,
            gate: -1,
        });
        for j in (i / 6 + 1) * 6..48 {
            terms.push(Term {
                left: i,
                right: j,
                gate: -1,
            });
        }
    }
    assert_eq!(terms.len(), 1056);
    let base = terms.len();
    // Both extended libraries get the same number of additional gates. The
    // sham gates are fixed single predicates, independent of acquired terms.
    if m >= 4 && x.len() > 7 {
        for i in 0..256 {
            let mut t = terms[(i * 199 + wave * 137) % base];
            t.gate = if m == 4 {
                ((i * 17 + wave) % (x.len() - 7)) as i32
            } else {
                -2 - ((i * 17 + wave) % 48) as i32
            };
            terms.push(t);
        }
    }
    let observed = &x[0][..12 * n];
    let mut bank = Vec::with_capacity(terms.len());
    let mut curv = vec![];
    let uniform: Vec<_> = sizes
        .iter()
        .flat_map(|&d| std::iter::repeat_n(1. / d as f32, d as usize))
        .collect();
    for term in &terms {
        let mut z = Vec::with_capacity(n);
        for (j, row) in observed.as_chunks::<12>().0.iter().enumerate() {
            let active = match term.gate {
                -1 => true,
                g if g < 0 => {
                    let c = (-2 - g) as usize;
                    count(row, c, c) > 0
                }
                g => x[g as usize + 7][j] > 0,
            };
            z.push(if active {
                count(row, term.left, term.right) as u8
            } else {
                0
            });
        }
        let energy = z
            .iter()
            .zip(&uniform)
            .map(|(&v, &p)| p * f32::from(v).powi(2))
            .sum::<f32>()
            + 192.;
        curv.push(energy);
        bank.push(z);
    }
    let mut v = vec![terms.len() as i32];
    for _ in 0..8 {
        let (grad, _) = derivative(&logits, y, sizes);
        let mut best = (-1f32, 0, 0.);
        for (j, z) in bank.iter().enumerate() {
            let slope = z
                .iter()
                .zip(&grad)
                .map(|(&a, &b)| f32::from(a) * b)
                .sum::<f32>();
            let merit = slope * slope / curv[j];
            if merit > best.0 {
                best = (merit, j, slope);
            }
        }
        let j = best.1;
        let w = (0.85 * best.2 / curv[j]).clamp(-0.125, 0.125);
        let fixed = (f64::from(w) * FIX).round() as i32;
        let t = terms[j];
        v.extend([t.left as i32, t.right as i32, t.gate, fixed]);
        for (s, &a) in logits.iter_mut().zip(&bank[j]) {
            *s += fixed as f64 * f64::from(a) / FIX;
        }
    }
    v
}
fn grade(x: &[&V]) -> V {
    let bound = x[3][0] as usize;
    let start = x[1][..bound].iter().sum::<i32>() as usize;
    let (_, loss) = derivative(
        &floats(&x[0][start..]).collect::<Vec<_>>(),
        &x[2][start..],
        &x[1][bound..],
    );
    ((loss * 1e12).round() as i64)
        .to_le_bytes()
        .map(i32::from)
        .to_vec()
}
pub fn run(rec: &Record<'_>, x: &[&V]) -> Result<V, String> {
    Ok(match rec.label {
        "quiet" => vec![],
        "directions" => mine(x),
        "closure" => close(x),
        "withheld" => validate(x),
        "constant" => vec![u(rec, "value") as i32],
        "unpack" => x[0]
            .as_chunks::<4>()
            .0
            .iter()
            .map(|q| i32::from_le_bytes(q.map(|v| v as u8)))
            .collect(),
        "prior_witness" => {
            let model = Historical::read(&x[2].iter().map(|&n| n as u8).collect::<Vec<_>>());
            words(x[0])
                .zip(words(x[1]))
                .flat_map(|(a, b)| model.predict(a, b).to_le_bytes().map(i32::from))
                .collect()
        }
        "probes" => {
            let mut out = Vec::with_capacity(x[4].len() * 12);
            let mut i = 0;
            for (((a, b), m), &n) in words(x[0]).zip(words(x[1])).zip(words(x[2])).zip(x[3]) {
                for &p in &x[4][i..i + n as usize] {
                    out.extend(probe(p as usize, a, b, m, x[5][0] == 0));
                }
                i += n as usize;
            }
            assert_eq!(i, x[4].len());
            out
        }
        "consumer" => {
            let (a, b) = (u(rec, "left") as usize, u(rec, "right") as usize);
            let gate = integer(rec, "gate");
            x[0].as_chunks::<12>()
                .0
                .iter()
                .enumerate()
                .map(|(i, r)| {
                    let active = match gate {
                        -1 => true,
                        g if g < 0 => {
                            let c = (-2 - g) as usize;
                            count(r, c, c) > 0
                        }
                        _ => x[1][i] > 0,
                    };
                    if active {
                        count(r, a, b)
                    } else {
                        0
                    }
                })
                .collect()
        }
        "add_term" => {
            let w = integer(rec, "weight");
            x[0].iter().zip(x[1]).map(|(a, b)| a + b * w).collect()
        }
        "invent" => emit(x),
        "validate" => grade(x),
        _ => return Err(format!("unknown operation {}", rec.label)),
    })
}
fn constant(id: Id, v: Id) -> Edit {
    node(id, "constant", &[("value", Value::Uint(v))])
}
fn sections(data: &[u8]) -> Vec<&[u8]> {
    let mut out = vec![];
    let mut pos = 0;
    while pos < data.len() {
        let n = u32::from_le_bytes(data[pos..pos + 4].try_into().unwrap()) as usize;
        pos += 4;
        out.push(&data[pos..pos + n]);
        pos += n;
    }
    out
}
fn install(repo: &mut Repository, store: &mut Store<'_>, data: &[u8]) {
    let v = sections(data);
    assert_eq!(v.len(), 8);
    let tip = repo.head("main").unwrap().unwrap();
    let mut edits = vec![
        node(PROPOSE, "quiet", &[]),
        node(GATE, "quiet", &[]),
        constant(BOUND, u32::from_le_bytes(v[7].try_into().unwrap()) as Id),
        node(PRIOR, "unpack", &[]),
        row(PRIOR, &[530]),
        node(TARGET, "unpack", &[]),
        row(TARGET, &[531]),
        node(HISTORY, "prior_witness", &[]),
        row(HISTORY, &[1, 2, TABLE]),
    ];
    let mut idx = 600;
    for (&id, bytes) in [1, 2, MOV, SIZES, 530, 531, TABLE].iter().zip(&v) {
        let mut dep = vec![];
        for chunk in bytes.chunks(60000) {
            edits.push(node(idx, "column", &[("examples", Value::Bytes(chunk))]));
            dep.push(idx);
            idx += 1;
        }
        edits.extend([node(id, "bundle", &[]), row(id, &dep)]);
    }
    // The original graph remains available on main. Build separate consumers
    // of the learned head or of the second learned operation unrolled eight times.
    let original = Graph::open(store, tip).unwrap();
    let rec = original.get(301).unwrap();
    let (a, b) = (u(&rec.record, "a"), u(&rec.record, "b"));
    let mut prior = 301;
    for id in 402..408 {
        edits.extend([
            node(
                id,
                "derive",
                &[("a", Value::Uint(a)), ("b", Value::Uint(b))],
            ),
            row(id, &[1, 2, prior, prior]),
        ]);
        prior = id;
    }
    let c = commit(store, &[tip], &edits).unwrap();
    repo.branch("curriculum", "main").unwrap();
    let base = repo.publish("curriculum", &c, &[]).unwrap();
    c.admit(store).unwrap();
    for (mode, name) in MODES.iter().enumerate() {
        let observer = match mode {
            0 => 4,
            1 => 407,
            3 => HISTORY,
            _ => 307,
        };
        let mut setup = vec![constant(MODE, mode as Id), constant(TICK, 0)];
        for (id, label, deps) in [
            (MASK, "result", vec![observer]),
            (SITES, "probes", vec![1, 2, MASK, SIZES, MOV, MODE]),
            (CURRENT, "result", vec![PRIOR]),
            (
                ASK,
                "invent",
                vec![SITES, SIZES, CURRENT, TARGET, MODE, BOUND, TICK],
            ),
            (TEST, "validate", vec![CURRENT, SIZES, TARGET, BOUND]),
        ] {
            setup.extend([node(id, label, &[]), row(id, &deps)]);
        }
        let c = commit(store, &[base], &setup).unwrap();
        repo.branch(name, "curriculum").unwrap();
        repo.publish(name, &c, &[]).unwrap();
        c.admit(store).unwrap();
    }
}
fn evaluate(store: &Store<'_>, tip: Pin, want: &[Id], plus: Vec<(Id, V)>) -> Vec<V> {
    let graph = Graph::open(store, tip).unwrap();
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    let mut obs = plus;
    if !want.contains(&ASK) {
        obs.push((ASK, vec![]));
    }
    if !want.contains(&TEST) {
        obs.push((TEST, vec![]));
    }
    session.observe(&graph, obs).unwrap();
    want.iter()
        .map(|&id| session.value(0, id).unwrap().clone())
        .collect()
}
fn code(t: Pin) -> String {
    t.iter().map(|x| format!("{x:02x}")).collect()
}
fn train(repo: &mut Repository, store: &mut Store<'_>, name: &str, steps: usize) {
    let mut tip = repo.head(name).unwrap().unwrap();
    for _ in 0..steps {
        let g = Graph::open(store, tip).unwrap();
        let t = u(&g.get(TICK).unwrap().record, "value");
        let inputs: Vec<_> = g
            .row(ASK)
            .unwrap()
            .uses()
            .iter()
            .map(|e| e.target)
            .collect();
        let parent = g.row(CURRENT).unwrap().uses()[0].target;
        let [proposal, loss] = evaluate(store, tip, &[ASK, TEST], vec![])
            .try_into()
            .unwrap();
        let mut best = words(&loss).next().unwrap();
        println!("parent {name} {t} {} {best}", proposal[0]);
        let mut selected = None;
        for (j, rate) in [2, 1, 3].iter().enumerate() {
            let mut edits = vec![constant(TICK, t + 1)];
            let mut score = parent;
            let mut lib = inputs.clone();
            for (i, &[a, b, gate, weight]) in proposal[1..].as_chunks::<4>().0.iter().enumerate() {
                let id = 1000 + t * 20 + 2 * i as Id;
                let mut deps = vec![SITES];
                if gate >= 0 {
                    deps.push(inputs[7 + gate as usize]);
                }
                edits.extend([
                    node(
                        id,
                        "consumer",
                        &[
                            ("left", Value::Uint(a as Id)),
                            ("right", Value::Uint(b as Id)),
                            ("gate", Value::Int(gate as i64)),
                        ],
                    ),
                    row(id, &deps),
                    node(
                        id + 1,
                        "add_term",
                        &[("weight", Value::Int((weight * rate / 2) as i64))],
                    ),
                    row(id + 1, &[score, id]),
                ]);
                lib.push(id);
                score = id + 1;
            }
            edits.extend([row(CURRENT, &[score]), row(ASK, &lib)]);
            let c = commit(store, &[tip], &edits).unwrap();
            let trial = format!("private/{name}/{t}/{j}");
            match repo.head(&trial).unwrap() {
                Some(p) if p == c.pin() => (),
                old => {
                    if old.is_none() {
                        repo.branch(&trial, name).unwrap();
                    }
                    repo.publish(&trial, &c, &[]).unwrap();
                    c.admit(store).unwrap();
                }
            }
            let p = repo.head(&trial).unwrap().unwrap();
            let v = words(&evaluate(store, p, &[TEST], vec![])[0])
                .next()
                .unwrap();
            println!("candidate {name} {t} {j} {v} {}", code(p));
            if v < best {
                best = v;
                selected = Some((edits, j, p));
            }
        }
        let (edits, j, check) = selected.unwrap_or_else(|| (vec![constant(TICK, t + 1)], 99, tip));
        let c = commit(store, &[tip], &edits).unwrap();
        tip = repo.publish(name, &c, &[]).unwrap();
        if j == 99 {
            c.admit(store).unwrap();
        } else {
            assert_eq!(tip, check)
        }
        println!("commit {name} {t} {j} {best} {}", code(tip));
    }
}
fn describe(store: &Store<'_>, tip: Pin) {
    let g = Graph::open(store, tip).unwrap();
    let h = g.row(ASK).unwrap();
    for edge in h.uses().iter().skip(7) {
        let id = edge.target;
        let f = g.get(id).unwrap();
        let w = g.get(id + 1).unwrap();
        let deps = g.row(id).unwrap();
        println!(
            "{} {} {} {} {} {}",
            id,
            u(&f.record, "left"),
            u(&f.record, "right"),
            integer(&f.record, "gate"),
            deps.uses().get(1).map_or(0, |e| e.target),
            integer(&w.record, "weight")
        );
    }
}
fn infer(store: &Store<'_>, tip: Pin, path: &Path, output: &Path, ablation: &str) {
    let data = fs::read(path).unwrap();
    let v = sections(&data);
    let mut obs: Vec<_> = [1, 2, MOV, SIZES, 530]
        .iter()
        .zip(&v)
        .map(|(&id, bytes)| (id, bytes.iter().copied().map(i32::from).collect()))
        .collect();
    obs.push((531, vec![]));
    if ablation == "clear" {
        obs.push((MASK, vec![0; v[0].len()]));
    }
    let mut wanted = if ablation == "induced" {
        vec![CURRENT, MASK]
    } else {
        vec![CURRENT, 307, 407, HISTORY]
    };
    if ablation == "trace" {
        let g = Graph::open(store, tip).unwrap();
        wanted.extend(g.row(ASK).unwrap().uses().iter().skip(7).map(|e| e.target));
    }
    let heads = evaluate(store, tip, &wanted, obs);
    let mut raw = vec![];
    raw.extend(heads[0].iter().flat_map(|v| v.to_le_bytes()));
    for values in heads.iter().skip(1) {
        raw.extend(values.iter().map(|&x| x as u8));
    }
    fs::write(output, raw).unwrap();
}
include!("research.rs");
include!("induction.rs");
include!("slice.rs");
pub fn driver(args: &[String]) {
    if args[1] == "use-transfer" {
        create(Path::new(&args[2]), &fs::read(&args[3]).unwrap());
        return;
    }
    let mut repo = Repository::open(Path::new(&args[2]), Durability::System).unwrap();
    let mut store = repo.load(Verify::Now).unwrap();
    match args[1].as_str() {
        "use-survey" => survey(&mut repo, &mut store, &fs::read(&args[3]).unwrap()),
        "use-fold" => fold(&mut repo, &mut store),
        "use-init" => install(&mut repo, &mut store, &fs::read(&args[3]).unwrap()),
        "use-step" => train(&mut repo, &mut store, &args[3], args[4].parse().unwrap()),
        op => {
            let mut tip = repo.head(&args[3]).unwrap().unwrap();
            match op {
                "use-menu" => {
                    let mode: Id = match args[4].as_str() {
                        "library" => 4,
                        "atomic" => 5,
                        _ => panic!("unknown proposal library"),
                    };
                    let g = Graph::open(&store, tip).unwrap();
                    assert_eq!(u(&g.get(MODE).unwrap().record, "value"), 2);
                    assert!(g.row(ASK).unwrap().uses().len() > 7);
                    let before = evaluate(&store, tip, &[CURRENT, TEST], vec![]);
                    let c = commit(&store, &[tip], &[constant(MODE, mode)]).unwrap();
                    let q = repo.publish(&args[3], &c, &[]).unwrap();
                    c.admit(&mut store).unwrap();
                    assert_eq!(before, evaluate(&store, q, &[CURRENT, TEST], vec![]));
                    println!("menu {} {} {}", mode, code(tip), code(q));
                }
                "use-slice" => extract(&store, tip, Path::new(&args[4])),
                "use-refresh" => refresh(
                    &mut repo,
                    &mut store,
                    &args[3],
                    &fs::read(&args[4]).unwrap(),
                ),
                "use-show" => describe(&store, tip),
                "use-cross" => replay_survey(&store, tip, Path::new(&args[4]), Path::new(&args[5])),
                "use-predict" => foreign(&store, tip, Path::new(&args[4]), Path::new(&args[5])),
                "use-test" => {
                    let mut edits = vec![];
                    if args[6] == "drop" {
                        edits.push(node(305, "skip", &[]))
                    }
                    if let Some(label) = args[6].strip_prefix("omit-") {
                        let id = label.parse::<Id>().unwrap();
                        assert!((300..308).contains(&id));
                        edits.push(node(id, "skip", &[]));
                    }
                    if let Some(label) = args[6].strip_prefix("mute-") {
                        let id = label.parse::<Id>().unwrap();
                        let g = Graph::open(&store, tip).unwrap();
                        let r = g.get(id).unwrap();
                        assert_eq!(r.record.label, "consumer");
                        let gate = integer(&r.record, "gate");
                        // Contradictory observations at one site never co-occur.
                        edits.push(node(
                            id,
                            "consumer",
                            &[
                                ("left", Value::Uint(0)),
                                ("right", Value::Uint(1)),
                                ("gate", Value::Int(gate.into())),
                            ],
                        ));
                    }
                    if !edits.is_empty() {
                        let c = commit(&store, &[tip], &edits).unwrap();
                        tip = c.pin();
                        c.admit(&mut store).unwrap();
                    }
                    infer(
                        &store,
                        tip,
                        Path::new(&args[4]),
                        Path::new(&args[5]),
                        &args[6],
                    );
                }
                _ => panic!("unsupported command"),
            }
        }
    }
}
