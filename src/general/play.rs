//! Search, games against itself, and matches without search.
use super::grow::Lesson;
use super::mind::{Mind, Ready};
use super::{Move, Rules};
use crate::par;
use crate::policy::softmax;
use crate::rng::Rng;
use std::collections::{HashMap, HashSet};

/// Exploration.
const C: f64 = 1.4;
struct Edge {
    mv: Move,
    n: u32,
    w: f64,
    chance: f64,
    child: Option<u32>,
}
struct Node<S> {
    s: S,
    n: u32,
    end: Option<f64>,
    edges: Vec<Edge>,
    ordered: bool,
}
/// A tree search. The patterns say where to look first, and random games say
/// what came of it, so the rules are all that it starts with.
pub struct Search<'a, R: Rules> {
    g: &'a R,
    mind: Option<&'a Ready>,
    nodes: Vec<Node<R::State>>,
    index: HashMap<R::State, u32>,
    moves: Vec<Move>,
}
impl<'a, R: Rules> Search<'a, R> {
    pub fn new(g: &'a R, mind: Option<&'a Ready>, s: &R::State) -> Search<'a, R> {
        let mut out = Search {
            g,
            mind,
            nodes: vec![],
            index: HashMap::new(),
            moves: vec![],
        };
        out.node(s.clone());
        out
    }
    fn node(&mut self, s: R::State) -> u32 {
        if let Some(&i) = self.index.get(&s) {
            return i;
        }
        let i = self.nodes.len() as u32;
        self.index.insert(s.clone(), i);
        self.nodes.push(Node {
            end: self.g.outcome(&s),
            s,
            n: 0,
            edges: vec![],
            ordered: false,
        });
        i
    }
    fn playout(&mut self, at: u32, rng: &mut Rng) -> f64 {
        let (mut s, mut sign) = (self.nodes[at as usize].s.clone(), 1.0);
        loop {
            if let Some(v) = self.g.outcome(&s) {
                return sign * v;
            }
            self.g.moves(&s, &mut self.moves);
            s = self.g.play(&s, self.moves[rng.below(self.moves.len())]);
            sign = -sign;
        }
    }
    fn select(&mut self, at: u32) -> usize {
        let node = &mut self.nodes[at as usize];
        if !node.ordered {
            node.ordered = true;
            let moves: Vec<Move> = node.edges.iter().map(|e| e.mv).collect();
            let mut p = match self.mind {
                Some(m) => m.scores(self.g, &node.s, &moves, 1),
                None => vec![0.0; moves.len()],
            };
            softmax(&mut p);
            for (e, p) in node.edges.iter_mut().zip(p) {
                e.chance = p;
            }
        }
        let root = (node.n.max(1) as f64).sqrt();
        let score = |e: &Edge| (e.w + C * e.chance * root) / (e.n as f64 + 1.0);
        let mut best = (f64::NEG_INFINITY, 0);
        for (i, e) in node.edges.iter().enumerate() {
            let v = score(e);
            if v > best.0 {
                best = (v, i);
            }
        }
        best.1
    }
    pub fn run(&mut self, sims: u32, rng: &mut Rng) {
        let mut trail = vec![];
        for _ in 0..sims {
            trail.clear();
            let mut at = 0;
            let mut v = loop {
                if let Some(v) = self.nodes[at as usize].end {
                    break v;
                }
                // Games that can repeat a position must come to an end.
                if trail.len() > 4 * self.g.cells() {
                    break 0.0;
                }
                if self.nodes[at as usize].edges.is_empty() {
                    self.g.moves(&self.nodes[at as usize].s, &mut self.moves);
                    let edge = |&mv: &Move| Edge {
                        mv,
                        n: 0,
                        w: 0.0,
                        chance: 0.0,
                        child: None,
                    };
                    self.nodes[at as usize].edges = self.moves.iter().map(edge).collect();
                    break self.playout(at, rng);
                }
                let e = self.select(at);
                trail.push((at, e));
                let edge = &self.nodes[at as usize].edges[e];
                at = match edge.child {
                    Some(c) => c,
                    None => {
                        let s = self.g.play(&self.nodes[at as usize].s, edge.mv);
                        let c = self.node(s);
                        self.nodes[at as usize].edges[e].child = Some(c);
                        c
                    }
                };
            };
            self.nodes[at as usize].n += 1;
            for &(at, e) in trail.iter().rev() {
                v = -v;
                let node = &mut self.nodes[at as usize];
                node.n += 1;
                node.edges[e].n += 1;
                node.edges[e].w += v;
            }
        }
    }
    /// The moves from the root and how often each was tried.
    pub fn visits(&self) -> (Vec<Move>, Vec<u32>) {
        let e = &self.nodes[0].edges;
        (
            e.iter().map(|e| e.mv).collect(),
            e.iter().map(|e| e.n).collect(),
        )
    }
}
pub fn best(moves: &[Move], visits: &[u32]) -> Move {
    let most = visits.iter().max().unwrap();
    moves[visits.iter().position(|n| n == most).unwrap()]
}

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub games: usize,
    pub sims: u32,
    /// Moves that are drawn in proportion to the search, and after those the
    /// chance of a random one.
    pub warm: usize,
    pub wander: f64,
    pub threads: usize,
}
/// What the search of a player says about the positions of its own games. A
/// game that reaches a reserved position teaches nothing.
pub fn lessons<R: Rules>(
    g: &R,
    mind: &Mind,
    cfg: &Cfg,
    reserve: &HashSet<R::State>,
    seed: u64,
) -> Vec<Vec<Lesson<R::State>>> {
    let ready = (!mind.patterns.is_empty()).then(|| Ready::new(g, mind));
    let ids: Vec<u64> = (0..cfg.games as u64).collect();
    par::map(&ids, cfg.threads, |_, &i| {
        let (mut rng, mut s, mut out) = (Rng::of(seed, 31, i), g.start(), vec![]);
        while g.outcome(&s).is_none() {
            if reserve.contains(&s) {
                return vec![];
            }
            let mut search = Search::new(g, ready.as_ref(), &s);
            search.run(cfg.sims, &mut rng);
            let (moves, n) = search.visits();
            let total: u32 = n.iter().sum();
            let m = if rng.unit() < cfg.wander {
                moves[rng.below(moves.len())]
            } else if out.len() < cfg.warm {
                let mut k = rng.below(total as usize) as u32;
                let at = n.iter().position(|&n| {
                    let here = k < n;
                    k = k.saturating_sub(n);
                    here
                });
                moves[at.unwrap()]
            } else {
                best(&moves, &n)
            };
            let share = n.iter().map(|&n| n as f32 / total as f32).collect();
            let next = g.play(&s, m);
            out.push(Lesson { s, moves, share });
            s = next;
        }
        out
    })
}
/// The points of `a` against `b` from so many random openings, each with both
/// sides, and how many openings were played. Neither player searches.
#[allow(clippy::too_many_arguments)]
pub fn duel<R: Rules>(
    g: &R,
    a: &Ready,
    b: &Ready,
    pairs: usize,
    opening: usize,
    reserve: &HashSet<R::State>,
    seed: u64,
    threads: usize,
) -> (f64, usize) {
    let ids: Vec<u64> = (0..pairs as u64).collect();
    let all = par::map(&ids, threads, |_, &i| {
        let (mut rng, mut s, mut moves) = (Rng::of(seed, 32, i), g.start(), vec![]);
        // One ply more in half of them, so that both begin equally often.
        for _ in 0..opening + (i % 2) as usize {
            g.moves(&s, &mut moves);
            let next = g.play(&s, moves[rng.below(moves.len())]);
            if g.outcome(&next).is_some() {
                break;
            }
            s = next;
        }
        let mut points = 0.0;
        for first in [true, false] {
            let (mut s, mut mine, mut left) = (s.clone(), first, 4 * g.cells());
            points += loop {
                if reserve.contains(&s) {
                    return None;
                }
                if let Some(v) = g.outcome(&s) {
                    break 0.5 + 0.5 * if mine { v } else { -v };
                }
                left -= 1;
                if left == 0 {
                    break 0.5;
                }
                let m = if mine { a } else { b }.choose(g, &s);
                (s, mine) = (g.play(&s, m), !mine);
            };
        }
        Some(points / 2.0)
    });
    let played: Vec<f64> = all.into_iter().flatten().collect();
    (
        played.iter().sum::<f64>() / played.len().max(1) as f64,
        played.len(),
    )
}
