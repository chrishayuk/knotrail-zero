//! The learned evaluation as a Knotrail graph, and a search as one.
//!
//! The evaluator: one Cell occurrence per board cell, one Match per placement
//! of each term (its uses are the cells it tests, each with the accepted
//! contents as the property mask), one Term per term (its uses are its
//! matches, in placement order; it holds the weight, the generation and the
//! template) and one Output (its uses are the terms in order; it holds the
//! bias). Every installed model is one commit published on the branch main.
//!
//! In a compute session a Cell gives the content code that was observed, a
//! Match gives 1 or 0, a Term gives weight * count and the Output gives
//! bias + term + term + ..., which are the operations of Model::raw in the
//! same order, so the bits are the same.
//!
//! A policy adds one Policy that lists its terms, one MoveTerm per term, one
//! Placed per term and cell where it can fit, and one Move per cell whose value
//! is the score of a move there. See `moves`.
//!
//! A learning loop adds one Learning, which says how far it has come. Every
//! step of the loop is one commit on main. See `learning`.
//!
//! Only the public interface of Knotrail is used. Names of stored things are
//! in `names`, so that nothing else knows them.
mod evaluator;
mod learning;
mod moves;
pub mod names;
mod operations;
mod record;
mod run;
mod search;
mod template;
pub use evaluator::{Evaluator, Revision};
pub use learning::{Progress, Trial};
pub use names::{BOARD, BRANCH, EDGES, NODES, NOTE, OUTPUT, SEARCH};
pub use operations::Ops;
pub use record::{hex, say};
pub use run::{Cost, Run};
pub use search::{load_search, only_what_differs, save_search, search_edits, search_of};
