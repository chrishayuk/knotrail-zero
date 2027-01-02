//! A mind and its history in Knotrail. A pattern is a node, and uses the node of
//! the pattern that it grew from. A generation is a commit. One that was not
//! good enough is kept on a branch of its own.
use super::discover::Shape;
use super::mind::{Ask, Mind, Pattern};
use crate::knot::hex;
use knotrail::{ordered2::*, Id, Pin};
use std::path::Path;

const MAIN: &str = "main";
const LOOP: Id = 1;
/// The players that a joined one was made from.
const SOURCES: Id = 10;
const SHAPES: Id = 100;
const STEADY: Id = 500;
const PATTERNS: Id = 1000;

fn say<E: std::fmt::Debug>(e: E) -> String {
    format!("{e:?}")
}
/// A player that went into a joined one: the history that it is in, its
/// generation there, and its commit.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Source {
    pub history: String,
    pub generation: u32,
    pub pin: Pin,
}
pub struct Book {
    repo: Repository,
    store: Store<'static>,
    pub tip: Pin,
}
fn body(label: &str, props: &[(&str, Value<'_>)]) -> Result<Body, String> {
    Body::new(label, 1, props).map_err(say)
}
fn asks(all: &[Ask]) -> Vec<u8> {
    (all.iter())
        .flat_map(|a| {
            let m = a.mask.to_le_bytes();
            [a.layer, a.dy as u8, a.dx as u8, m[0], m[1], m[2], m[3]]
        })
        .collect()
}
fn asked(b: &[u8]) -> Result<Vec<Ask>, String> {
    if !b.len().is_multiple_of(7) {
        return Err("a question of a wrong length".into());
    }
    Ok((b.chunks(7))
        .map(|b| Ask {
            layer: b[0],
            dy: b[1] as i8,
            dx: b[2] as i8,
            mask: u32::from_le_bytes([b[3], b[4], b[5], b[6]]),
        })
        .collect())
}
fn pattern(p: &Pattern) -> Result<Body, String> {
    body(
        "pattern",
        &[
            ("ask", Value::Bytes(&asks(&[p.ask]))),
            ("weight", Value::Float(p.weight)),
            ("born", Value::Uint(p.born as u64)),
        ],
    )
}
fn bytes(g: &Graph<'_>, id: Id, name: &str) -> Result<Vec<u8>, String> {
    match g.get(id).map_err(say)?.record.get(name) {
        Some(Value::Bytes(b)) => Ok(b.to_vec()),
        _ => Err(format!("{id} has no {name}")),
    }
}
fn number(g: &Graph<'_>, id: Id, name: &str) -> Result<u64, String> {
    match g.get(id).map_err(say)?.record.get(name) {
        Some(Value::Uint(n)) => Ok(n),
        _ => Err(format!("{id} has no {name}")),
    }
}
impl Book {
    /// Begin a history, or go on with the one in the file if it has this setup.
    pub fn open(path: &Path, setup: &str) -> Result<Book, String> {
        let fresh = !path.exists();
        let mut repo = if fresh {
            Repository::create(path, Durability::System)
        } else {
            Repository::open(path, Durability::System)
        }
        .map_err(say)?;
        let mut store = repo.load(Verify::Now).map_err(say)?;
        if fresh {
            let c = commit(&store, &[], &[progress(setup, 0, &Mind::default())?]).map_err(say)?;
            let tip = repo.publish(MAIN, &c, &[]).map_err(say)?;
            c.admit(&mut store).map_err(say)?;
            return Ok(Book { repo, store, tip });
        }
        let tip = repo.head(MAIN).map_err(say)?.ok_or("no main")?;
        let book = Book { repo, store, tip };
        if book.setup()? != setup {
            return Err(format!(
                "this history has another setup:\n{}",
                book.setup()?
            ));
        }
        Ok(book)
    }
    /// The setup of the history in a file.
    pub fn read(path: &Path) -> Result<String, String> {
        let repo = Repository::open(path, Durability::System).map_err(say)?;
        let store = repo.load(Verify::Now).map_err(say)?;
        let tip = repo.head(MAIN).map_err(say)?.ok_or("no main")?;
        let g = Graph::open(&store, tip).map_err(say)?;
        String::from_utf8(bytes(&g, LOOP, "setup")?).map_err(say)
    }
    fn graph(&self, pin: Pin) -> Result<Graph<'_>, String> {
        Graph::open(&self.store, pin).map_err(say)
    }
    pub fn setup(&self) -> Result<String, String> {
        String::from_utf8(bytes(&self.graph(self.tip)?, LOOP, "setup")?).map_err(say)
    }
    pub fn generation(&self, pin: Pin) -> Result<u32, String> {
        Ok(number(&self.graph(pin)?, LOOP, "generation")? as u32)
    }
    /// The commits of all generations, the beginning first.
    pub fn history(&self) -> Result<Vec<Pin>, String> {
        let mut out = vec![self.tip];
        while let Some(&p) = self
            .graph(out[out.len() - 1])?
            .parents()
            .map_err(say)?
            .first()
        {
            out.push(p);
        }
        out.reverse();
        Ok(out)
    }
    /// The mind of a commit, from the graph alone.
    pub fn mind(&self, pin: Pin) -> Result<Mind, String> {
        let g = self.graph(pin)?;
        let mut out = Mind::default();
        for i in 0..number(&g, LOOP, "shapes")? {
            let b = bytes(&g, SHAPES + i as Id, "cells")?;
            out.shapes.push(b.chunks(2).map(|c| (c[0], c[1])).collect());
        }
        for i in 0..number(&g, LOOP, "steady")? {
            out.steady
                .push(asked(&bytes(&g, STEADY + i as Id, "asks")?)?);
        }
        for i in 0..number(&g, LOOP, "patterns")? {
            let id = PATTERNS + i as Id;
            let ask = asked(&bytes(&g, id, "ask")?)?[0];
            let weight = match g.get(id).map_err(say)?.record.get("weight") {
                Some(Value::Float(w)) => w,
                _ => return Err(format!("{id} has no weight")),
            };
            let parent = match g.row(id).map_err(say)?.uses().first() {
                Some(u) if u.target >= PATTERNS && u.target < id => {
                    Some((u.target - PATTERNS) as u32)
                }
                Some(_) => return Err(format!("{id} depends on a later pattern")),
                None => None,
            };
            let born = number(&g, id, "born")? as u32;
            out.patterns.push(Pattern {
                parent,
                ask,
                weight,
                born,
            });
        }
        Ok(out)
    }
    /// Publish a player that was joined from others, and say which. They stay
    /// in the graph of every generation after it.
    pub fn joined(&mut self, generation: u32, mind: &Mind, from: &[Source]) -> Result<Pin, String> {
        if from.len() > (SHAPES - SOURCES) as usize {
            return Err("too many players to join".into());
        }
        let mut all = edits(&self.mind(self.tip)?, mind)?;
        all.push(progress(&self.setup()?, generation, mind)?);
        for (i, s) in from.iter().enumerate() {
            let props = [
                ("history", Value::Bytes(s.history.as_bytes())),
                ("generation", Value::Uint(s.generation as u64)),
                ("pin", Value::Bytes(s.pin.as_ref())),
            ];
            all.push(Edit::PutNode(
                SOURCES + i as Id,
                body("joined_from", &props)?,
            ));
        }
        let c = commit(&self.store, &[self.tip], &all).map_err(say)?;
        self.tip = self.repo.publish(MAIN, &c, &[]).map_err(say)?;
        c.admit(&mut self.store).map_err(say)?;
        Ok(self.tip)
    }
    /// The players that the one in a commit was joined from, in their order.
    /// There are none if it was not, or if its history is older than this.
    pub fn sources(&self, pin: Pin) -> Result<Vec<Source>, String> {
        let (g, mut out) = (self.graph(pin)?, vec![]);
        for id in SOURCES..SHAPES {
            if g.occurrence(id).map_err(say)?.is_none() {
                break;
            }
            let pin: [u8; 32] = (bytes(&g, id, "pin")?.try_into())
                .map_err(|_| format!("{id} has a pin of a wrong length"))?;
            out.push(Source {
                history: String::from_utf8(bytes(&g, id, "history")?).map_err(say)?,
                generation: number(&g, id, "generation")? as u32,
                pin,
            });
        }
        Ok(out)
    }
    /// Publish what a generation came to. The holder goes on if the candidate
    /// was not accepted, and the candidate stays on a branch.
    pub fn finish(
        &mut self,
        generation: u32,
        holder: &Mind,
        candidate: &Mind,
        accepted: bool,
    ) -> Result<Pin, String> {
        let setup = self.setup()?;
        let mut all = edits(holder, candidate)?;
        all.push(progress(&setup, generation, candidate)?);
        let c = commit(&self.store, &[self.tip], &all).map_err(say)?;
        if accepted {
            self.tip = self.repo.publish(MAIN, &c, &[]).map_err(say)?;
            c.admit(&mut self.store).map_err(say)?;
            return Ok(self.tip);
        }
        let aside = format!("rejected/{generation}");
        // Stopped after this and before the next commit, it is there already.
        if self.repo.head(&aside).map_err(say)?.is_none() {
            self.repo.branch(&aside, MAIN).map_err(say)?;
        }
        if self.repo.head(&aside).map_err(say)? != Some(c.pin()) {
            self.repo.publish(&aside, &c, &[]).map_err(say)?;
        }
        let c = commit(
            &self.store,
            &[self.tip],
            &[progress(&setup, generation, holder)?],
        )
        .map_err(say)?;
        self.tip = self.repo.publish(MAIN, &c, &[]).map_err(say)?;
        c.admit(&mut self.store).map_err(say)?;
        Ok(self.tip)
    }
}
fn progress(setup: &str, generation: u32, m: &Mind) -> Result<Edit, String> {
    let props = [
        ("generation", Value::Uint(generation as u64)),
        ("setup", Value::Bytes(setup.as_bytes())),
        ("shapes", Value::Uint(m.shapes.len() as u64)),
        ("steady", Value::Uint(m.steady.len() as u64)),
        ("patterns", Value::Uint(m.patterns.len() as u64)),
    ];
    Ok(Edit::PutNode(LOOP, body("loop", &props)?))
}
/// What turns one mind into the next. Patterns are only ever added at the end.
fn edits(old: &Mind, new: &Mind) -> Result<Vec<Edit>, String> {
    let same =
        |(a, b): (&Pattern, &Pattern)| (a.parent, a.ask, a.born) == (b.parent, b.ask, b.born);
    if new.patterns.len() < old.patterns.len()
        || !old.patterns.iter().zip(&new.patterns).all(same)
        || new.shapes.len() > (STEADY - SHAPES) as usize
        || new.steady.len() > (PATTERNS - STEADY) as usize
    {
        return Err("this mind does not follow from the one before".into());
    }
    let mut out = vec![];
    let cells = |s: &Shape| -> Vec<u8> { s.iter().flat_map(|c| [c.0, c.1]).collect() };
    for (i, s) in new.shapes.iter().enumerate() {
        if old.shapes.get(i) != Some(s) {
            let b = body("shape", &[("cells", Value::Bytes(&cells(s)))])?;
            out.push(Edit::PutNode(SHAPES + i as Id, b));
        }
    }
    for (i, r) in new.steady.iter().enumerate() {
        if old.steady.get(i) != Some(r) {
            let b = body("steady", &[("asks", Value::Bytes(&asks(r)))])?;
            out.push(Edit::PutNode(STEADY + i as Id, b));
        }
    }
    for (i, p) in new.patterns.iter().enumerate() {
        let (id, was) = (PATTERNS + i as Id, old.patterns.get(i));
        if was.is_some_and(|w| w.weight.to_bits() == p.weight.to_bits()) {
            continue;
        }
        out.push(Edit::PutNode(id, pattern(p)?));
        if let (None, Some(parent)) = (was, p.parent) {
            let edge = EdgeDecl {
                id: (1 << 40) + id,
                target: PATTERNS + parent as Id,
                port: 0,
                weight: 1.0,
                body: body("grew_from", &[])?,
            };
            out.push(Edit::SetRow(id, vec![edge]));
        }
    }
    Ok(out)
}
/// The name of a commit.
pub fn name(p: &Pin) -> String {
    hex(p)
}
