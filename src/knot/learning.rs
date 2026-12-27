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
    /// step is done again and finds the branch.
    pub fn reject(&mut self, mind: &Mind, progress: &Progress, why: &str) -> Result<Pin, String> {
        check(&mind.model)?;
        // The numbers that the candidate takes are free again afterwards: a
        // loop that is opened again does not know of them.
        let next_id = self.next;
        let edits = self.edits(&mind.model, Some(&mind.policy), why)?;
        self.next = next_id;
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        let branch = format!("{REJECTED}/{}/{}", progress.generation, progress.part);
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
        self.pass(progress, why)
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
