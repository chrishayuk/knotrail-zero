//! Link against the restored release's ordered2 implementation. The
//! caller supplies an expendable copy including its own WAL and SHM.
use knotrail::ordered2::{audit, verify_history, Durability, Graph, Repository, Verify};
use std::collections::HashSet;
use std::path::Path;

fn main() {
    let file = std::env::args().nth(1).unwrap();
    let mode = std::env::args().nth(2).unwrap();
    let deep = mode == "deep" || mode == "replay";
    let replay = mode == "replay";
    assert!(deep || mode == "quick");
    let repo = Repository::open(Path::new(&file), Durability::System).unwrap();
    let db = repo.load(Verify::Now).unwrap();
    let branches = repo.branches().unwrap();
    assert!(!branches.is_empty());
    let tips: HashSet<_> = branches.iter().map(|(_, tip)| *tip).collect();
    let mut queue: Vec<_> = tips.iter().copied().collect();
    let mut seen = HashSet::new();
    while let Some(commit) = queue.pop() {
        if seen.insert(commit) {
            let graph = Graph::open(&db, commit).unwrap();
            queue.extend(graph.parents().unwrap());
            if (deep && !replay && tips.len() > 1) || (!deep && tips.contains(&commit)) {
                audit(&db, commit).unwrap();
            }
        }
    }
    if deep && (replay || tips.len() == 1) {
        for tip in &tips {
            verify_history(&db, *tip, 1_000_000).unwrap();
        }
    }
    println!(
        "{} {} {} {}",
        repo.packs().unwrap().len(),
        branches.len(),
        tips.len(),
        seen.len()
    );
}
