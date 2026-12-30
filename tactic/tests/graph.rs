//! The graph against the frozen Zero III, and what happens when a part is taken out.
use std::path::PathBuf;
use zero_iii::parse;
use zero_tactic::{graph, Part, Tactic};

/// After 17 moves. The earlier player chooses column 4 and can be beaten.
const WITNESS: &str = "13402631126055463";
/// After 20 moves. In column 2, two lines share one finishing cell.
const SHARED: &str = "21531466406041501506";

struct File(PathBuf);
impl File {
    fn new(name: &str) -> Self {
        let f = std::env::temp_dir().join(format!("{name}-{}.knotrail", std::process::id()));
        let _ = std::fs::remove_file(&f);
        File(f)
    }
}
impl Drop for File {
    fn drop(&mut self) {
        let _ = std::fs::remove_file(&self.0);
    }
}

#[test]
fn the_three_patterns_give_every_winning_line_and_nothing_else() {
    let lines = graph::lines();
    assert_eq!(lines.len(), 69);
    assert_eq!(
        [0, 1, 2].map(|k| lines.iter().filter(|l| l.0 == k).count()),
        [24, 21, 24]
    );
}
#[test]
fn it_gives_the_scores_of_zero_iii_in_every_recorded_proof() {
    let f = File::new("proofs");
    let mut t = Tactic::create(&f.0).unwrap();
    let mut seen = std::collections::BTreeSet::new();
    for l in include_str!("../../results/discover/new-proofs.txt").lines() {
        let at = l.split(' ').nth(1).unwrap();
        for n in 0..=at.len() {
            seen.insert(&at[..n]);
        }
    }
    let mut changed = 0;
    for at in &seen {
        let a = t.look(parse(at).unwrap()).unwrap();
        assert!(a.same, "{at}");
        changed += usize::from(a.before != a.after);
    }
    assert_eq!((seen.len(), changed), (8072, 51));
}
#[test]
fn the_tactic_is_taken_out_by_a_revert_and_comes_back() {
    let f = File::new("revert");
    let mut t = Tactic::create(&f.0).unwrap();
    let whole = t.look(parse(WITNESS).unwrap()).unwrap();
    assert_eq!(
        (whole.before, whole.after, whole.prefers.clone()),
        (4, 3, Some(vec![3]))
    );
    let size = t.counts().unwrap();
    assert_eq!(size.0, 42 + 3 + 69 + 1 + 42 + 7 + 1);
    let out = t.switch(Part::Tactic).unwrap();
    assert_eq!((out.after, out.prefers, out.same), (4, None, false));
    assert_eq!(t.counts().unwrap().0, 42 + 3 + 69);
    assert_eq!(out.cost.ran, 0);
    let back = t.switch(Part::Tactic).unwrap();
    assert_eq!(
        (back.after, back.same, t.counts().unwrap()),
        (3, true, size)
    );
    assert_eq!(t.history.len(), 5);
}
#[test]
fn letting_go_of_a_pattern_runs_only_what_depends_on_it() {
    let f = File::new("patterns");
    let mut t = Tactic::create(&f.0).unwrap();
    let whole = t.look(parse(WITNESS).unwrap()).unwrap();
    assert_eq!(whole.cost.ran, 165);
    for k in 0..3 {
        let needed = t.chances(3).iter().any(|c| c.pattern == k);
        let out = t.switch(Part::Pattern(k)).unwrap();
        assert!(
            out.cost.ran > 0 && out.cost.ran < whole.cost.ran,
            "{:?}",
            out.cost
        );
        assert_eq!(out.after != whole.after, needed, "pattern {k}");
        assert!(t.chances(3).iter().all(|c| c.pattern != k));
        let back = t.switch(Part::Pattern(k)).unwrap();
        assert!(back.same && back.after == whole.after);
    }
}
#[test]
fn any_order_of_switching_agrees_with_a_new_session() {
    let f = File::new("order");
    let mut t = Tactic::create(&f.0).unwrap();
    let s = parse(WITNESS).unwrap();
    t.look(s).unwrap();
    let parts = [
        Part::Pattern(0),
        Part::Tactic,
        Part::Pattern(1),
        Part::Pattern(2),
    ];
    let mut rng = 7u32;
    for _ in 0..60 {
        rng = rng.wrapping_mul(1_103_515_245).wrapping_add(12_345);
        let a = t.switch(parts[(rng >> 16) as usize % 4]).unwrap();
        let kept = (0..7)
            .map(|x| (t.chances(x), t.ends(x)))
            .collect::<Vec<_>>();
        let b = t.look(s).unwrap();
        assert_eq!((a.after, &a.prefers, a.same), (b.after, &b.prefers, b.same));
        assert_eq!(
            kept,
            (0..7)
                .map(|x| (t.chances(x), t.ends(x)))
                .collect::<Vec<_>>()
        );
    }
}
#[test]
fn two_lines_with_one_finish_are_not_two_chances() {
    let f = File::new("shared");
    let mut t = Tactic::create(&f.0).unwrap();
    let a = t.look(parse(SHARED).unwrap()).unwrap();
    assert_eq!(t.chances(2).len(), 2);
    assert_eq!(t.ends(2).count_ones(), 1);
    assert!(!a.prefers.unwrap().contains(&2));
}
