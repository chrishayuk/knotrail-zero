//! A graph prepared once and run many times. An experiment, outside Knotrail.
//!
//! The plan is read from a commit and never changes: operations are numbered
//! densely in an order in which every input comes first, and the uses and the
//! readers of each lie side by side. A state holds one value per operation and
//! follows changed inputs through the plan, no further than values change.
//!
//! What a session of Knotrail does and this does not: name how a result came
//! about, remember or share results, keep ticks and evidence, wait, choose
//! inputs while running, bound the work, refuse, or save. So a difference in
//! cost is not all waste.
use crate::knot::{say, OUTPUT};
use knotrail::{
    ordered2::{Graph, Value},
    Id,
};
use std::collections::HashMap;

/// An operation with its declaration read already.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Op {
    /// Given from outside.
    Cell,
    /// 1 if every input is in the set that its use accepts, otherwise 0.
    Match,
    /// The weight times the number of inputs that are not 0.
    Term(f64),
    /// The bias and all inputs, added in order.
    Sum(f64),
    Nothing,
}
#[derive(Clone, Copy)]
struct Use {
    source: u32,
    mask: u32,
}
pub struct Plan {
    ids: Vec<Id>,
    ops: Vec<Op>,
    /// The longest way from an operation without inputs.
    level: Vec<u32>,
    levels: usize,
    uses: Vec<Use>,
    uses_from: Vec<u32>,
    readers: Vec<u32>,
    readers_from: Vec<u32>,
    place: HashMap<Id, u32>,
    output: usize,
}
impl Plan {
    /// Read a commit of the evaluator.
    pub fn new(graph: &Graph<'_>) -> Result<Self, String> {
        let nodes = graph.nodes().map_err(say)?;
        let rows = graph.rows().map_err(say)?;
        let mut inputs: HashMap<Id, Vec<(Id, u32)>> = HashMap::new();
        let mut ops = HashMap::new();
        for node in &nodes {
            let float = |name: &str| match node.record.get(name) {
                Some(Value::Float(v)) => Ok(v),
                Some(Value::Uint(v)) => Ok(f64::from_bits(v)),
                other => Err(format!("{name} is {other:?}")),
            };
            let op = match node.record.label {
                "Cell" => Op::Cell,
                "Match" => Op::Match,
                "Term" => Op::Term(float("weight")?),
                "Output" => Op::Sum(float("bias")?),
                "Board" => Op::Nothing,
                other => return Err(format!("unknown operation {other}")),
            };
            let mut row = vec![];
            for u in rows.row(node.id).map_err(say)?.uses() {
                let mask = match u.record.get("mask") {
                    Some(Value::Uint(m)) => m as u32,
                    None if op != Op::Match => 0,
                    other => return Err(format!("mask is {other:?}")),
                };
                row.push((u.target, mask));
            }
            ops.insert(node.id, op);
            inputs.insert(node.id, row);
        }
        // Levels by repeated relaxation. The graph is three uses deep.
        let mut level: HashMap<Id, u32> = nodes.iter().map(|n| (n.id, 0)).collect();
        for round in 0.. {
            if round > nodes.len() {
                return Err("the graph has a cycle".into());
            }
            let mut is_done = true;
            for n in &nodes {
                let new = inputs[&n.id]
                    .iter()
                    .map(|(s, _)| level[s] + 1)
                    .max()
                    .unwrap_or(0);
                if level[&n.id] != new {
                    level.insert(n.id, new);
                    is_done = false;
                }
            }
            if is_done {
                break;
            }
        }
        let mut ids: Vec<Id> = nodes.iter().map(|n| n.id).collect();
        ids.sort_by_key(|id| (level[id], *id));
        let place: HashMap<Id, u32> = ids
            .iter()
            .enumerate()
            .map(|(i, id)| (*id, i as u32))
            .collect();
        let (mut uses, mut uses_from) = (vec![], vec![0]);
        let mut read_by = vec![vec![]; ids.len()];
        for (i, id) in ids.iter().enumerate() {
            for (source, mask) in &inputs[id] {
                let source = place[source];
                uses.push(Use {
                    source,
                    mask: *mask,
                });
                if read_by[source as usize].last() != Some(&(i as u32)) {
                    read_by[source as usize].push(i as u32);
                }
            }
            uses_from.push(uses.len() as u32);
        }
        let (mut readers, mut readers_from) = (vec![], vec![0]);
        for r in read_by {
            readers.extend(r);
            readers_from.push(readers.len() as u32);
        }
        let level: Vec<u32> = ids.iter().map(|id| level[id]).collect();
        Ok(Plan {
            output: *place.get(&OUTPUT).ok_or("no output")? as usize,
            ops: ids.iter().map(|id| ops[id]).collect(),
            levels: level.iter().max().map_or(0, |l| *l as usize + 1),
            level,
            uses,
            uses_from,
            readers,
            readers_from,
            place,
            ids,
        })
    }
    pub fn ids(&self) -> &[Id] {
        &self.ids
    }
    pub fn place(&self, id: Id) -> usize {
        self.place[&id] as usize
    }
    /// Memory of the plan and of one state, without what holds a queue.
    pub fn bytes(&self) -> (usize, usize) {
        let n = self.ids.len();
        (
            n * (8 + 16 + 4 + 4 + 4) + self.uses.len() * 8 + self.readers.len() * 4,
            n * 9,
        )
    }
    #[inline]
    fn run(&self, i: usize, values: &[f64]) -> f64 {
        let uses = &self.uses[self.uses_from[i] as usize..self.uses_from[i + 1] as usize];
        match self.ops[i] {
            Op::Cell | Op::Nothing => values[i],
            Op::Match => uses
                .iter()
                .all(|u| values[u.source as usize] as u32 & u.mask != 0)
                as u32 as f64,
            Op::Term(weight) => {
                weight
                    * uses
                        .iter()
                        .filter(|u| values[u.source as usize] != 0.0)
                        .count() as f64
            }
            Op::Sum(bias) => uses
                .iter()
                .fold(bias, |sum, u| sum + values[u.source as usize]),
        }
    }
}
/// One value for every operation of a plan. Several states can share a plan.
#[derive(Clone)]
pub struct State {
    values: Vec<f64>,
    is_queued: Vec<bool>,
    queue: Vec<Vec<u32>>,
    undo: Vec<(u32, f64)>,
    /// Operations looked at, changed inputs included.
    pub examined: u64,
}
impl State {
    /// Run everything once, with every input 0.
    pub fn new(plan: &Plan) -> Self {
        let mut values = vec![0.0; plan.ids.len()];
        for i in 0..values.len() {
            values[i] = plan.run(i, &values);
        }
        State {
            values,
            is_queued: vec![false; plan.ids.len()],
            queue: vec![vec![]; plan.levels],
            undo: vec![],
            examined: 0,
        }
    }
    #[inline]
    fn put(&mut self, plan: &Plan, i: usize, value: f64) {
        self.examined += 1;
        let old = self.values[i];
        if old.to_bits() == value.to_bits() {
            return;
        }
        self.undo.push((i as u32, old));
        self.values[i] = value;
        for &r in &plan.readers[plan.readers_from[i] as usize..plan.readers_from[i + 1] as usize] {
            if !std::mem::replace(&mut self.is_queued[r as usize], true) {
                self.queue[plan.level[r as usize] as usize].push(r);
            }
        }
    }
    /// Give an input another value. Nothing follows until [`State::settle`].
    #[inline]
    pub fn set(&mut self, plan: &Plan, i: usize, value: f64) {
        self.put(plan, i, value);
    }
    /// Follow what was set, and give the output.
    #[inline]
    pub fn settle(&mut self, plan: &Plan) -> f64 {
        for level in 0..plan.levels {
            let mut now = std::mem::take(&mut self.queue[level]);
            for &i in &now {
                self.is_queued[i as usize] = false;
                let value = plan.run(i as usize, &self.values);
                self.put(plan, i as usize, value);
            }
            now.clear();
            self.queue[level] = now;
        }
        self.values[plan.output]
    }
    /// Keep what was done so far.
    pub fn keep(&mut self) {
        self.undo.clear();
    }
    /// Take back everything since the last [`State::keep`].
    #[inline]
    pub fn take_back(&mut self) {
        while let Some((i, old)) = self.undo.pop() {
            self.values[i as usize] = old;
        }
    }
    pub fn value(&self, i: usize) -> f64 {
        self.values[i]
    }
}
