//! Research on complete sets of related decisions. Training and exam stages
//! communicate only through frozen private snapshots and an exclusion list.
use super::*;
const ALL: [u64; 6] = [101, 102, 103, 1, 2, 3];
fn source(d: &Dirs, seed: u64) -> Dirs {
    if seed > 3 {
        Dirs {
            work: "work/repair".into(),
            out: "results/repair".into(),
        }
    } else {
        Dirs {
            work: d.work.clone(),
            out: d.out.clone(),
        }
    }
}
pub fn run(args: &[String]) {
    let d = Dirs {
        work: arg(args, "work", "work/capability".into()),
        out: arg(args, "out", "results/capability".into()),
    };
    fs::create_dir_all(&d.work).unwrap();
    fs::create_dir_all(&d.out).unwrap();
    let threads = arg(args, "threads", 9);
    let stage = arg(args, "stage", String::from("record"));
    match stage.as_str() {
        "package" => portable::package(&d),
        "play" => portable::play(&d, args),
        "graph" => {
            par::map(&ALL, threads, |_, &s| graph::run(&d, s));
        }
        "proofs" => exam::proofs(&d, threads, false),
        "more" => exam::proofs(&d, threads, true),
        "repeat" => exam::repeat(&d, threads),
        "matches" => exam::matches(&d, threads),
        "gate" => {
            par::map(&ALL, threads, |_, &seed| gate::run(&d, seed));
        }
        "fit" => {
            par::map(&ALL, threads, |_, &seed| fit::run(&d, seed));
        }
        "record" => {
            par::map(&ALL[3..], threads, |_, &seed| {
                train(&d, seed, "R", 500);
                let path = dir(&source(&d, seed), seed);
                assert_eq!(
                    read(&path, 100, "slow"),
                    read(&format!("work/consolidate/S4-{seed}-100"), 100, "slow")
                );
            });
        }
        _ => panic!("unknown capability stage"),
    }
}

mod exam;
mod fit;
mod gate;
mod graph;
mod portable;
pub mod route;
use super::super::super::Policy;
use std::cell::RefCell;
use std::collections::HashMap;
fn folder(d: &Dirs, s: u64) -> String {
    format!("{}/study-{s}", d.work)
}
fn pairs(d: &Dirs, s: u64) -> String {
    dir(&source(d, s), s)
}
fn memo(p: &Player) -> impl Fn(State) -> u8 + '_ {
    let cache = RefCell::new(HashMap::new());
    move |s| *cache.borrow_mut().entry(s).or_insert_with(|| pick(p, s))
}
#[derive(Clone)]
struct Set {
    root: State,
    states: Vec<State>,
    line: String,
}
fn locate_sets(
    panel: &[Anchor],
    teacher: &Player,
    student: &Player,
    wide: bool,
) -> (Vec<Set>, usize) {
    let old = memo(teacher);
    let now = memo(student);
    let mut failures = 0;
    let mut sets = vec![];
    for a in panel {
        let (status, _, line) = verify_with_limit(a.root, |_, s| now(s), 65536);
        if status != 'F' {
            continue;
        }
        failures += 1;
        let (depth, budget, calls) = if wide {
            (48, 100000, 65536)
        } else {
            (4, 128, 4096)
        };
        let (found, _) = locate::bounded(a.root, &old, &now, depth, budget, calls);
        if let Some(states) = found {
            assert!(!states.is_empty());
            assert_eq!(
                verify(a.root, |_, s| if states.contains(&s) {
                    old(s)
                } else {
                    now(s)
                })
                .0,
                'W'
            );
            sets.push(Set {
                root: a.root,
                states,
                line,
            });
        }
    }
    (sets, failures)
}
fn initial_repair(d: &Dirs, seed: u64, bank: &[Anchor]) -> Mind {
    let path = pairs(d, seed);
    let m = read(&path, 100, "slow");
    let old = direct(&read(&path, 0, "slow").policy);
    let current = direct(&m.policy);
    let roots: Vec<_> = bank
        .iter()
        .filter(|a| a.old && a.slot < 2)
        .filter_map(|a| locate::failure(a, &old, &current))
        .map(|f| f.own[f.first])
        .collect();
    let repaired = rehearsal(&m, &roots, seed);
    if seed > 3 {
        assert_eq!(repaired, read(&path, 100, "first"))
    }
    repaired
}
fn bank_for(path: &str, reference: &Player) -> Vec<Anchor> {
    let mut seen = HashSet::new();
    let mut result = vec![];
    for row in fs::read_to_string(format!("{path}/boards"))
        .unwrap()
        .lines()
        .take(12800)
    {
        let (x, y) = row.split_once(' ').unwrap();
        let root = State {
            mine: x.parse().unwrap(),
            theirs: y.parse().unwrap(),
        };
        if !seen.insert(canonical(root)) {
            continue;
        }
        let (z, n, _) = verify_with_limit(root, |_, s| pick(reference, s), 1024);
        if z == 'W' && n > 1 {
            result.push(Anchor {
                root,
                old: true,
                calls: n,
                slot: result.len() % 4,
            })
        }
    }
    result
}
pub mod specialise;
