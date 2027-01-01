//! Zero for any board game. A game gives its rules through `Rules`, and nothing
//! else in here knows which game it is. The published players are of the older
//! modules beside this one, which stay as they are.
pub mod course;
pub mod cycle;
pub mod discover;
pub mod games;
pub mod grow;
pub mod ideas;
pub mod join;
pub mod mind;
pub mod play;
pub mod practise;
pub mod steady;
pub mod store;

/// A legal move, by a number that only its game understands.
pub type Move = u16;
/// Cells are numbered row by row: y * width + x.
pub type Cell = u16;

/// The cells that a move is about. A stone has no `from`, and a pass has
/// neither.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Place {
    pub from: Option<Cell>,
    pub to: Option<Cell>,
}

/// All that a game gives the learner. A state is seen by the player to move.
pub trait Rules: Sync {
    type State: Clone + Eq + Ord + std::hash::Hash + Send + Sync + std::fmt::Debug;
    fn name(&self) -> &str;
    /// Width and height.
    fn size(&self) -> (usize, usize);
    /// A word for everything that a cell can hold. The first is an empty cell,
    /// the others come in pairs: mine, then the same of the other player.
    fn contents(&self) -> &[&str];
    fn start(&self) -> Self::State;
    /// Empty only when the game is over. A forced pass is a move.
    fn moves(&self, s: &Self::State, out: &mut Vec<Move>);
    fn play(&self, s: &Self::State, m: Move) -> Self::State;
    /// The result for the player to move, None while the game goes on.
    fn outcome(&self, s: &Self::State) -> Option<f64>;
    /// What each cell holds, as an index of `contents`.
    fn look(&self, s: &Self::State, out: &mut [u8]);
    fn place(&self, s: &Self::State, m: Move) -> Place;
    /// The same board if the other player had the move, where that has a
    /// meaning and is not the same for both.
    fn waiting(&self, _s: &Self::State) -> Option<Self::State> {
        None
    }
    /// Where each cell goes under every symmetry of the rules, itself first.
    fn symmetries(&self) -> Vec<Vec<Cell>>;
    fn cells(&self) -> usize {
        self.size().0 * self.size().1
    }
}
