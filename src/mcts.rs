//! Monte Carlo tree search over any game of `game.rs`. One implementation
//! serves three kinds of leaf: a random playout (no knowledge at all), the
//! learned value of the leaf, or the learned value of every move from the leaf
//! (which also gives a prior). Positions reached by different move orders can
//! be shared (a graph) or kept apart (a tree).
use crate::dump::{DumpEdge, DumpNode, SearchDump};
use crate::game::{Game, Moves, State};
use crate::model::{Compiled, Side};
use crate::policy::{softmax, CompiledPolicy};
use crate::rng::Rng;
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};

#[derive(Default)]
pub struct Plain(u64);
impl Hasher for Plain {
    fn finish(&self) -> u64 {
        self.0
    }
    fn write(&mut self, _: &[u8]) {
        unreachable!()
    }
    fn write_u64(&mut self, v: u64) {
        let z = (self.0.rotate_left(23) ^ v).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        self.0 = z ^ (z >> 29);
    }
}
fn mix(a: u64, b: u64, c: u64) -> u64 {
    let mut z = a.wrapping_mul(0x9E37_79B9_7F4A_7C15)
        ^ b.rotate_left(29).wrapping_mul(0xBF58_476D_1CE4_E5B9)
        ^ c.wrapping_mul(0x94D0_49BB_1331_11EB);
    z = (z ^ (z >> 31)).wrapping_mul(0xD6E8_FEB8_6659_FD93);
    z ^ (z >> 29)
}

