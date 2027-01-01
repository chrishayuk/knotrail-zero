//! Every finished generation of a training history, and which wins each one can
//! guarantee without search. Reads a copy of the repository; trains nothing.
//! cargo run --release --example history -- COPY.sqlite EXAM.txt OUT
use knotrail_zero::game::{State, C4};
use knotrail_zero::knot::Evaluator;
use knotrail_zero::mind::Mind;
use knotrail_zero::policy::CompiledPolicy;
use knotrail_zero::strategy::verify_with_limit;
use std::collections::{BTreeMap, BTreeSet};
use std::{fs, path::Path};

fn at(line: &str) -> State {
    line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'))
}
pub fn choose(p: &CompiledPolicy, s: &State) -> u8 {
    let moves = C4.moves(s);
    let mut best = (moves.m[0], f64::NEG_INFINITY);
    for &m in moves.as_slice() {
        let score = p.raw(s, C4.landing(s, m));
        if score > best.1 {
            best = (m, score)
        }
    }
    best.0
}
fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let book = Evaluator::open(Path::new(&args[0])).unwrap();
    let mut last = None;
    let mut all: BTreeMap<u32, Mind> = BTreeMap::new();
    for r in book.history().unwrap() {
        let Some(p) = book.progress(r.commit).unwrap() else { continue };
        if p.generation == 0 {
            last = Some(p.part)
        }
        if Some(p.part) == last {
            all.insert(p.generation, book.mind(r.commit).unwrap());
        }
    }
    let out = Path::new(&args[2]);
    fs::create_dir_all(out).unwrap();
    for (g, m) in &all {
        fs::write(out.join(format!("gen-{g}.model")), m.to_text()).unwrap();
    }
    // Won positions of the exam, one of each.
    let roots: BTreeSet<String> = args[1]
        .split(',')
        .flat_map(|f| fs::read_to_string(f).unwrap().lines().skip(1).map(String::from).collect::<Vec<_>>())
        .filter_map(|l| {
            let w: Vec<&str> = l.split_whitespace().collect();
            (w.get(1) == Some(&"1")).then(|| w[0].to_string())
        })
        .collect();
    let mut text = String::new();
    let ready: Vec<_> = all.values().map(|m| m.policy.compile(&C4)).collect();
    for r in &roots {
        let s = at(r);
        let row: String = ready
            .iter()
            .map(|p| verify_with_limit(s, |_, s| choose(p, &s), 200_000).0)
            .collect();
        text += &format!("{r} {row}\n");
    }
    fs::write(out.join("guarantees.txt"), text).unwrap();
    println!("{} generations, {} roots", all.len(), roots.len());
}
