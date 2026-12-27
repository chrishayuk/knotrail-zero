//! How far a learning loop has come, as a part of the graph.
//!
//! A step of the loop is one commit on main that changes what was learned and
//! the progress together, or the progress alone if the candidate was rejected.
//! So there is no moment at which one is there without the other. A rejected
//! candidate is kept on a branch of its own.
use super::evaluator::{check, note, Evaluator};
use super::moves::has;
use super::names::*;
use super::record::*;
use crate::mind::Mind;
use knotrail::{ordered2::*, Pin};

/// The last step that is finished.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Progress {
    /// Everything that decides how the loop goes on, as text.
    pub setup: String,
    pub generation: u32,
    /// Which part of the generation: 0 is the evaluation, 1 the policy.
    pub part: u32,
}
fn progress_edit(p: &Progress) -> Result<Edit, String> {
    let props = [
        (property::GENERATION, Value::Uint(p.generation as u64)),
        (property::PART, Value::Uint(p.part as u64)),
        (property::SETUP, Value::Text(&p.setup)),
    ];
    Ok(Edit::PutNode(LEARNING, body(label::LEARNING, &props)?))
}
fn rejected_branch(p: &Progress) -> String {
    format!("{REJECTED}/{}/{}", p.generation, p.part)
}
impl Evaluator {
    /// How far the loop was at a commit. None before it began.
    pub fn progress(&self, commit: Pin) -> Result<Option<Progress>, String> {
        let g = self.graph(commit)?;
        if !has(&g, LEARNING)? {
            return Ok(None);
        }
        let r = g.get(LEARNING).map_err(say)?.record;
        Ok(Some(Progress {
            setup: text(&r, property::SETUP)?.to_string(),
            generation: uint(&r, property::GENERATION)? as u32,
            part: uint(&r, property::PART)? as u32,
        }))
    }
    /// A finished step that changed nothing but the progress.
    pub fn pass(&mut self, progress: &Progress, why: &str) -> Result<Pin, String> {
        let next = commit(&self.store, &[self.tip], &[progress_edit(progress)?]).map_err(say)?;
        self.publish(next, why)
    }
    /// A finished step whose candidate is what the loop goes on with.
    pub fn accept(&mut self, mind: &Mind, progress: &Progress, why: &str) -> Result<Pin, String> {
        check(&mind.model)?;
        let mut edits = self.edits(&mind.model, Some(&mind.policy), why)?;
        edits.push(progress_edit(progress)?);
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        self.publish(next, why)
    }
    /// A finished step whose candidate was rejected. It is published on its
    /// own branch, and then the step is noted on main. Stopped in between, the
    /// step is done again and finds what is there.
    pub fn reject(&mut self, mind: &Mind, progress: &Progress, why: &str) -> Result<Pin, String> {
        self.set_aside(mind, progress, why)?;
        self.pass(progress, why)
    }
    /// Publish a rejected candidate on its own branch.
    fn set_aside(&mut self, mind: &Mind, progress: &Progress, why: &str) -> Result<(), String> {
        check(&mind.model)?;
        // The numbers that the candidate takes are free again afterwards: a
        // loop that is opened again does not know of them.
        let next_id = self.next;
        let edits = self.edits(&mind.model, Some(&mind.policy), why)?;
        self.next = next_id;
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        let branch = rejected_branch(progress);
        let held = self.repository.head(&branch).map_err(say)?;
        if held != Some(next.pin()) {
            if held.is_none() {
                self.repository.branch(&branch, BRANCH).map_err(say)?;
            }
            let why = note(&next, why);
            self.repository
                .publish(&branch, &next, &[why])
                .map_err(say)?;
        }
        next.admit(&mut self.store).map_err(say)?;
        Ok(())
    }
    /// What was rejected, with the generation and the part.
    pub fn rejected(&self) -> Result<Vec<(u32, u32, Pin)>, String> {
        let mut out = vec![];
        for (name, tip) in self.repository.branches().map_err(say)? {
            let mut parts = name.split('/');
            if parts.next() != Some(REJECTED) {
                continue;
            }
            let mut number = || parts.next()?.parse().ok();
            if let (Some(generation), Some(part)) = (number(), number()) {
                out.push((generation, part, tip));
            }
        }
        out.sort();
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;
    use crate::model::Model;
    use std::path::PathBuf;

    fn file(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("zero-learning-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d.join("e.knotrail")
    }
    /// A rejection that was stopped at either of its two gaps and done again
    /// ends as one that was not stopped.
    #[test]
    fn a_rejection_stopped_half_way_is_completed() {
        let model = Model::from_text(include_str!("../../bench/c4-seed-1.model")).unwrap();
        let mind = Mind {
            model,
            ..Mind::default()
        };
        let at = Progress {
            setup: "a test".into(),
            generation: 1,
            part: 0,
        };
        let run = |name: &str, stop: &dyn Fn(&mut Evaluator)| {
            let path = file(name);
            let mut e = Evaluator::create(&path, &C4).unwrap();
            stop(&mut e);
            drop(e);
            let mut e = Evaluator::open(&path).unwrap();
            e.reject(&mind, &at, "worse").unwrap();
            drop(e);
            let e = Evaluator::open(&path).unwrap();
            assert_eq!(e.progress(e.tip).unwrap().unwrap(), at);
            (e.tip, e.rejected().unwrap())
        };
        let whole = run("whole", &|_| ());
        assert_eq!(whole.1.len(), 1);
        let empty_branch = run("branch", &|e| {
            e.repository.branch(&rejected_branch(&at), BRANCH).unwrap();
        });
        assert_eq!(empty_branch, whole);
        let not_noted = run("published", &|e| e.set_aside(&mind, &at, "worse").unwrap());
        assert_eq!(not_noted, whole);
    }
}
