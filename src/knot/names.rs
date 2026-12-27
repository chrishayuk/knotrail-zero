//! Every label, property and number that the stored graphs use.
use knotrail::Id;

pub const BRANCH: &str = "main";
/// The occurrence that says which game the graph is for.
pub const BOARD: Id = 900;
pub const OUTPUT: Id = 1000;
/// Terms, matches and uses get their numbers from here on.
pub const FIRST: Id = 2000;
/// The kind of the notes that say why a commit was published.
pub const NOTE: &str = "knotrail-zero.why";
// A search as a graph.

/// The occurrence that describes a stored search. Moves to positions that
/// are not stored use it too.
pub const SEARCH: Id = 1;
/// The occurrence of the first position. The others follow in order.
pub const NODES: Id = 2;
/// The use of move number slot of position number i is EDGES | i << 8 | slot.
pub const EDGES: Id = 1 << 40;
/// How many bits of the number of a use say which move it is.
pub const MOVE_BITS: u32 = 8;
pub const MAX_MOVES: usize = 1 << MOVE_BITS;
/// The kind of the notes on a saved search.
pub const SEARCH_NOTE: &str = "knotrail-zero.search";
/// The version of the arithmetic. A change of what an operation computes needs
/// another one, or old results would be taken for new ones.
pub const VERSION: &[u8] = b"knotrail-zero evaluation 1";
/// Bytes of one test of a stored template.
pub const PRED_BYTES: usize = 3;
/// Tests that fit into one property.
pub const MAX_TESTS: usize = 21_000;
/// Edits that taking back a commit may need.
pub const MAX_REVERTED: usize = 1 << 20;
/// Ticks after which a session lets go of the results before them.
pub const KEPT_TICKS: u64 = 256;

/// What an occurrence is.
pub mod label {
    pub const BOARD: &str = "Board";
    pub const CELL: &str = "Cell";
    pub const MATCH: &str = "Match";
    pub const TERM: &str = "Term";
    pub const OUTPUT: &str = "Output";
    pub const SEARCH: &str = "Search";
    pub const POSITION: &str = "Position";
}
/// What a use is for.
pub mod role {
    pub const TEST: &str = "TEST";
    pub const COUNT: &str = "COUNT";
    pub const ADD: &str = "ADD";
    pub const MOVE: &str = "MOVE";
}
/// Names of properties. They are short because a search stores millions.
pub mod property {
    pub const BIAS: &str = "bias";
    pub const BORN: &str = "born";
    pub const GAME: &str = "game";
    pub const HEIGHT: &str = "h";
    pub const WIDTH: &str = "w";
    pub const MASK: &str = "mask";
    pub const MINE: &str = "mine";
    pub const MOVE: &str = "mv";
    pub const VISITS: &str = "n";
    pub const NEXT: &str = "next";
    pub const NODES: &str = "nodes";
    pub const PATH: &str = "path";
    pub const PREDS: &str = "preds";
    pub const PRIOR: &str = "prior";
    pub const FIRST_VALUE: &str = "q0";
    pub const RNG: &str = "rng";
    pub const ROOT_MINE: &str = "root_mine";
    pub const ROOT_THEIRS: &str = "root_theirs";
    pub const SHAPE: &str = "shape";
    pub const SIMULATIONS: &str = "sims";
    pub const THEIRS: &str = "theirs";
    pub const WEIGHT: &str = "weight";
    pub const WHY: &str = "why";
    pub const COLUMN: &str = "x";
    pub const ROW: &str = "y";
    /// The sum of rewards of a move. Boards use the same name for their width.
    pub const REWARD: &str = "w";
}
