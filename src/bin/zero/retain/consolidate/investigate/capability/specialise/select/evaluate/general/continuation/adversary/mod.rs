//! Challenger experiments. No examination input in the trainer.
use super::*;
mod achievable;
mod diagnose;
fn prior_run() -> Dirs {
    Dirs {
        out: "results/continue".into(),
        work: "work/continue".into(),
    }
}
fn old_boards(file: &str) -> impl Iterator<Item = State> {
    let mut v = Vec::new();
    for line in fs::read_to_string(file).unwrap().lines() {
        let (m, t) = line.split_once(' ').unwrap();
        v.push(canonical(State {
            mine: m.parse().unwrap(),
            theirs: t.parse().unwrap(),
        }))
    }
    v.into_iter()
}
fn exclusion() -> HashSet<State> {
    let p = prior_run();
    let data = fs::read(format!("{}/exclude", p.work)).unwrap();
    assert!(data.len().is_multiple_of(16) && !data.is_empty());
    let mut seen: HashSet<_> = data
        .as_chunks::<16>()
        .0
        .iter()
        .map(|b| State {
            mine: u64::from_le_bytes(b[..8].try_into().unwrap()),
            theirs: u64::from_le_bytes(b[8..].try_into().unwrap()),
        })
        .collect();
    for s in ALL {
        for id in ARMS {
            seen.extend(old_boards(&format!("{}/{id}-{s}", p.work)))
        }
    }
    seen
}
pub(super) fn run(threads: usize, stage: &str, args: &[String]) {
    if let Some(action) = stage.strip_prefix("continue-adv-cap-") {
        return achievable::run(threads, action, args);
    }
    let d = Dirs {
        out: arg(args, "results", String::from("results/adversary")),
        work: arg(args, "scratch", String::from("work/adversary")),
    };
    fs::create_dir_all(&d.out).unwrap();
    fs::create_dir_all(&d.work).unwrap();
    match stage {
        "continue-adv-diagnose" => diagnose::run(&d, threads),
        "continue-adv-detail" => diagnose::replay(&d, threads),
        "continue-adv-train" => train::all(&d, threads),
        "continue-adv-pilot" => pilot::run(&d, threads),
        "continue-adv-sealed" => exam::run(&d, threads),
        _ => panic!("unknown adversary stage"),
    }
}
mod train;
const METHODS: [&str; 7] = [
    "uniform",
    "cover",
    "history",
    "challenger",
    "worst",
    "replay",
    "value",
];
mod exam;
mod pilot;
