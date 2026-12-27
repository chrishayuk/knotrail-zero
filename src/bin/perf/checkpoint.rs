//! ZERO-PERF-003: saving a search that goes on.
use knotrail::ordered2::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::game::{State, C4};
use knotrail_zero::knot::{load_search, say, search_edits};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::rng::Rng;
use std::time::Instant;

pub fn checkpoint(sims: u32, saves: usize) {
    println!("| way | verify | save | positions | new | rewritten the same | edits | open ms | make edits ms | commit ms | publish ms | wall ms | file MB | read back |");
    println!("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|");
    for (way, verify) in [
        ("everything", Verify::OnRead),
        ("everything", Verify::Now),
        ("changed", Verify::OnRead),
        ("changed", Verify::Now),
        ("everything, new file", Verify::OnRead),
    ] {
        let dir = std::env::temp_dir().join(format!("zero-perf-c-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let mut file = dir.join("s.knot");
        let mut search = Search::new(
            C4,
            C4.start(),
            Leaf::Rollout,
            Config::new(sims),
            Rng::new(1),
        );
        let mut last: Option<knotrail_zero::dump::SearchDump> = None;
        for save in 1..=saves {
            for _ in 0..sims {
                search.simulate();
            }
            let dump = search.dump();
            if way.ends_with("new file") {
                file = dir.join(format!("s{save}.knot"));
                last = None;
            }
            let had = last.as_ref().map_or(0, |d| d.nodes.len());
            // Numbers are given in order and kept, so a position keeps its number.
            // A use also changes when the position after its move becomes stored.
            let new: std::collections::HashSet<(u64, u64)> = dump.nodes[had..]
                .iter()
                .map(|n| (n.mine, n.theirs))
                .collect();
            let same: Vec<bool> = (0..dump.nodes.len())
                .map(|i| {
                    let n = &dump.nodes[i];
                    let s = State {
                        mine: n.mine,
                        theirs: n.theirs,
                    };
                    let gained = |e: &knotrail_zero::dump::DumpEdge| {
                        let c = C4.play(&s, e.mv);
                        new.contains(&(c.mine, c.theirs))
                    };
                    last.as_ref()
                        .and_then(|d| d.nodes.get(i))
                        .is_some_and(|o| o == n)
                        && !n.edges.iter().any(gained)
                })
                .collect();
            let wall = Instant::now();
            let mut repository = match file.exists() {
                true => Repository::open(&file, Durability::System),
                false => Repository::create(&file, Durability::System),
            }
            .unwrap();
            let mut store = repository.load(verify).unwrap();
            let opened = wall.elapsed().as_secs_f64();
            let tip = repository.head("main").unwrap();
            let a = cpu();
            let mut edits = search_edits(&dump, had as u64).unwrap();
            if way == "changed" {
                edits.retain(|e| match e {
                    Edit::PutNode(id, _) | Edit::SetRow(id, _) if *id >= 2 => {
                        !same.get(*id as usize - 2).copied().unwrap_or(false)
                    }
                    _ => true,
                });
            }
            let b = cpu();
            let count = edits.len();
            let next = commit(&store, tip.as_slice(), &edits).map_err(say).unwrap();
            let c = cpu();
            let pause = Instant::now();
            if way == "changed" {
                // The commits differ, since a commit covers its edits. The graphs must not.
                let all = commit(
                    &store,
                    tip.as_slice(),
                    &search_edits(&dump, had as u64).unwrap(),
                )
                .unwrap();
                let all = all.admit(&mut store).unwrap();
                let some = commit(&store, tip.as_slice(), &edits)
                    .unwrap()
                    .admit(&mut store)
                    .unwrap();
                let state = |pin| Graph::open(&store, pin).unwrap().state();
                assert!(
                    state(all) == state(some),
                    "leaving out what is the same gives another graph"
                );
            }
            let pause = pause.elapsed().as_secs_f64();
            let c2 = cpu();
            repository.publish("main", &next, &[]).unwrap();
            let d = cpu();
            let wall = wall.elapsed().as_secs_f64() - pause;
            drop(store);
            drop(repository);
            let back = load_search(&file, "main").unwrap() == dump;
            assert!(back, "the search read back differs");
            println!(
                "| {way} | {verify:?} | {save} | {} | {} | {} | {count} | {:.0} | {:.0} | {:.0} | {:.0} | {:.0} | {:.1} | equal |",
                dump.nodes.len(), dump.nodes.len() - had, same.iter().filter(|s| **s).count(), 1e3 * opened, 1e3 * (b - a), 1e3 * (c - b), 1e3 * (d - c2), 1e3 * wall, std::fs::metadata(&file).unwrap().len() as f64 / 1e6
            );
            last = Some(dump);
        }
        let _ = std::fs::remove_dir_all(&dir);
    }
}
