//! What the history of a learning loop costs on disk, and how much of that a
//! compaction gives back. It works on a copy, and the file stays as it is.
use knotrail::ordered2::{compact, Durability, Repository, Verify};
use std::path::Path;

/// Commits that a compaction may walk: as many as there are.
const LIMIT: usize = usize::MAX;
const MAIN: &str = "main";

pub fn compaction(path: &str) {
    let folder = std::env::temp_dir().join(format!("zero-compaction-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&folder);
    std::fs::create_dir_all(&folder).unwrap();
    let whole = Repository::open(Path::new(path), Durability::System).expect("a repository");
    let mut copy = whole.backup(&folder.join("copy.knotrail")).expect("a copy");
    drop(whole);
    let size = |p: &Path| std::fs::metadata(p).map_or(0, |m| m.len());
    let store = copy.load(Verify::Now).expect("a sound copy");
    let branches = copy.branches().expect("branches");
    println!(
        "{path}: {} bytes, {} branches",
        size(Path::new(path)),
        branches.len()
    );
    // A branch cannot be removed, so main alone is packed beside the
    // repository, from the same store.
    let main = copy.head(MAIN).expect("a head").expect("main");
    let alone = compact(&store, &[main], LIMIT).expect("a pack of main");
    println!("main alone, packed: {} bytes", alone.bytes().len());
    let pack = copy.compact(&store, &[], LIMIT).expect("a compaction");
    println!("all branches, packed: {} bytes", size(&pack.path));
    println!(
        "the database after it: {} bytes",
        size(&folder.join("copy.knotrail"))
    );
    let again = copy.load(Verify::Now);
    drop(store);
    assert_eq!(copy.branches().expect("branches"), branches);
    println!("loads again from the pack: {}", again.is_ok());
    let _ = std::fs::remove_dir_all(&folder);
}
