//! The players that a finished loop went on with, from its repository
//! (`--file`) or from a folder of the first loops (`--folder`), which kept
//! every generation as text and had no repository.
use crate::args::*;
use crate::regression::{book_of, holders};
use knotrail_zero::game::{Game, C4};
use knotrail_zero::knot::Evaluator;
use knotrail_zero::mind::Mind;
use std::collections::BTreeMap;
use std::path::Path;

/// The end of every finished Connect Four generation, including unchanged
/// holders. The initial progress records which part ends a generation.
pub fn finished(file: &str) -> Result<BTreeMap<u32, Mind>, String> {
    let path = Path::new(file);
    if !path.is_file() {
        return Err("no repository at this path".into());
    }
    let book = Evaluator::open(path)?;
    if book.game != C4 {
        return Err("expected Connect Four".into());
    }
    let mut last_part = None;
    let mut all = BTreeMap::new();
    for revision in book.history()? {
        let Some(at) = book.progress(revision.commit)? else {
            continue;
        };
        if at.generation == 0 {
            last_part = Some(at.part);
        }
        if Some(at.part) == last_part {
            all.insert(at.generation, book.mind(revision.commit)?);
        }
    }
    Ok(all)
}

/// The generation, the part that was replaced (see `PARTS`), and the player.
pub type Holder = (u32, u32, Mind);

pub fn players_of(args: &[String]) -> (Game, Vec<Holder>) {
    let folder: String = arg(args, "folder", String::new());
    if folder.is_empty() {
        let book = book_of(args);
        let all = holders(&book);
        return (book.game, all);
    }
    let read = |generation: u32| {
        let text =
            std::fs::read_to_string(Path::new(&folder).join(format!("gen-{generation}.model")))
                .ok()?;
        Some(Mind::from_text(&text).expect("a player"))
    };
    let minds: Vec<Mind> = (0..).map_while(read).collect();
    assert!(minds.len() > 1, "{folder}: no gen-0.model and gen-1.model");
    // Every folder of that time is of Connect Four.
    (C4, steps(&minds))
}

/// A generation judges its evaluation first and its policy second.
fn steps(minds: &[Mind]) -> Vec<Holder> {
    let mut out = vec![];
    for (generation, pair) in (1..).zip(minds.windows(2)) {
        let (old, new) = (&pair[0], &pair[1]);
        if new.model != old.model {
            let mind = Mind {
                model: new.model.clone(),
                policy: old.policy.clone(),
            };
            out.push((generation, 0, mind));
        }
        if new.policy != old.policy {
            out.push((generation, 1, new.clone()));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_generation_is_taken_apart_into_what_changed() {
        let text = include_str!("../../../bench/c4-seed-1.model");
        let learned = Mind::from_text(text).unwrap();
        let none = Mind::default();
        let only_value = Mind {
            model: learned.model.clone(),
            policy: none.policy.clone(),
        };
        let all = steps(&[none.clone(), none, only_value.clone(), only_value.clone()]);
        assert_eq!(all, vec![(2, 0, only_value)]);
    }
}