#[derive(Clone, Copy)]
pub enum Leaf<'a> {
    /// Play random moves to the end.
    Rollout,
    /// The direct student's prior with conventional random leaf playouts.
    Prior(&'a CompiledPolicy),
    /// The learned value of the leaf: one evaluation.
    Value(&'a Compiled),
    /// The learned value after each move from the leaf: one evaluation per
    /// move, which also orders the moves.
    Lookahead(&'a Compiled),
    /// The same, and the value of the leaf is half that and half a random
    /// playout, so that an error of the learned value can be found out.
    Mixed(&'a Compiled),
    /// The learned value of the leaf, and the learned policy orders its
    /// moves: one evaluation, and nothing is played ahead.
    Policy(&'a Compiled, &'a CompiledPolicy),
    /// The learned value after each move, and the learned policy orders them.
    Ordered(&'a Compiled, &'a CompiledPolicy),
}

#[derive(Clone, Copy, Debug)]
pub struct Config {
    pub sims: u32,
    /// Exploration constant.
    pub c: f64,
    /// Share positions reached by different orders of moves.
    pub share: bool,
    /// Temperature of the prior from looking ahead.
    pub tau: f64,
    /// With a policy and no look ahead: how much worse than its position a
    /// move is taken to be before it was tried.
    pub doubt: f64,
    /// Prove values where the search has seen enough: a position is won if
    /// one move leads to a lost one, and has the best value of its moves once
    /// all of them are proved. A proved position is not searched again.
    pub prove: bool,
    /// Noise in the chances of the moves from the root, as in AlphaZero, so
    /// that self-play looks at moves its policy thinks little of.
    pub noise: Option<Noise>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Noise {
    /// What part of the chances is noise.
    pub share: f64,
    /// Concentration of the Dirichlet distribution: small numbers give nearly
    /// everything to one move, large ones the same to each.
    pub alpha: f64,
}
impl Config {
    pub fn new(sims: u32) -> Config {
        Config {
            sims,
            c: 1.4,
            share: true,
            tau: 0.5,
            doubt: 0.2,
            prove: false,
            noise: None,
        }
    }
}

const NONE: u32 = u32::MAX;
struct Edge {
    mv: u8,
    n: u32,
    w: f64,
    prior: f64,
    q0: f64,
    child: u32,
}
struct Node {
    state: State,
    path: u64,
    n: u32,
    terminal: Option<f64>,
    /// 1, 0 or -1 once proved, UNKNOWN before.
    proved: i8,
    edges: Vec<Edge>,
    /// Where the matches of this position begin in `Search::matches`.
    matches: u32,
}
const UNKNOWN: i8 = 2;

pub struct Search<'a> {
    pub game: Game,
    pub leaf: Leaf<'a>,
    pub cfg: Config,
    nodes: Vec<Node>,
    index: HashMap<(u64, u64, u64), u32, BuildHasherDefault<Plain>>,
    pub rng: Rng,
    /// Simulations so far, model evaluations and moves played in playouts.
    pub sims: u64,
    pub evals: u64,
    pub playout_moves: u64,
    trail: Vec<(u32, u32)>,
    /// For positions that were looked ahead from: the matches of every term
    /// as the player to move sees it, then with the sides exchanged.
    matches: Vec<u8>,
    scratch: Vec<u8>,
}

impl<'a> Search<'a> {
    pub fn new(game: Game, root: State, leaf: Leaf<'a>, cfg: Config, rng: Rng) -> Self {
        let mut s = Search {
            game,
            leaf,
            cfg,
            nodes: vec![],
            index: HashMap::default(),
            rng,
            sims: 0,
            evals: 0,
            playout_moves: 0,
            trail: vec![],
            matches: vec![],
            scratch: vec![],
        };
        let path = if cfg.share { 0 } else { 1 };
        s.node(root, path);
        s
    }
    fn node(&mut self, state: State, path: u64) -> u32 {
        let key = (state.mine, state.theirs, path);
        if let Some(&i) = self.index.get(&key) {
            return i;
        }
        let i = self.nodes.len() as u32;
        let terminal = self.game.outcome(&state);
        self.nodes.push(Node {
            state,
            path,
            n: 0,
            terminal,
            proved: terminal.map(|v| v as i8).unwrap_or(UNKNOWN),
            edges: vec![],
            matches: NONE,
        });
        self.index.insert(key, i);
        i
    }
    pub fn nodes(&self) -> usize {
        self.nodes.len()
    }
    fn playout(&mut self, from: State) -> f64 {
        let mut s = from;
        let mut sign = 1.0;
        loop {
            if let Some(v) = self.game.outcome(&s) {
                return sign * v;
            }
            let moves = self.game.moves(&s);
            s = self
                .game
                .play(&s, moves.m[self.rng.below(moves.n as usize)]);
            self.playout_moves += 1;
            sign = -sign;
        }
    }
    /// Find the matches of a position, from those of the position before it
    /// where they are known. Returns where they are with the sides exchanged.
    fn match_terms(&mut self, at: u32, model: &Compiled) -> std::ops::Range<usize> {
        let n = model.terms();
        let state = self.nodes[at as usize].state;
        let start = self.matches.len();
        self.scratch.resize(n, 0);
        self.matches.resize(start + 2 * n, 0);
        self.nodes[at as usize].matches = start as u32;
        let (old, new) = self.matches.split_at_mut(start);
        let (own, turned) = new.split_at_mut(n);
        let parent = self.trail.last().map(|t| &self.nodes[t.0 as usize]);
        match parent.filter(|p| p.matches != NONE) {
            Some(p) => {
                // What was mine is theirs after the move.
                let landing = state.theirs & !p.state.mine;
                let from = p.matches as usize;
                own.copy_from_slice(&old[from + n..from + 2 * n]);
                turned.copy_from_slice(&old[from..from + n]);
                model.fill(own, &state, landing, Side::Theirs);
                model.fill(turned, &state.turned(), landing, Side::Mine);
            }
            None => {
                model.counts(&state, own);
                model.counts(&state.turned(), turned);
            }
        }
        start + n..start + 2 * n
    }
    /// Give a leaf its moves, and return its value for the player to move.
    fn expand(&mut self, at: u32) -> f64 {
        let state = self.nodes[at as usize].state;
        let moves = self.game.moves(&state);
        let mut edges: Vec<Edge> = moves
            .as_slice()
            .iter()
            .map(|&mv| Edge {
                mv,
                n: 0,
                w: 0.0,
                prior: 0.0,
                q0: 0.0,
                child: NONE,
            })
            .collect();
        let value = match self.leaf {
            Leaf::Rollout | Leaf::Prior(_) => self.playout(state),
            Leaf::Value(model) => {
                self.evals += 1;
                model.value(&state)
            }
            Leaf::Policy(model, _) => {
                self.evals += 1;
                let value = model.value(&state);
                for e in &mut edges {
                    e.q0 = value - self.cfg.doubt;
                }
                value
            }
            Leaf::Lookahead(model) | Leaf::Mixed(model) | Leaf::Ordered(model, _) => {
                let mut best = f64::NEG_INFINITY;
                let turned = self.match_terms(at, model);
                for e in &mut edges {
                    let child = self.game.play(&state, e.mv);
                    let v = match self.game.outcome(&child) {
                        Some(v) => v,
                        None => {
                            self.evals += 1;
                            model
                                .raw_after(
                                    &self.matches[turned.clone()],
                                    &state,
                                    child.theirs & !state.mine,
                                    &mut self.scratch,
                                )
                                .tanh()
                        }
                    };
                    e.q0 = -v;
                    best = best.max(e.q0);
                }
                match self.leaf {
                    Leaf::Mixed(_) => 0.5 * best + 0.5 * self.playout(state),
                    _ => best,
                }
            }
        };
        self.nodes[at as usize].edges = edges;
        value
    }
    /// Give the moves of a position their chances. That waits until the
    /// position is visited again, because most never are.
    fn order(&mut self, at: u32) {
        let Node { state, edges, .. } = &mut self.nodes[at as usize];
        match self.leaf {
            Leaf::Prior(policy) | Leaf::Policy(_, policy) | Leaf::Ordered(_, policy) => {
                for e in edges.iter_mut() {
                    e.prior = policy.raw(state, self.game.landing(state, e.mv));
                }
            }
            _ => {
                for e in edges.iter_mut() {
                    e.prior = e.q0 / self.cfg.tau;
                }
            }
        }
        let mut chance = [0.0; Moves::MOST];
        let chance = &mut chance[..edges.len()];
        for (c, e) in chance.iter_mut().zip(edges.iter()) {
            *c = e.prior;
        }
        softmax(chance);
        for (c, e) in chance.iter().zip(edges.iter_mut()) {
            e.prior = *c;
        }
        if let (0, Some(noise)) = (at, self.cfg.noise) {
            let mut draws = [0.0; Moves::MOST];
            let draws = &mut draws[..edges.len()];
            self.rng.dirichlet(noise.alpha, draws);
            for (d, e) in draws.iter().zip(edges) {
                e.prior = (1.0 - noise.share) * e.prior + noise.share * d;
            }
        }
    }
    fn select(&mut self, at: u32) -> u32 {
        let guided = !matches!(self.leaf, Leaf::Rollout | Leaf::Value(_));
        if guided && self.nodes[at as usize].edges[0].prior == 0.0 {
            self.order(at);
        }
        let node = &self.nodes[at as usize];
        let total = node.n.max(1) as f64;
        if guided {
            let root = total.sqrt();
            let (mut best, mut pick) = (f64::NEG_INFINITY, 0);
            for (i, e) in node.edges.iter().enumerate() {
                let score = (e.w + e.q0) / (e.n as f64 + 1.0)
                    + self.cfg.c * e.prior * root / (1.0 + e.n as f64);
                if score > best {
                    (best, pick) = (score, i);
                }
            }
            return pick as u32;
        }
        let fresh = node.edges.iter().filter(|e| e.n == 0).count();
        if fresh > 0 {
            let mut k = self.rng.below(fresh);
            for (i, e) in self.nodes[at as usize].edges.iter().enumerate() {
                if e.n == 0 {
                    if k == 0 {
                        return i as u32;
                    }
                    k -= 1;
                }
            }
        }
        let log = total.ln();
        let (mut best, mut pick) = (f64::NEG_INFINITY, 0);
        for (i, e) in node.edges.iter().enumerate() {
            let score = e.w / e.n as f64 + self.cfg.c * (log / e.n as f64).sqrt();
            if score > best {
                (best, pick) = (score, i);
            }
        }
        pick as u32
    }
    pub fn simulate(&mut self) {
        self.trail.clear();
        let mut at = 0u32;
        let mut value;
        loop {
            if let Some(v) = self.nodes[at as usize].terminal {
                value = v;
                break;
            }
            if self.cfg.prove && self.nodes[at as usize].proved != UNKNOWN {
                value = self.nodes[at as usize].proved as f64;
                break;
            }
            if self.nodes[at as usize].edges.is_empty() {
                value = self.expand(at);
                break;
            }
            let e = self.select(at);
            self.trail.push((at, e));
            let edge = &self.nodes[at as usize].edges[e as usize];
            at = if edge.child != NONE {
                edge.child
            } else {
                let node = &self.nodes[at as usize];
                let state = self.game.play(&node.state, edge.mv);
                let path = if self.cfg.share {
                    0
                } else {
                    mix(node.path, edge.mv as u64 + 1, 7) | 1
                };
                let (from, child) = (at, self.node(state, path));
                self.nodes[from as usize].edges[e as usize].child = child;
                child
            };
        }
        self.nodes[at as usize].n += 1;
        for &(node, e) in self.trail.iter().rev() {
            value = -value;
            let node = &mut self.nodes[node as usize];
            node.n += 1;
            let edge = &mut node.edges[e as usize];
            edge.n += 1;
            edge.w += value;
        }
        if self.cfg.prove {
            for k in (0..self.trail.len()).rev() {
                if !self.try_prove(self.trail[k].0) {
                    break;
                }
            }
        }
        self.sims += 1;
    }
    /// Prove a position from its moves, if they allow it.
    fn try_prove(&mut self, at: u32) -> bool {
        let node = &self.nodes[at as usize];
        if node.proved != UNKNOWN {
            return true;
        }
        let (mut all, mut best) = (!node.edges.is_empty(), -1i8);
        for e in &node.edges {
            let p = if e.child == NONE {
                UNKNOWN
            } else {
                self.nodes[e.child as usize].proved
            };
            if p == UNKNOWN {
                all = false;
            } else {
                best = best.max(-p);
            }
        }
        if best == 1 || all {
            self.nodes[at as usize].proved = best;
            return true;
        }
        false
    }
    /// The proved value of the root, if there is one.
    pub fn root_proved(&self) -> Option<f64> {
        (self.nodes[0].proved != UNKNOWN).then(|| self.nodes[0].proved as f64)
    }
    /// Every unfinished position below the root whose value was proved.
    pub fn proved(&self) -> Vec<(State, f64)> {
        self.nodes[1..]
            .iter()
            .filter(|n| n.terminal.is_none() && n.proved != UNKNOWN)
            .map(|n| (n.state, n.proved as f64))
            .collect()
    }
    /// Search until the configured number of simulations has been done in all.
    pub fn run(&mut self) {
        while self.sims < self.cfg.sims as u64 {
            self.simulate();
        }
    }
    /// For each move from the root: visits and mean reward.
    pub fn moves(&self) -> Vec<(u8, u32, f64)> {
        self.nodes[0]
            .edges
            .iter()
            .map(|e| (e.mv, e.n, if e.n == 0 { e.q0 } else { e.w / e.n as f64 }))
            .collect()
    }
    /// The most visited move and its mean reward. Ties go to the better
    /// reward, then to the first.
    pub fn best(&self) -> (u8, f64) {
        let mut best = (0u8, 0u32, f64::NEG_INFINITY);
        for (mv, n, q) in self.moves() {
            if n > best.1 || (n == best.1 && q > best.2) {
                best = (mv, n, q);
            }
        }
        (best.0, best.2)
    }
    /// The part of the search that was visited most, as branches from the
    /// root: the moves that lead there, visits, and mean reward for the player
    /// who made the last of them. Parents come before their children.
    pub fn branches(&self, limit: usize) -> Vec<(Vec<u8>, u32, f64)> {
        let mut heap = std::collections::BinaryHeap::new();
        let mut out: Vec<(Vec<u8>, u32, f64)> = vec![];
        let grow = |heap: &mut std::collections::BinaryHeap<_>, at: u32, path: &[u8]| {
            for (i, e) in self.nodes[at as usize].edges.iter().enumerate() {
                if e.n > 0 {
                    heap.push((e.n, std::cmp::Reverse((path.to_vec(), i)), at));
                }
            }
        };
        grow(&mut heap, 0, &[]);
        while let Some((n, std::cmp::Reverse((mut path, i)), at)) = heap.pop() {
            if out.len() == limit {
                break;
            }
            let e = &self.nodes[at as usize].edges[i];
            path.push(e.mv);
            if e.child != NONE {
                grow(&mut heap, e.child, &path);
            }
            out.push((path, n, e.w / n as f64));
        }
        out
    }
    /// The moves that the search expects, by visits.
    pub fn line(&self) -> Vec<u8> {
        let (mut at, mut out) = (0u32, vec![]);
        while let Some(e) = self.nodes[at as usize]
            .edges
            .iter()
            .filter(|e| e.n > 0)
            .max_by(|a, b| {
                (a.n, a.w / a.n as f64)
                    .partial_cmp(&(b.n, b.w / b.n as f64))
                    .unwrap()
            })
        {
            out.push(e.mv);
            if e.child == NONE {
                break;
            }
            at = e.child;
        }
        out
    }
    pub fn dump(&self) -> SearchDump {
        let root = self.nodes[0].state;
        SearchDump {
            game: self.game.name.to_string(),
            rng: self.rng.0,
            sims: self.sims,
            root: (root.mine, root.theirs),
            nodes: (self.nodes.iter())
                .map(|n| DumpNode {
                    mine: n.state.mine,
                    theirs: n.state.theirs,
                    path: n.path,
                    n: n.n,
                    edges: n
                        .edges
                        .iter()
                        .map(|e| DumpEdge {
                            mv: e.mv,
                            n: e.n,
                            w: e.w,
                            prior: e.prior,
                            q0: e.q0,
                        })
                        .collect(),
                })
                .collect(),
        }
    }
    /// Take up a stored search where it stopped.
    pub fn restore(game: Game, leaf: Leaf<'a>, cfg: Config, dump: &SearchDump) -> Self {
        let mut s = Search {
            game,
            leaf,
            cfg,
            nodes: vec![],
            index: HashMap::default(),
            rng: Rng(dump.rng),
            sims: dump.sims,
            evals: 0,
            playout_moves: 0,
            trail: vec![],
            matches: vec![],
            scratch: vec![],
        };
        for n in &dump.nodes {
            let i = s.node(
                State {
                    mine: n.mine,
                    theirs: n.theirs,
                },
                n.path,
            );
            let node = &mut s.nodes[i as usize];
            node.n = n.n;
            node.edges = n
                .edges
                .iter()
                .map(|e| Edge {
                    mv: e.mv,
                    n: e.n,
                    w: e.w,
                    prior: e.prior,
                    q0: e.q0,
                    child: NONE,
                })
                .collect();
        }
        s
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::{C4, TTT};

    #[test]
    fn a_restored_search_goes_on_as_if_never_stopped() {
        for game in [TTT, C4] {
            for share in [true, false] {
                let cfg = Config {
                    share,
                    ..Config::new(3000)
                };
                let mut whole = Search::new(game, game.start(), Leaf::Rollout, cfg, Rng::new(5));
                whole.run();
                let mut half = Search::new(
                    game,
                    game.start(),
                    Leaf::Rollout,
                    Config { sims: 1500, ..cfg },
                    Rng::new(5),
                );
                half.run();
                let mut rest = Search::restore(game, Leaf::Rollout, cfg, &half.dump());
                rest.run();
                assert_eq!(whole.dump(), rest.dump());
            }
        }
    }
    #[test]
    fn search_finds_a_win_in_one() {
        // X X . / O O . / . . .  with X to move.
        let g = TTT;
        let s = State {
            mine: g.bit(0, 2) | g.bit(1, 2),
            theirs: g.bit(0, 1) | g.bit(1, 1),
        };
        let mut search = Search::new(g, s, Leaf::Rollout, Config::new(500), Rng::new(1));
        search.run();
        assert_eq!(search.best().0, (2 * 3 + 2) as u8);
    }
}
