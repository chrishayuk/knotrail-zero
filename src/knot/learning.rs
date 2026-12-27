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
use crate::gate::Verdict;
use crate::mind::Mind;
use knotrail::{ordered2::*, Pin};
use std::collections::HashMap;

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
/// The branch of a candidate that did not become the holder: one name for
/// those that lost, another for those that the games could not decide.
fn aside_branch(line: &str, p: &Progress, verdict: Verdict) -> String {
    let kind = match verdict {
        Verdict::Open => OPEN,
        _ => REJECTED,
    };
    format!("{}{kind}/{}/{}", prefix(line), p.generation, p.part)
}
/// The branches of main have no prefix, those of another line have its name.
fn prefix(line: &str) -> String {
    if line == BRANCH {
        String::new()
    } else {
        format!("{line}/")
    }
}
/// A generation and the part of it.
type Step = (u32, u32);
/// The verdict and the commit of a refused candidate, by the commit that it
/// followed and its step.
type Asides = HashMap<(Pin, Step), (Verdict, Pin)>;

/// A candidate of the loop, with the mind it had to beat.
#[derive(Clone, Debug)]
pub struct Trial {
    pub generation: u32,
    pub part: u32,
    pub verdict: Verdict,
    pub holder: Mind,
    pub candidate: Mind,
}
impl Evaluator {
    /// Every candidate of the loop in this repository, in the order in which
    /// they were judged. Steps without a candidate are left out.
    pub fn trials(&self) -> Result<Vec<Trial>, String> {
        let refused = self.asides()?;
        let mut out = vec![];
        let mut holder = Mind::default();
        let mut before = None;
        let mut parent = [0; 32];
        for revision in self.history()? {
            let parent = std::mem::replace(&mut parent, revision.commit);
            let Some(at) = self.progress(revision.commit)? else {
                continue;
            };
            let now = self.mind(revision.commit)?;
            let step = (at.generation, at.part);
            let aside = refused.get(&(parent, step));
            // The first progress is noted when the loop begins, before any step.
            if before.is_some_and(|b| b != step) && (aside.is_some() || now != holder) {
                out.push(Trial {
                    generation: at.generation,
                    part: at.part,
                    verdict: aside.map_or(Verdict::Accepted, |a| a.0),
                    candidate: match aside {
                        Some((_, tip)) => self.mind(*tip)?,
                        None => now.clone(),
                    },
                    holder,
                });
            }
            (holder, before) = (now, Some(step));
        }
        Ok(out)
    }
    /// The refused candidates of every line, found by the commit they followed
    /// and their step. A line shares its past with the one it left, so the
    /// names of the branches alone would not find all of them.
    fn asides(&self) -> Result<Asides, String> {
        let mut out = HashMap::new();
        for (name, tip) in self.repository.branches().map_err(say)? {
            let mut parts = name.rsplit('/');
            let mut number = || parts.next()?.parse().ok();
            let (Some(part), Some(generation)) = (number(), number()) else {
                continue;
            };
            let verdict = match parts.next() {
                Some(REJECTED) => Verdict::Rejected,
                Some(OPEN) => Verdict::Open,
                _ => continue,
            };
            if let Some(parent) = self.graph(tip)?.parents().map_err(say)?.first() {
                out.insert((*parent, (generation, part)), (verdict, tip));
            }
        }
        Ok(out)
    }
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
    /// A finished step whose candidate was not accepted. It is published on its
    /// own branch, and then the step is noted on main. Stopped in between, the
    /// step is done again and finds what is there.
    pub fn refuse(
        &mut self,
        mind: &Mind,
        progress: &Progress,
        verdict: Verdict,
        why: &str,
    ) -> Result<Pin, String> {
        self.set_aside(mind, &aside_branch(&self.line, progress, verdict), why)?;
        self.pass(progress, why)
    }
    /// Publish a candidate on a branch of its own.
    fn set_aside(&mut self, mind: &Mind, branch: &str, why: &str) -> Result<(), String> {
        check(&mind.model)?;
        // The numbers that the candidate takes are free again afterwards: a
        // loop that is opened again does not know of them.
        let next_id = self.next;
        let edits = self.edits(&mind.model, Some(&mind.policy), why)?;
        self.next = next_id;
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        let held = self.repository.head(branch).map_err(say)?;
        if held != Some(next.pin()) {
            if held.is_none() {
                self.repository.branch(branch, &self.line).map_err(say)?;
            }
            let why = note(&next, why);
            self.repository
                .publish(branch, &next, &[why])
                .map_err(say)?;
        }
        next.admit(&mut self.store).map_err(say)?;
        Ok(())
    }
    /// Another history: a new line that leaves this one after a step, with the
    /// verdict on its candidate reversed if `reverse` is set, and otherwise as
    /// this line went on. The setup may differ from here on. This line stays
    /// as it is, and both share what came before.
    pub fn fork(
        mut self,
        line: &str,
        progress: &Progress,
        reverse: bool,
    ) -> Result<Evaluator, String> {
        let step = (progress.generation, progress.part);
        let trial = (self.trials()?.into_iter())
            .find(|t| (t.generation, t.part) == step)
            .ok_or(format!("no candidate was judged at {step:?}"))?;
        let mut from = None;
        for r in self.history()? {
            let at = self.progress(r.commit)?;
            if at.is_some_and(|at| (at.generation, at.part) == step) {
                from = Some(r.commit);
            }
        }
        let from = from.ok_or("the step has no commit")?;
        match self.repository.head(line).map_err(say)? {
            // Stopped before the first commit of the new line.
            Some(head) if head == from => (),
            Some(_) => return Err(format!("there is a line {line} already")),
            None => {
                self.repository
                    .branch_at(line, from, &self.store)
                    .map_err(say)?;
            }
        }
        (self.line, self.tip) = (line.to_string(), from);
        let was = trial.verdict.word();
        if reverse {
            let mind = if trial.verdict.is_accepted() {
                &trial.holder
            } else {
                &trial.candidate
            };
            let why = format!("{line} leaves here: the candidate was {was}, and that is reversed");
            self.accept(mind, progress, &why)?;
        } else {
            self.pass(progress, &format!("{line} leaves here, as it was: {was}"))?;
        }
        Ok(self)
    }
    /// What was refused with this verdict, with the generation and the part.
    pub fn refused(&self, verdict: Verdict) -> Result<Vec<(u32, u32, Pin)>, String> {
        let kind = match verdict {
            Verdict::Accepted => return Ok(vec![]),
            Verdict::Rejected => REJECTED,
            Verdict::Open => OPEN,
        };
        let mut out = vec![];
        for (name, tip) in self.repository.branches().map_err(say)? {
            let Some(name) = name.strip_prefix(&prefix(&self.line)) else {
                continue;
            };
            let mut parts = name.split('/');
            if parts.next() != Some(kind) {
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
            e.refuse(&mind, &at, Verdict::Rejected, "worse").unwrap();
            drop(e);
            let e = Evaluator::open(&path).unwrap();
            assert_eq!(e.progress(e.tip).unwrap().unwrap(), at);
            (e.tip, e.refused(Verdict::Rejected).unwrap())
        };
        let whole = run("whole", &|_| ());
        assert_eq!(whole.1.len(), 1);
        let empty_branch = run("branch", &|e| {
            e.repository
                .branch(&aside_branch(BRANCH, &at, Verdict::Rejected), BRANCH)
                .unwrap();
        });
        assert_eq!(empty_branch, whole);
        let not_noted = run("published", &|e| {
            e.set_aside(
                &mind,
                &aside_branch(BRANCH, &at, Verdict::Rejected),
                "worse",
            )
            .unwrap()
        });
        assert_eq!(not_noted, whole);
    }
}
