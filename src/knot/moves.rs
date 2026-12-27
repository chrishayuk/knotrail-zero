//! The move policy as a part of the graph.
//!
//! A move into a cell has an occurrence of its own. It adds up one placed term
//! for every term that can fit there. A placed term tests its cells and gives
//! the weight of its term if all of them pass. The weight is read from the
//! term, so a changed weight is one changed declaration.
use super::evaluator::Evaluator;
use super::names::*;
use super::record::*;
use super::run::Run;
use super::template::*;
use crate::game::{State, OFF};
use crate::model::{Placed, Template, Term};
use crate::policy::{cell_of, Policy};
use knotrail::{ordered2::*, Error, Id};
use std::collections::HashMap;

/// The cells that a template tests for a move into (x, y). None if it cannot
/// fit there, because a cell outside the board has to be inside.
fn placed(e: &Evaluator, t: &Template, x: usize, y: usize) -> Option<Vec<Placed>> {
    let mut cells = vec![];
    for p in &t.preds {
        let (cx, cy) = (x as i32 + p.dx as i32, y as i32 + p.dy as i32);
        if cx < 0 || cy < 0 || cx >= e.game.w as i32 || cy >= e.game.h as i32 {
            if p.mask & OFF == 0 {
                return None;
            }
        } else {
            cells.push(Placed {
                x: cx as usize,
                y: cy as usize,
                mask: p.mask,
            });
        }
    }
    Some(cells)
}
/// Whether a commit has an occurrence.
pub(super) fn has(g: &Graph<'_>, id: Id) -> Result<bool, String> {
    match g.get(id) {
        Ok(_) => Ok(true),
        Err(Error::Missing) => Ok(false),
        Err(e) => Err(say(e)),
    }
}
/// The terms of the stored policy, in order. Empty where there is none.
fn terms_of(g: &Graph<'_>) -> Result<Vec<(Id, Term)>, String> {
    if !has(g, POLICY)? {
        return Ok(vec![]);
    }
    let row = g.row(POLICY).map_err(say)?;
    let term = |u: &Outgoing<'_>| Ok((u.target, term_of(&g.get(u.target).map_err(say)?.record)?));
    row.uses().iter().map(term).collect()
}
pub fn policy_of(g: &Graph<'_>) -> Result<Policy, String> {
    let terms = terms_of(g)?.into_iter().map(|t| t.1).collect();
    Ok(Policy { terms })
}

impl Evaluator {
    /// The placed terms that a commit has for a move into a cell, by term.
    fn placed_at(&self, g: &Graph<'_>, cell: Id) -> Result<HashMap<Id, Id>, String> {
        let mut out = HashMap::new();
        for u in g.row(MOVES + cell).map_err(say)?.uses() {
            // The weight is the last thing that a placed term reads.
            let row = g.row(u.target).map_err(say)?;
            let term = row.uses().last().ok_or("a placed term without a weight")?;
            out.insert(term.target, u.target);
        }
        Ok(out)
    }
    /// The edits that turn the stored policy into this one. As with the
    /// evaluation, a term with the same template keeps its occurrences.
    pub(super) fn policy_edits(&mut self, policy: &Policy) -> Result<Vec<Edit>, String> {
        let cells: Vec<(usize, usize)> = (0..self.game.h)
            .flat_map(|y| (0..self.game.w).map(move |x| (x, y)))
            .collect();
        let (old, is_new, mut at) = {
            let g = self.graph(self.tip)?;
            let is_new = !has(&g, POLICY)?;
            let at: Vec<HashMap<Id, Id>> = if is_new {
                vec![HashMap::new(); cells.len()]
            } else {
                (cells.iter())
                    .map(|&(x, y)| self.placed_at(&g, self.cell(x, y)))
                    .collect::<Result<_, _>>()?
            };
            (terms_of(&g)?, is_new, at)
        };
        let mut edits = vec![];
        if is_new {
            if policy.terms.is_empty() {
                return Ok(edits);
            }
            edits.push(Edit::PutNode(POLICY, body(label::POLICY, &[])?));
            for &(x, y) in &cells {
                edits.push(Edit::PutNode(
                    MOVES + self.cell(x, y),
                    body(label::MOVE, &[])?,
                ));
            }
        }
        let mut taken = vec![false; old.len()];
        let mut ids = vec![];
        for t in &policy.terms {
            let found = (0..old.len()).find(|&i| !taken[i] && old[i].1.template == t.template);
            if let Some(i) = found {
                taken[i] = true;
                ids.push(old[i].0);
                if differs(&old[i].1, t) {
                    edits.push(Edit::PutNode(old[i].0, body_of(label::MOVE_TERM, t)?));
                }
                continue;
            }
            let id = self.fresh();
            edits.push(Edit::PutNode(id, body_of(label::MOVE_TERM, t)?));
            ids.push(id);
            for (i, &(x, y)) in cells.iter().enumerate() {
                let Some(tested) = placed(self, &t.template, x, y) else {
                    continue;
                };
                let p = self.fresh();
                let mut row = self.tests(&tested)?;
                row.push(used(self.fresh(), id, body(role::WEIGH, &[])?));
                edits.push(Edit::PutNode(p, body(label::PLACED, &[])?));
                edits.push(Edit::SetRow(p, row));
                at[i].insert(id, p);
            }
        }
        if ids.len() == old.len() && ids.iter().zip(&old).all(|(a, b)| *a == b.0) {
            return Ok(edits);
        }
        // The terms are added in the order of the policy: another order can
        // give other bits.
        for (i, &(x, y)) in cells.iter().enumerate() {
            let mut row = vec![];
            for p in ids.iter().filter_map(|id| at[i].get(id)) {
                row.push(used(self.fresh(), *p, body(role::ADD, &[])?));
            }
            edits.push(Edit::SetRow(MOVES + self.cell(x, y), row));
        }
        let mut list = vec![];
        for id in &ids {
            list.push(used(self.fresh(), *id, body(role::ADD, &[])?));
        }
        edits.push(Edit::SetRow(POLICY, list));
        for (o, _) in old.iter().zip(&taken).filter(|(_, taken)| !**taken) {
            for p in at.iter().filter_map(|placed| placed.get(&o.0)) {
                edits.push(Edit::SetRow(*p, vec![]));
                edits.push(Edit::RemoveNode(*p));
            }
            edits.push(Edit::RemoveNode(o.0));
        }
        Ok(edits)
    }
}
impl Run {
    /// The score of every legal move at the last position observed, which has
    /// to be `s`: Policy::raw, bit for bit.
    pub fn moves(&self, e: &Evaluator, s: &State) -> Result<Vec<f64>, String> {
        let tick = self.session.ticks().checked_sub(1).ok_or("no position")?;
        (e.game.moves(s).as_slice().iter())
            .map(|&m| {
                let (x, y) = cell_of(&e.game, e.game.landing(s, m));
                let id = MOVES + e.cell(x as usize, y as usize);
                let score = self.session.value(tick, id).copied();
                score.ok_or(format!("move {m} has no score"))
            })
            .collect()
    }
}
