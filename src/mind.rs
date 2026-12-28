//! What a player has learned: how good a position is, and which moves deserve
//! a look. Both are kept in one file, are revised by the learning loop and are
//! stored together in Knotrail.
use crate::arena::{Kind, Player};
use crate::game::Game;
use crate::model::{Model, Term};
use crate::policy::{self, Policy};
use std::collections::BTreeMap;
use std::sync::Arc;

#[derive(Clone, Debug, PartialEq, Default)]
pub struct Mind {
    pub model: Model,
    /// Without terms it has no opinion, and the search does without it.
    pub policy: Policy,
}
// A missing computation contributes zero. Preserve terms from both
// revisions and align them by template, independently for each function.
fn merge(a: &[Term], b: &[Term], rate: f64) -> Vec<Term> {
    let mut out = a.to_vec();
    let ids: BTreeMap<_, _> = a
        .iter()
        .enumerate()
        .map(|(i, t)| (&t.template, i))
        .collect();
    assert_eq!(ids.len(), a.len());
    for x in &mut out {
        x.weight *= 1. - rate
    }
    for t in b {
        if let Some(&i) = ids.get(&t.template) {
            out[i].weight += t.weight * rate
        } else {
            let mut x = t.clone();
            x.weight *= rate;
            out.push(x)
        }
    }
    out
}
impl Mind {
    /// Blend the policy and value separately by template. New terms enter from
    /// zero, retired terms decay, and returning terms keep their first birth.
    /// A modified template has a new identity.
    pub fn consolidate(&mut self, fast: &Mind, rate: f64) {
        assert!((0.0..=1.0).contains(&rate));
        self.model.bias = (1. - rate) * self.model.bias + rate * fast.model.bias;
        self.model.terms = merge(&self.model.terms, &fast.model.terms, rate);
        self.policy.terms = merge(&self.policy.terms, &fast.policy.terms, rate);
    }

    /// The player with this mind. One that has learned nothing judges by
    /// playouts.
    pub fn player(&self, game: &Game, sims: u32) -> Player {
        if self.model.terms.is_empty() {
            return Player::rollout(sims);
        }
        let model = Arc::new(self.model.compile(game));
        if self.policy.terms.is_empty() {
            return Player::learned(sims, Kind::Lookahead, &model);
        }
        let policy = Arc::new(self.policy.compile(game));
        Player::guided(sims, Kind::Ordered, &model, &policy)
    }
    /// The lines of the evaluation, then those of the policy.
    pub fn to_text(&self) -> String {
        self.model.to_text() + &self.policy.to_text()
    }
    pub fn from_text(text: &str) -> Option<Mind> {
        let lines = |of_moves: bool| -> String {
            text.lines()
                .filter(|l| l.starts_with(policy::WORD) == of_moves)
                .map(|l| format!("{l}\n"))
                .collect()
        };
        Some(Mind {
            model: Model::from_text(&lines(false))?,
            policy: Policy::from_text(&lines(true))?,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn align_terms_even_when_their_indices_change() {
        let a = Policy::from_text("move-term 1.0 1 0,1,2\nmove-term 2.0 1 0,-1,4\n").unwrap();
        let b = Policy::from_text("move-term 4.0 1 0,-1,4\nmove-term 2.0 3 1,1,2\n").unwrap();
        let c = merge(&a.terms, &b.terms, 0.25);
        assert_eq!(
            c.iter().map(|t| t.weight).collect::<Vec<_>>(),
            [0.75, 2.5, 0.5]
        );
    }

    #[test]
    fn a_mind_comes_back_from_its_text_with_and_without_a_policy() {
        let both = include_str!("../arena/Players/seed-1-guided.model");
        let mind = Mind::from_text(both).unwrap();
        assert!(!mind.model.terms.is_empty() && !mind.policy.terms.is_empty());
        assert_eq!(Mind::from_text(&mind.to_text()), Some(mind.clone()));
        let value = Mind::from_text(&mind.model.to_text()).unwrap();
        assert_eq!((value.model, value.policy), (mind.model, Policy::default()));
        assert!(Mind::from_text("nonsense 1\n").is_none());
    }
}
