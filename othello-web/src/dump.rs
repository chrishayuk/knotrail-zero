//! A search as plain data, so that it can be stored and continued.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct SearchDump {
    pub game: String,
    /// The state of the generator, so that a continued search is the same search.
    pub rng: u64,
    pub sims: u64,
    pub root: (u64, u64),
    pub nodes: Vec<DumpNode>,
}
/// One position of the search. `path` is 0 where positions are shared.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct DumpNode {
    pub mine: u64,
    pub theirs: u64,
    pub path: u64,
    pub n: u32,
    pub edges: Vec<DumpEdge>,
}
/// One move from a position: visits, summed reward for the mover, and the
/// prior and first estimate, which are 0 without a model.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct DumpEdge {
    pub mv: u8,
    pub n: u32,
    pub w: f64,
    pub prior: f64,
    pub q0: f64,
}
