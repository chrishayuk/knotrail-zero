//! What the bytes of a save are, and how many of them were needed.
use knotrail::ordered2::*;
use knotrail_zero::game::C4;
use knotrail_zero::knot::search_edits;
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::rng::Rng;

/// What a save consists of, by reading the segment that a commit makes.
pub fn storage(sims: u32, saves: usize) {
    println!("| save | positions | new | changed | directory KB | edits KB | chunks KB | other KB | chunks | all KB | the same graph alone, chunks KB |");
    println!("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|");
    let mut search = Search::new(
        C4,
        C4.start(),
        Leaf::Rollout,
        Config::new(sims),
        Rng::new(1),
    );
    let mut store = Store::new();
    let mut tip = None;
    let mut last: Vec<knotrail_zero::dump::DumpNode> = vec![];
    let parts = |segment: &[u8]| {
        let word = |at: usize| u64::from_le_bytes(segment[at..at + 8].try_into().unwrap()) as usize;
        let count = word(8);
        let mut kb = std::collections::BTreeMap::new();
        for i in 0..count {
            let entry = 32 + 48 * i;
            let (offset, len) = (word(entry + 32), word(entry + 40));
            assert_eq!(&segment[offset..offset + 4], b"KTR2");
            let sum = kb.entry(segment[offset + 4]).or_insert((0usize, 0usize));
            *sum = (sum.0 + len.next_multiple_of(8), sum.1 + 1);
        }
        let head = 32 + 48 * count;
        assert_eq!(
            head + kb.values().map(|k| k.0).sum::<usize>(),
            segment.len(),
            "bytes not accounted for"
        );
        (head, kb)
    };
    for save in 1..=saves {
        for _ in 0..sims {
            search.simulate();
        }
        let dump = search.dump();
        let edits = search_edits(&dump, last.len() as u64).unwrap();
        let next = commit(&store, tip.as_slice(), &edits).unwrap();
        let (head, kb) = parts(next.segment().bytes());
        let get = |k: u8| kb.get(&k).copied().unwrap_or((0, 0));
        let (x, t) = (get(b'X'), get(b'T'));
        let all = next.segment().bytes().len();
        let empty = Store::new();
        let alone = commit(&empty, &[], &search_edits(&dump, 0).unwrap()).unwrap();
        let alone = parts(alone.segment().bytes()).1.get(&b'T').unwrap().0;
        let changed = last.iter().zip(&dump.nodes).filter(|(a, b)| a != b).count();
        let k = |b: usize| b as f64 / 1e3;
        println!(
            "| {save} | {} | {} | {changed} | {:.0} | {:.0} | {:.0} | {:.1} | {} | {:.0} | {:.0} |",
            dump.nodes.len(),
            dump.nodes.len() - last.len(),
            k(head),
            k(x.0),
            k(t.0),
            k(all - head - x.0 - t.0),
            t.1,
            k(all),
            k(alone)
        );
        tip = Some(next.admit(&mut store).unwrap());
        last = dump.nodes;
    }
}
/// Save a search that goes on, in different ways.
/// How much of a save goes away if only what differs from the last save is
/// given. Three histories of the same search, each on its own store.
pub fn sparse(sims: u32, saves: usize) {
    println!("| save | given | edits | uses given | of these new or changed | directory KB | edits KB | chunks KB | all KB |");
    println!("|---:|---|---:|---:|---:|---:|---:|---:|---:|");
    let mut search = Search::new(
        C4,
        C4.start(),
        Leaf::Rollout,
        Config::new(sims),
        Rng::new(1),
    );
    let mut stores = [Store::new(), Store::new(), Store::new()];
    let mut tips = [None; 3];
    let mut sums = [0usize; 3];
    let mut had = 0;
    let key = |e: &Edit| match e {
        Edit::PutNode(id, _) => (0u8, *id),
        Edit::SetRow(id, _) => (1, *id),
        _ => panic!("an edit that a growing search does not make"),
    };
    let mut last: std::collections::HashMap<(u8, knotrail::Id), String> = Default::default();
    let mut uses: std::collections::HashMap<knotrail::Id, String> = Default::default();
    for save in 1..=saves {
        for _ in 0..sims {
            search.simulate();
        }
        let dump = search.dump();
        let all = search_edits(&dump, had).unwrap();
        had = dump.nodes.len() as u64;
        let text: std::collections::HashMap<_, _> =
            all.iter().map(|e| (key(e), format!("{e:?}"))).collect();
        let some: Vec<Edit> = all
            .iter()
            .filter(|e| last.get(&key(e)) != Some(&text[&key(e)]))
            .cloned()
            .collect();
        // A row that keeps its uses can be corrected use by use.
        let mut fine = vec![];
        for e in &some {
            match e {
                Edit::SetRow(owner, row)
                    if last.contains_key(&(1, *owner))
                        && row.iter().all(|u| uses.contains_key(&u.id)) =>
                {
                    fine.extend(
                        row.iter()
                            .filter(|u| uses[&u.id] != format!("{u:?}"))
                            .cloned()
                            .map(Edit::ReplaceEdge),
                    );
                }
                _ => fine.push(e.clone()),
            }
        }
        let mut states = vec![];
        for (i, (name, edits)) in [
            ("everything", &all),
            ("what differs", &some),
            ("what differs, use by use", &fine),
        ]
        .into_iter()
        .enumerate()
        {
            let next = commit(&stores[i], tips[i].as_slice(), edits).unwrap();
            let segment = next.segment().bytes();
            let word =
                |at: usize| u64::from_le_bytes(segment[at..at + 8].try_into().unwrap()) as usize;
            let (mut x, mut t) = (0, 0);
            for k in 0..word(8) {
                let (offset, len) = (word(64 + 48 * k), word(72 + 48 * k).next_multiple_of(8));
                match segment[offset + 4] {
                    b'X' => x += len,
                    b'T' => t += len,
                    _ => {}
                }
            }
            let (mut given, mut changed) = (0, 0);
            for e in edits {
                let row = match e {
                    Edit::SetRow(_, row) => &row[..],
                    Edit::ReplaceEdge(u) => std::slice::from_ref(u),
                    _ => &[],
                };
                given += row.len();
                changed += row
                    .iter()
                    .filter(|u| uses.get(&u.id) != Some(&format!("{u:?}")))
                    .count();
            }
            sums[i] += segment.len();
            let kb = |b: usize| b as f64 / 1e3;
            println!(
                "| {save} | {name} | {} | {given} | {changed} | {:.0} | {:.0} | {:.0} | {:.0} |",
                edits.len(),
                kb(32 + 48 * word(8)),
                kb(x),
                kb(t),
                kb(segment.len())
            );
            let pin = next.admit(&mut stores[i]).unwrap();
            states.push(Graph::open(&stores[i], pin).unwrap().state());
            tips[i] = Some(pin);
        }
        assert!(
            states.iter().all(|s| *s == states[0]),
            "leaving out what is the same gives another graph"
        );
        last = text;
        for e in &all {
            if let Edit::SetRow(_, row) = e {
                uses.extend(row.iter().map(|u| (u.id, format!("{u:?}"))));
            }
        }
    }
    println!("all saves: everything {:.1} MB, what differs {:.1} MB, use by use {:.1} MB, the same graph after each", sums[0] as f64 / 1e6, sums[1] as f64 / 1e6, sums[2] as f64 / 1e6);
}
