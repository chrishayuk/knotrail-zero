//! Selection only. Keep the historical policies immutable and expose
//! the selector to training evidence separately from external evaluation.
use super::*;
mod model;
use model::*;
mod evaluate;
mod learn;
use knotrail_zero::tactics::{tasks_from, Level};
fn prior() -> Dirs {
    Dirs {
        work: "work/specialise".into(),
        out: "results/specialise".into(),
    }
}
struct Bank {
    ps: Vec<Policy>,
    dict: Arc<Dictionary>,
    // The weights of all specialists side by side, one row per template.
    weights: Vec<[f64; NONE]>,
    old: Selector,
    now: Selector,
}
fn bank(seed: u64) -> Bank {
    let (ps, now) = load(&prior(), seed, 500, "teacher");
    let (early, old) = load(&prior(), seed, 100, "teacher");
    assert_eq!(ps.len(), 5);
    assert_eq!(early, ps[..2]);
    Bank::new(ps, old, now)
}
fn draw(blocked: &mut HashSet<State>, key: u64, threads: usize) -> Vec<State> {
    let roots: Vec<_> = tasks_from(&C4, key, 1100, crate::direct::LIMIT, threads)
        .into_iter()
        .filter(|t| t.level == Level::Force && blocked.insert(canonical(t.s)))
        .map(|t| t.s)
        .take(600)
        .collect();
    assert_eq!(roots.len(), 600);
    roots
}
fn original(threads: usize) -> (HashSet<State>, Vec<State>) {
    let mut seen = sealed::exclusions(&prior(), threads);
    let key = fs::read_to_string("results/specialise/stream.txt")
        .unwrap()
        .trim()
        .parse()
        .unwrap();
    let roots = draw(&mut seen, key, threads);
    (seen, roots)
}
fn backoff(node: &Selector, old: &Selector, how: &str) -> Selector {
    match node {
        Selector::Expert(i) if (*i >= 2) != (how == "new_only") => match how {
            "zero" => Selector::Expert(0),
            "one" => Selector::Expert(1),
            _ => old.clone(),
        },
        Selector::Expert(_) => node.clone(),
        Selector::Split(i, a, b) => Selector::Split(
            *i,
            Box::new(backoff(a, old, how)),
            Box::new(backoff(b, old, how)),
        ),
        _ => panic!("expected an explicit expert tree"),
    }
}
fn swap(d: &Dirs, threads: usize) {
    let (_, roots) = original(threads);
    let mut out = log(d, "swap", "seed method total retained lost acquired");
    let mut why = log(d, "loss", "seed first_change_ply was now fallback new_only");
    for s in ALL {
        let b = bank(s);
        let prior = Dictionary::new(&C4, &b.ps[..2]);
        let mut table = HashMap::new();
        let mut traces = Vec::new();
        for id in [
            "start", "expanded", "current", "fallback", "new_only", "zero", "one",
        ] {
            let selector = match id {
                "start" | "expanded" => b.old.clone(),
                "current" => b.now.clone(),
                _ => backoff(&b.now, &b.old, id),
            };
            let dict = if id == "start" { &prior } else { &b.dict };
            let result = par::map(&roots, threads, |_, &r| {
                let (z, _, w) = verify(r, |_, x| {
                    dict.choose(&C4, &x, selector.select(dict, &C4, &x))
                });
                assert_ne!(z, '?');
                (z == 'W', w)
            });
            if id == "current" {
                traces = result.iter().map(|r| r.1.clone()).collect();
            }
            table.insert(id, result.into_iter().map(|r| r.0).collect::<Vec<_>>());
            let wins = &table[id];
            let total = wins.iter().filter(|&&v| v).count();
            let old = &table["start"];
            let kept = (0..600).filter(|&i| old[i] && wins[i]).count();
            let lost = old.iter().filter(|&&x| x).count() - kept;
            writeln!(out, "{s} {id} {total} {kept} {lost} {}", total - kept).unwrap();
        }
        assert_eq!(table["start"], table["expanded"]);
        for (i, &r) in roots.iter().enumerate() {
            if !table["start"][i] || table["current"][i] {
                continue;
            }
            let mut state = r;
            let mut found = false;
            for (j, c) in traces[i].bytes().enumerate() {
                if j % 2 == 0 {
                    let was = b.old.select(&b.dict, &C4, &state);
                    let new = b.now.select(&b.dict, &C4, &state);
                    if b.dict.choose(&C4, &state, was) != c - b'1' {
                        writeln!(
                            why,
                            "{s} {j} {was} {new} {} {}",
                            u8::from(table["fallback"][i]),
                            u8::from(table["new_only"][i])
                        )
                        .unwrap();
                        found = true;
                        break;
                    }
                }
                state = C4.play(&state, c - b'1');
            }
            assert!(found)
        }
    }
}
pub fn run(args: &[String]) {
    let stage = arg(args, "stage", String::from("swap"));
    let id = if stage.starts_with("early-") {
        "early-exit"
    } else if stage.starts_with("continue-") {
        "continue"
    } else if stage.starts_with("general-") {
        "generalise"
    } else {
        "select"
    };
    let d = Dirs {
        work: arg(args, "work", format!("work/{id}")),
        out: arg(args, "out", format!("results/{id}")),
    };
    fs::create_dir_all(&d.work).unwrap();
    fs::create_dir_all(&d.out).unwrap();
    let threads = arg(args, "threads", 8);
    match stage.as_str() {
        "general-train" => learn::extend(&d, threads),
        s if ["general-", "continue-", "early-"]
            .iter()
            .any(|p| s.starts_with(p)) =>
        {
            evaluate::general::run(&d, threads, s, args)
        }
        "swap" => swap(&d, threads),
        "matches" => evaluate::matches(&d, threads),
        "play" => evaluate::play(&d, args),
        "qualify" => evaluate::qualify(&d, threads, arg(args, "key", 0u64)),
        "train" => learn::run(&d, threads),
        _ => panic!("unknown SELECT stage"),
    }
}
