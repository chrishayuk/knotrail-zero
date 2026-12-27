//! The evaluation run by a Knotrail session.
use super::evaluator::Evaluator;
use super::names::*;
use super::operations::Ops;
use super::record::*;
use crate::game::State;
use knotrail::{compute::*, Id, Pin};

/// What one call of a session cost.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Cost {
    /// Operations examined, whether run or kept.
    pub examined: u64,
    /// Operations that ran.
    pub ran: u64,
}
/// A compute session over the evaluator: one position per tick.
pub struct Run {
    pub session: Session<Ops>,
    /// The commit that the session follows.
    pub at: Pin,
    /// The cost of the last call.
    pub last: Cost,
    /// The cost of all positions, and how many there were.
    pub total: Cost,
    pub positions: u64,
    /// Results of earlier ticks are given up every so many ticks. 0 keeps all.
    pub keep: u64,
}
impl Run {
    /// A session at any commit of the store: the tip, an earlier one or a
    /// trial. It follows a change only as far as values change, and keeps no
    /// provenance, which no use here reads.
    pub fn new(e: &Evaluator, commit: Pin) -> Result<Self, String> {
        let mut run = Run::tracing(e, commit)?;
        if !run
            .session
            .skip_provenance(&e.graph(commit)?)
            .map_err(say)?
        {
            return Err("the graph has a cycle".into());
        }
        Ok(run)
    }
    /// The same with Knotrail's provenance of every result at every tick, so
    /// every operation is examined at every position.
    pub fn tracing(e: &Evaluator, commit: Pin) -> Result<Self, String> {
        let session = Session::new(Ops, &e.graph(commit)?, Options::DEFAULT).map_err(say)?;
        Ok(Run {
            session,
            at: commit,
            last: Cost::default(),
            total: Cost::default(),
            positions: 0,
            keep: KEPT_TICKS,
        })
    }
    fn spent(&self) -> Cost {
        let s = self.session.spent();
        Cost {
            examined: s.logical.operations,
            ran: s.physical.operations,
        }
    }
    /// Observe one position and give the output: Model::raw, bit for bit.
    pub fn raw(&mut self, e: &Evaluator, s: &State) -> Result<f64, String> {
        let g = e.graph(self.at)?;
        let tick = self.session.ticks();
        let seen = self.session.observe(&g, e.observation(s)).map(|_| ());
        self.last = self.spent();
        seen.map_err(say)?;
        self.total.examined += self.last.examined;
        self.total.ran += self.last.ran;
        self.positions += 1;
        let v = *self
            .session
            .value(tick, OUTPUT)
            .ok_or("the output has no value")?;
        if self.keep > 0 && (tick + 1).is_multiple_of(self.keep) {
            self.session.release(&g, tick).map_err(say)?;
        }
        Ok(v)
    }
    /// The cause and the provenance of a result, if they are kept.
    pub fn proof(&self, tick: u64, id: Id) -> Option<(Pin, Pin)> {
        Some((
            self.session.cause(tick, id)?,
            self.session.provenance(tick, id)?,
        ))
    }
    /// The output at an earlier tick, if its result is still held.
    pub fn at_tick(&self, tick: u64) -> Option<f64> {
        self.session.value(tick, OUTPUT).copied()
    }
    /// Follow another commit of the same store, such as a trial, and later the
    /// tip again. Knotrail brings every tick of the session up to date, so the
    /// cost in last grows with the number of positions observed. For a long
    /// session a new Run at the other commit is cheaper.
    pub fn revise(&mut self, e: &Evaluator, commit: Pin) -> Result<(), String> {
        let done = self.session.revise(&e.graph(commit)?).map(|_| ());
        self.last = self.spent();
        done.map_err(say)?;
        self.at = commit;
        Ok(())
    }
}
