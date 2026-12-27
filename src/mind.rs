//! What a player has learned: how good a position is, and which moves deserve
//! a look. Both are kept in one file, are revised by the learning loop and are
//! stored together in Knotrail.
use crate::arena::{Kind, Player};
use crate::game::Game;
use crate::model::Model;
use crate::policy::{self, Policy};
use std::sync::Arc;

#[derive(Clone, Debug, PartialEq, Default)]
pub struct Mind {
    pub model: Model,
    /// Without terms it has no opinion, and the search does without it.
    pub policy: Policy,
}
impl Mind {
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
