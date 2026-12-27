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
use crate::dump::{DumpEdge, DumpNode, SearchDump};
use crate::game::{Game, State};
use crate::model::{Model, Pred, Template, Term};
use knotrail::{compute::*, ordered2::*, pin, Id, Pin};
use std::collections::HashMap;
use std::path::{Path, PathBuf};

pub const BRANCH: &str = "main";
/// The occurrence that says which game the graph is for.
pub const BOARD: Id = 900;
pub const OUTPUT: Id = 1000;
/// Terms, matches and uses get their numbers from here on.
const FIRST: Id = 2000;
/// The kind of the notes that say why a commit was published.
pub const NOTE: &str = "knotrail-zero.why";

pub fn say<E: std::fmt::Debug>(e: E) -> String {
    format!("{e:?}")
}
pub fn hex(p: &Pin) -> String {
    p.iter().map(|b| format!("{b:02x}")).collect()
}
fn body(label: &str, properties: &[(&str, Value<'_>)]) -> Result<Body, String> {
    Body::new(label, 1, properties).map_err(say)
}
fn uint(r: &Record<'_>, name: &str) -> Result<u64, String> {
    match r.get(name) {
        Some(Value::Uint(v)) => Ok(v),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
fn float(r: &Record<'_>, name: &str) -> Result<f64, String> {
    match r.get(name) {
        Some(Value::Float(v)) => Ok(v),
        // A value that is not finite is kept as its bits.
        Some(Value::Uint(v)) => Ok(f64::from_bits(v)),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
fn text<'a>(r: &Record<'a>, name: &str) -> Result<&'a str, String> {
    match r.get(name) {
        Some(Value::Text(v)) => Ok(v),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
/// Knotrail stores only finite numbers as floats.
fn number<'a>(v: f64) -> Value<'a> {
    if v.is_finite() {
        Value::Float(v)
    } else {
        Value::Uint(v.to_bits())
    }
}

/// The arithmetic of the evaluation. Knotrail decides what runs.
pub struct Ops;
impl Operations for Ops {
    type Value = f64;
    type Error = String;
    fn version(&self) -> Pin {
        pin(b"knotrail-zero evaluation 1")
    }
    fn identity(&self, value: &f64) -> Pin {
        pin(&value.to_bits().to_le_bytes())
    }
    fn dependence(&self, _use: &Outgoing<'_>, _target: &Occurrence<'_>) -> Dependence {
        Dependence::Value
    }
    fn run(&self, call: Call<'_, f64>) -> Result<f64, String> {
        let read = |i: &Input<'_, f64>| i.value().copied().ok_or(format!("{} has an input without a value", call.node.id));
        match call.node.record.label {
            "Cell" => call.observed.copied().ok_or(format!("cell {} was not observed", call.node.id)),
            "Match" => {
                for i in call.inputs {
                    let mask = uint(&i.edge.record, "mask")?;
                    // The first cell that fails decides, and the rest is not read.
                    if read(i)? as u64 & mask == 0 {
                        return Ok(0.0);
                    }
                }
                Ok(1.0)
            }
            "Term" => {
                let mut count = 0u32;
                for i in call.inputs {
                    count += (read(i)? != 0.0) as u32;
                }
                Ok(float(&call.node.record, "weight")? * count as f64)
            }
            "Output" => {
                let mut sum = float(&call.node.record, "bias")?;
                for i in call.inputs {
                    sum += read(i)?;
                }
                Ok(sum)
            }
            "Board" => Ok(0.0),
            other => Err(format!("unknown operation {other}")),
        }
    }
}

/// One term as it is stored.
struct Stored {
    id: Id,
    term: Term,
    matches: Vec<Id>,
}
fn preds_of(bytes: &[u8]) -> Result<Vec<Pred>, String> {
    if bytes.len() % 3 != 0 {
        return Err("a template of a wrong length".into());
    }
    Ok(bytes.chunks(3).map(|c| Pred { dy: c[0] as i8, dx: c[1] as i8, mask: c[2] }).collect())
}
fn bytes_of(t: &Template) -> Vec<u8> {
    t.preds.iter().flat_map(|p| [p.dy as u8, p.dx as u8, p.mask]).collect()
}
fn stored(g: &Graph<'_>) -> Result<(f64, Vec<Stored>), String> {
    let out = g.get(OUTPUT).map_err(say)?;
    let bias = float(&out.record, "bias")?;
    let mut terms = vec![];
    for u in g.row(OUTPUT).map_err(say)?.uses() {
        let node = g.get(u.target).map_err(say)?;
        let r = node.record;
        if r.label != "Term" {
            return Err(format!("the output uses a {}", r.label));
        }
        let preds = match r.get("preds") {
            Some(Value::Bytes(b)) => preds_of(b)?,
            other => return Err(format!("a term with the template {other:?}")),
        };
        let term = Term { template: Template { preds }, weight: float(&r, "weight")?, born: uint(&r, "born")? as u32 };
        let matches = g.row(u.target).map_err(say)?.uses().iter().map(|m| m.target).collect();
        terms.push(Stored { id: u.target, term, matches });
    }
    Ok((bias, terms))
}

/// One published commit and why it was published.
#[derive(Clone, Debug, PartialEq)]
pub struct Revision {
    pub commit: Pin,
    pub why: String,
}

/// The evaluator of one learner: the graph in memory and its repository.
pub struct Evaluator {
    pub game: Game,
    pub file: PathBuf,
    pub store: Store<'static>,
    pub repository: Repository,
    /// The commit that the branch main points at.
    pub tip: Pin,
    next: Id,
    /// Bytes of the segments published by this process.
    pub bytes: usize,
}
impl Evaluator {
    fn cell(&self, x: usize, y: usize) -> Id {
        (1 + y * self.game.w + x) as Id
    }
    /// A new repository with the cells of the board and an output that gives 0.
    pub fn create(file: &Path, game: &Game) -> Result<Self, String> {
        if game.cells() as Id >= BOARD {
            return Err("the board is too large".into());
        }
        let mut edits = vec![];
        let props = [("game", Value::Text(game.name)), ("w", Value::Uint(game.w as u64)), ("h", Value::Uint(game.h as u64))];
        edits.push(Edit::PutNode(BOARD, body("Board", &props)?));
        for y in 0..game.h {
            for x in 0..game.w {
                let props = [("x", Value::Uint(x as u64)), ("y", Value::Uint(y as u64))];
                edits.push(Edit::PutNode((1 + y * game.w + x) as Id, body("Cell", &props)?));
            }
        }
        let why = format!("created for {}", game.name);
        edits.push(Edit::PutNode(OUTPUT, output_body(0.0, FIRST, &why)?));
        let store = Store::new();
        let repository = Repository::create(file, Durability::System).map_err(say)?;
        let mut e = Evaluator { game: *game, file: file.to_path_buf(), store, repository, tip: [0; 32], next: FIRST, bytes: 0 };
        let first = commit(&e.store, &[], &edits).map_err(say)?;
        e.publish(first, &why)?;
        Ok(e)
    }
    /// Load a repository again. The game is read from the graph.
    pub fn open(file: &Path) -> Result<Self, String> {
        let repository = Repository::open(file, Durability::System).map_err(say)?;
        let store = repository.load(Verify::Now).map_err(say)?;
        let tip = repository.head(BRANCH).map_err(say)?.ok_or("the repository has no branch main")?;
        let (game, mut next) = {
            let g = Graph::open(&store, tip).map_err(say)?;
            let board = g.get(BOARD).map_err(say)?.record;
            let game = Game::by_name(text(&board, "game")?).ok_or("the graph is for an unknown game")?;
            if (uint(&board, "w")?, uint(&board, "h")?) != (game.w as u64, game.h as u64) {
                return Err("the graph is for a board of another size".into());
            }
            (game, uint(&g.get(OUTPUT).map_err(say)?.record, "next")?)
        };
        // A commit that was taken back can have used higher numbers than the tip.
        let mut at = tip;
        loop {
            let g = Graph::open(&store, at).map_err(say)?;
            next = next.max(uint(&g.get(OUTPUT).map_err(say)?.record, "next")?);
            match g.parents().map_err(say)?.first() {
                Some(p) => at = *p,
                None => break,
            }
        }
        Ok(Evaluator { game, file: file.to_path_buf(), store, repository, tip, next, bytes: 0 })
    }
    pub fn graph(&self, commit: Pin) -> Result<Graph<'_>, String> {
        Graph::open(&self.store, commit).map_err(say)
    }
    fn publish(&mut self, next: Commit, why: &str) -> Result<Pin, String> {
        self.bytes += next.segment().bytes().len();
        let note = Note { kind: NOTE.into(), data: format!("{} {why}", hex(&next.pin())).into_bytes() };
        self.repository.publish(BRANCH, &next, &[note]).map_err(say)?;
        self.tip = next.admit(&mut self.store).map_err(say)?;
        Ok(self.tip)
    }
    fn fresh(&mut self) -> Id {
        self.next += 1;
        self.next - 1
    }
    /// The edits that turn the tip into a graph of the model. A stored term
    /// with the same template keeps its occurrences, so that a session keeps
    /// its results: a changed weight is one changed declaration.
    fn edits(&mut self, model: &Model, why: &str) -> Result<Vec<Edit>, String> {
        let (_, old) = stored(&self.graph(self.tip)?)?;
        let mut taken = vec![false; old.len()];
        let mut edits = vec![];
        let mut ids = vec![];
        for t in &model.terms {
            let (preds, shape) = (bytes_of(&t.template), t.template.show());
            let props = [
                ("weight", number(t.weight)),
                ("born", Value::Uint(t.born as u64)),
                ("preds", Value::Bytes(&preds)),
                ("shape", Value::Text(&shape)),
            ];
            let found = (0..old.len()).find(|&i| !taken[i] && old[i].term.template == t.template);
            if let Some(i) = found {
                taken[i] = true;
                ids.push(old[i].id);
                if old[i].term.weight.to_bits() != t.weight.to_bits() || old[i].term.born != t.born {
                    edits.push(Edit::PutNode(old[i].id, body("Term", &props)?));
                }
                continue;
            }
            let mut row = vec![];
            for cells in t.template.placements(&self.game) {
                let m = self.fresh();
                let mut tests = vec![];
                for c in cells {
                    let test = body("TEST", &[("mask", Value::Uint(c.mask as u64))])?;
                    tests.push(EdgeDecl { id: self.fresh(), target: self.cell(c.x, c.y), port: 0, weight: 1.0, body: test });
                }
                edits.push(Edit::PutNode(m, body("Match", &[])?));
                edits.push(Edit::SetRow(m, tests));
                row.push(EdgeDecl { id: self.fresh(), target: m, port: 0, weight: 1.0, body: body("COUNT", &[])? });
            }
            let id = self.fresh();
            edits.push(Edit::PutNode(id, body("Term", &props)?));
            edits.push(Edit::SetRow(id, row));
            ids.push(id);
        }
        if ids.len() != old.len() || ids.iter().zip(&old).any(|(a, b)| *a != b.id) {
            let mut row = vec![];
            for id in &ids {
                row.push(EdgeDecl { id: self.fresh(), target: *id, port: 0, weight: 1.0, body: body("ADD", &[])? });
            }
            edits.push(Edit::SetRow(OUTPUT, row));
        }
        edits.push(Edit::PutNode(OUTPUT, output_body(model.bias, self.next, why)?));
        for (i, o) in old.iter().enumerate() {
            if !taken[i] {
                // A row goes before its owner.
                edits.push(Edit::SetRow(o.id, vec![]));
                edits.push(Edit::RemoveNode(o.id));
                for m in &o.matches {
                    edits.push(Edit::SetRow(*m, vec![]));
                    edits.push(Edit::RemoveNode(*m));
                }
            }
        }
        Ok(edits)
    }
    /// Make the graph compute the model: one commit, published on main with a
    /// note that says why.
    pub fn install(&mut self, model: &Model, why: &str) -> Result<Pin, String> {
        check(model)?;
        let edits = self.edits(model, why)?;
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        self.publish(next, why)
    }
    /// A candidate: a commit after the tip that is in the store in memory and
    /// not published. The tip stays what it was. Run a session at the commit
    /// that this returns.
    pub fn trial(&mut self, model: &Model) -> Result<Pin, String> {
        check(model)?;
        let edits = self.edits(model, "trial")?;
        let next = commit(&self.store, &[self.tip], &edits).map_err(say)?;
        next.admit(&mut self.store).map_err(say)
    }
    /// The model that a commit computes, read from the stored graph alone.
    pub fn model(&self, commit: Pin) -> Result<Model, String> {
        let (bias, terms) = stored(&self.graph(commit)?)?;
        Ok(Model { bias, terms: terms.into_iter().map(|s| s.term).collect() })
    }
    /// The model of the tip without one term.
    pub fn without(&self, index: usize) -> Result<Model, String> {
        let mut m = self.model(self.tip)?;
        if index >= m.terms.len() {
            return Err(format!("there is no term {index}"));
        }
        m.terms.remove(index);
        Ok(m)
    }
    /// Remove one term: one published commit.
    pub fn ablate(&mut self, index: usize) -> Result<Pin, String> {
        let before = self.model(self.tip)?;
        let m = self.without(index)?;
        self.install(&m, &format!("ablate term {index}: {}", before.terms[index].template.show()))
    }
    /// Take back one published commit with Knotrail's revert: a new published
    /// commit. Directly after the commit this gives the graph of before it,
    /// occurrence for occurrence. Later it is refused, because every install
    /// declares the output again.
    pub fn revert(&mut self, undone: Pin, why: &str) -> Result<Pin, String> {
        match revert(&self.store, self.tip, undone, 1 << 20).map_err(say)? {
            Merged::Clean(next) => self.publish(next, why),
            Merged::Conflicts(c) => Err(format!("cannot take the commit back: {c:?}")),
        }
    }
    /// The commits from the first to the tip, each with the note it was
    /// published with. The note comes from the repository, and from the output
    /// of the commit where the repository has none.
    pub fn history(&self) -> Result<Vec<Revision>, String> {
        let mut notes = HashMap::new();
        for data in self.repository.notes(NOTE).map_err(say)? {
            let s = String::from_utf8(data).map_err(say)?;
            if let Some((commit, why)) = s.split_once(' ') {
                notes.insert(commit.to_string(), why.to_string());
            }
        }
        let mut out = vec![];
        let mut at = self.tip;
        loop {
            let g = self.graph(at)?;
            let why = match notes.get(&hex(&at)) {
                Some(why) => why.clone(),
                None => text(&g.get(OUTPUT).map_err(say)?.record, "why")?.to_string(),
            };
            out.push(Revision { commit: at, why });
            match g.parents().map_err(say)?.first() {
                Some(p) => at = *p,
                None => break,
            }
        }
        out.reverse();
        Ok(out)
    }
    /// Occurrences and uses of a commit.
    pub fn counts(&self, commit: Pin) -> Result<(u64, u64), String> {
        self.graph(commit)?.counts().map_err(say)
    }
    /// Observations of all cells for one position, seen by the player to move.
    pub fn observation(&self, s: &State) -> Vec<(Id, f64)> {
        let mut out = Vec::with_capacity(self.game.cells());
        for y in 0..self.game.h {
            for x in 0..self.game.w {
                out.push((self.cell(x, y), self.game.content(s, x as i32, y as i32) as f64));
            }
        }
        out
    }
}
fn output_body(bias: f64, next: Id, why: &str) -> Result<Body, String> {
    body("Output", &[("bias", number(bias)), ("next", Value::Uint(next)), ("why", Value::Text(why))])
}
fn check(model: &Model) -> Result<(), String> {
    for (i, t) in model.terms.iter().enumerate() {
        if t.template.preds.len() > 21_000 {
            return Err(format!("term {i} is too large to store"));
        }
    }
    Ok(())
}

/// What one call of a session cost.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Cost {
    /// Operations examined, whether run or kept.
    pub examined: u64,
    /// Operations that ran.
    pub ran: u64,
}
/// A compute session over the evaluator: one position per tick.
pub struct Run {
    pub session: Session<Ops>,
    /// The commit that the session follows.
    pub at: Pin,
    /// The cost of the last call.
    pub last: Cost,
    /// The cost of all positions, and how many there were.
    pub total: Cost,
    pub positions: u64,
    /// Results of earlier ticks are given up every so many ticks. 0 keeps all.
    pub keep: u64,
}
impl Run {
    /// A session at any commit of the store: the tip, an earlier one or a
    /// trial. It follows a change only as far as values change, and keeps no
    /// provenance, which no use here reads.
    pub fn new(e: &Evaluator, commit: Pin) -> Result<Self, String> {
        let mut run = Run::tracing(e, commit)?;
        if !run.session.skip_provenance(&e.graph(commit)?).map_err(say)? {
            return Err("the graph has a cycle".into());
        }
        Ok(run)
    }
    /// The same with Knotrail's provenance of every result at every tick, so
    /// every operation is examined at every position.
    pub fn tracing(e: &Evaluator, commit: Pin) -> Result<Self, String> {
        let session = Session::new(Ops, &e.graph(commit)?, Options::DEFAULT).map_err(say)?;
        Ok(Run { session, at: commit, last: Cost::default(), total: Cost::default(), positions: 0, keep: 256 })
    }
    fn spent(&self) -> Cost {
        let s = self.session.spent();
        Cost { examined: s.logical.operations, ran: s.physical.operations }
    }
    /// Observe one position and give the output: Model::raw, bit for bit.
    pub fn raw(&mut self, e: &Evaluator, s: &State) -> Result<f64, String> {
        let g = e.graph(self.at)?;
        let tick = self.session.ticks();
        let seen = self.session.observe(&g, e.observation(s)).map(|_| ());
        self.last = self.spent();
        seen.map_err(say)?;
        self.total.examined += self.last.examined;
        self.total.ran += self.last.ran;
        self.positions += 1;
        let v = *self.session.value(tick, OUTPUT).ok_or("the output has no value")?;
        if self.keep > 0 && (tick + 1) % self.keep == 0 {
            self.session.release(&g, tick).map_err(say)?;
        }
        Ok(v)
    }
    /// The output at an earlier tick, if its result is still held.
    pub fn at_tick(&self, tick: u64) -> Option<f64> {
        self.session.value(tick, OUTPUT).copied()
    }
    /// Follow another commit of the same store, such as a trial, and later the
    /// tip again. Knotrail brings every tick of the session up to date, so the
    /// cost in last grows with the number of positions observed. For a long
    /// session a new Run at the other commit is cheaper.
    pub fn revise(&mut self, e: &Evaluator, commit: Pin) -> Result<(), String> {
        let done = self.session.revise(&e.graph(commit)?).map(|_| ());
        self.last = self.spent();
        done.map_err(say)?;
        self.at = commit;
        Ok(())
    }
}

// A search as a graph.

/// The occurrence that describes a stored search. Moves to positions that
/// are not stored use it too.
pub const SEARCH: Id = 1;
/// The occurrence of the first position. The others follow in order.
pub const NODES: Id = 2;
/// The use of move number slot of position number i is EDGES | i << 8 | slot.
pub const EDGES: Id = 1 << 40;

/// The edits that make a graph hold a search, given how many positions an
/// earlier save held.
pub fn search_edits(dump: &SearchDump, before: u64) -> Result<Vec<Edit>, String> {
    let game = Game::by_name(&dump.game);
    // Positions name occurrences only where every position is stored once.
    let shared = dump.nodes.iter().all(|n| n.path == 0);
    let mut place: HashMap<(u64, u64), Id> = HashMap::new();
    if shared {
        for (i, n) in dump.nodes.iter().enumerate() {
            place.entry((n.mine, n.theirs)).or_insert(NODES + i as Id);
        }
    }
    let mut edits = vec![];
    let props = [
        ("game", Value::Text(&dump.game)),
        ("rng", Value::Uint(dump.rng)),
        ("sims", Value::Uint(dump.sims)),
        ("root_mine", Value::Uint(dump.root.0)),
        ("root_theirs", Value::Uint(dump.root.1)),
        ("nodes", Value::Uint(dump.nodes.len() as u64)),
    ];
    edits.push(Edit::PutNode(SEARCH, body("Search", &props)?));
    for (i, n) in dump.nodes.iter().enumerate() {
        let id = NODES + i as Id;
        let props = [("mine", Value::Uint(n.mine)), ("theirs", Value::Uint(n.theirs)), ("path", Value::Uint(n.path)), ("n", Value::Uint(n.n as u64))];
        edits.push(Edit::PutNode(id, body("Position", &props)?));
    }
    for (i, n) in dump.nodes.iter().enumerate() {
        if n.edges.len() > 256 {
            return Err("a position with more than 256 moves".into());
        }
        let s = State { mine: n.mine, theirs: n.theirs };
        let legal = game.filter(|g| g.outcome(&s).is_none()).map(|g| g.moves(&s));
        let mut row = vec![];
        for (slot, e) in n.edges.iter().enumerate() {
            let mut target = SEARCH;
            if let (Some(g), Some(moves)) = (&game, &legal) {
                if shared && moves.as_slice().contains(&e.mv) {
                    let child = g.play(&s, e.mv);
                    target = place.get(&(child.mine, child.theirs)).copied().unwrap_or(SEARCH);
                }
            }
            let props = [("mv", Value::Uint(e.mv as u64)), ("n", Value::Uint(e.n as u64)), ("w", number(e.w)), ("prior", number(e.prior)), ("q0", number(e.q0))];
            let id = EDGES | (i as Id) << 8 | slot as Id;
            row.push(EdgeDecl { id, target, port: 0, weight: 1.0, body: body("MOVE", &props)? });
        }
        edits.push(Edit::SetRow(NODES + i as Id, row));
    }
    // What an earlier save had beyond this one.
    for i in dump.nodes.len() as u64..before {
        edits.push(Edit::SetRow(NODES + i, vec![]));
        edits.push(Edit::RemoveNode(NODES + i));
    }
    Ok(edits)
}
/// Store a search as a graph on the branch name of the repository at file,
/// which is made if it is not there. One occurrence per position, in order,
/// and one use per move, in order, towards the occurrence of the position
/// after the move if that is stored (only where positions are shared, that is
/// every path is 0, and the game is known), otherwise towards the occurrence
/// that describes the search. Saving again under the same name is a second
/// commit on that branch.
pub fn save_search(file: &Path, name: &str, dump: &SearchDump) -> Result<Pin, String> {
    let mut repository = match file.exists() {
        true => Repository::open(file, Durability::System),
        false => Repository::create(file, Durability::System),
    }
    .map_err(say)?;
    // A commit after another one looks up every key it changes, and OnRead
    // would hash the chunks on the way again for each.
    let store = repository.load(Verify::Now).map_err(say)?;
    let tip = repository.head(name).map_err(say)?;
    let before = match tip {
        Some(tip) => uint(&Graph::open(&store, tip).map_err(say)?.get(SEARCH).map_err(say)?.record, "nodes")?,
        None => 0,
    };
    let edits = search_edits(dump, before)?;
    let next = commit(&store, tip.as_slice(), &edits).map_err(say)?;
    let why = format!("{} search of {} with {} simulations and {} positions", hex(&next.pin()), dump.game, dump.sims, dump.nodes.len());
    let note = Note { kind: "knotrail-zero.search".into(), data: why.into_bytes() };
    repository.publish(name, &next, &[note]).map_err(say)
}
/// Read a search back from the tip of the branch name.
pub fn load_search(file: &Path, name: &str) -> Result<SearchDump, String> {
    let repository = Repository::open(file, Durability::System).map_err(say)?;
    let store = repository.load(Verify::Now).map_err(say)?;
    let tip = repository.head(name).map_err(say)?.ok_or(format!("there is no search {name}"))?;
    search_of(&Graph::open(&store, tip).map_err(say)?)
}
/// The search that a graph holds.
pub fn search_of(g: &Graph<'_>) -> Result<SearchDump, String> {
    let head = g.get(SEARCH).map_err(say)?.record;
    let count = uint(&head, "nodes")?;
    let mut dump = SearchDump {
        game: text(&head, "game")?.to_string(),
        rng: uint(&head, "rng")?,
        sims: uint(&head, "sims")?,
        root: (uint(&head, "root_mine")?, uint(&head, "root_theirs")?),
        nodes: Vec::with_capacity(count as usize),
    };
    let rows = g.rows().map_err(say)?;
    for i in 0..count {
        let r = g.get(NODES + i).map_err(say)?.record;
        let mut node = DumpNode { mine: uint(&r, "mine")?, theirs: uint(&r, "theirs")?, path: uint(&r, "path")?, n: uint(&r, "n")? as u32, edges: vec![] };
        for u in rows.row(NODES + i).map_err(say)?.uses() {
            let r = u.record;
            node.edges.push(DumpEdge { mv: uint(&r, "mv")? as u8, n: uint(&r, "n")? as u32, w: float(&r, "w")?, prior: float(&r, "prior")?, q0: float(&r, "q0")? });
        }
        dump.nodes.push(node);
    }
    Ok(dump)
}
