//! Models as published revisions of one graph.
use super::names::*;
use super::record::*;
use super::template::*;
use crate::game::{Game, State};
use crate::model::Model;
use knotrail::{ordered2::*, Id, Pin};
use std::collections::HashMap;
use std::path::{Path, PathBuf};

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
        let props = [
            (property::GAME, Value::Text(game.name)),
            (property::WIDTH, Value::Uint(game.w as u64)),
            (property::HEIGHT, Value::Uint(game.h as u64)),
        ];
        edits.push(Edit::PutNode(BOARD, body(label::BOARD, &props)?));
        for y in 0..game.h {
            for x in 0..game.w {
                let props = [
                    (property::COLUMN, Value::Uint(x as u64)),
                    (property::ROW, Value::Uint(y as u64)),
                ];
                edits.push(Edit::PutNode(
                    (1 + y * game.w + x) as Id,
                    body(label::CELL, &props)?,
                ));
            }
        }
        let why = format!("created for {}", game.name);
        edits.push(Edit::PutNode(OUTPUT, output_body(0.0, FIRST, &why)?));
        let store = Store::new();
        let repository = Repository::create(file, Durability::System).map_err(say)?;
        let mut e = Evaluator {
            game: *game,
            file: file.to_path_buf(),
            store,
            repository,
            tip: [0; 32],
            next: FIRST,
            bytes: 0,
        };
        let first = commit(&e.store, &[], &edits).map_err(say)?;
        e.publish(first, &why)?;
        Ok(e)
    }
    /// Load a repository again. The game is read from the graph.
    pub fn open(file: &Path) -> Result<Self, String> {
        let repository = Repository::open(file, Durability::System).map_err(say)?;
        let store = repository.load(Verify::Now).map_err(say)?;
        let tip = repository
            .head(BRANCH)
            .map_err(say)?
            .ok_or("the repository has no branch main")?;
        let (game, mut next) = {
            let g = Graph::open(&store, tip).map_err(say)?;
            let board = g.get(BOARD).map_err(say)?.record;
            let game = Game::by_name(text(&board, property::GAME)?)
                .ok_or("the graph is for an unknown game")?;
            if (
                uint(&board, property::WIDTH)?,
                uint(&board, property::HEIGHT)?,
            ) != (game.w as u64, game.h as u64)
            {
                return Err("the graph is for a board of another size".into());
            }
            (
                game,
                uint(&g.get(OUTPUT).map_err(say)?.record, property::NEXT)?,
            )
        };
        // A commit that was taken back can have used higher numbers than the tip.
        let mut at = tip;
        loop {
            let g = Graph::open(&store, at).map_err(say)?;
            next = next.max(uint(&g.get(OUTPUT).map_err(say)?.record, property::NEXT)?);
            match g.parents().map_err(say)?.first() {
                Some(p) => at = *p,
                None => break,
            }
        }
        Ok(Evaluator {
            game,
            file: file.to_path_buf(),
            store,
            repository,
            tip,
            next,
            bytes: 0,
        })
    }
    pub fn graph(&self, commit: Pin) -> Result<Graph<'_>, String> {
        Graph::open(&self.store, commit).map_err(say)
    }
    fn publish(&mut self, next: Commit, why: &str) -> Result<Pin, String> {
        self.bytes += next.segment().bytes().len();
        let note = Note {
            kind: NOTE.into(),
            data: format!("{} {why}", hex(&next.pin())).into_bytes(),
        };
        self.repository
            .publish(BRANCH, &next, &[note])
            .map_err(say)?;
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
                (property::WEIGHT, number(t.weight)),
                (property::BORN, Value::Uint(t.born as u64)),
                (property::PREDS, Value::Bytes(&preds)),
                (property::SHAPE, Value::Text(&shape)),
            ];
            let found = (0..old.len()).find(|&i| !taken[i] && old[i].term.template == t.template);
            if let Some(i) = found {
                taken[i] = true;
                ids.push(old[i].id);
                if old[i].term.weight.to_bits() != t.weight.to_bits() || old[i].term.born != t.born
                {
                    edits.push(Edit::PutNode(old[i].id, body(label::TERM, &props)?));
                }
                continue;
            }
            let mut row = vec![];
            for cells in t.template.placements(&self.game) {
                let m = self.fresh();
                let mut tests = vec![];
                for c in cells {
                    let test = body(role::TEST, &[(property::MASK, Value::Uint(c.mask as u64))])?;
                    tests.push(EdgeDecl {
                        id: self.fresh(),
                        target: self.cell(c.x, c.y),
                        port: 0,
                        weight: 1.0,
                        body: test,
                    });
                }
                edits.push(Edit::PutNode(m, body(label::MATCH, &[])?));
                edits.push(Edit::SetRow(m, tests));
                row.push(EdgeDecl {
                    id: self.fresh(),
                    target: m,
                    port: 0,
                    weight: 1.0,
                    body: body(role::COUNT, &[])?,
                });
            }
            let id = self.fresh();
            edits.push(Edit::PutNode(id, body(label::TERM, &props)?));
            edits.push(Edit::SetRow(id, row));
            ids.push(id);
        }
        if ids.len() != old.len() || ids.iter().zip(&old).any(|(a, b)| *a != b.id) {
            let mut row = vec![];
            for id in &ids {
                row.push(EdgeDecl {
                    id: self.fresh(),
                    target: *id,
                    port: 0,
                    weight: 1.0,
                    body: body(role::ADD, &[])?,
                });
            }
            edits.push(Edit::SetRow(OUTPUT, row));
        }
        edits.push(Edit::PutNode(
            OUTPUT,
            output_body(model.bias, self.next, why)?,
        ));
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
        Ok(Model {
            bias,
            terms: terms.into_iter().map(|s| s.term).collect(),
        })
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
        self.install(
            &m,
            &format!(
                "ablate term {index}: {}",
                before.terms[index].template.show()
            ),
        )
    }
    /// Take back one published commit with Knotrail's revert: a new published
    /// commit. Directly after the commit this gives the graph of before it,
    /// occurrence for occurrence. Later it is refused, because every install
    /// declares the output again.
    pub fn revert(&mut self, undone: Pin, why: &str) -> Result<Pin, String> {
        match revert(&self.store, self.tip, undone, MAX_REVERTED).map_err(say)? {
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
                None => text(&g.get(OUTPUT).map_err(say)?.record, property::WHY)?.to_string(),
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
                out.push((
                    self.cell(x, y),
                    self.game.content(s, x as i32, y as i32) as f64,
                ));
            }
        }
        out
    }
}
pub fn output_body(bias: f64, next: Id, why: &str) -> Result<Body, String> {
    body(
        label::OUTPUT,
        &[
            (property::BIAS, number(bias)),
            (property::NEXT, Value::Uint(next)),
            (property::WHY, Value::Text(why)),
        ],
    )
}
pub fn check(model: &Model) -> Result<(), String> {
    for (i, t) in model.terms.iter().enumerate() {
        if t.template.preds.len() > MAX_TESTS {
            return Err(format!("term {i} is too large to store"));
        }
    }
    Ok(())
}
