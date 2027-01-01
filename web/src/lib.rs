//! Knotrail Zero in the browser: bytes in, JSON out, one thread and no server.
//! The rules, the search, the learned policy and the learned evaluation are the
//! library's own. This file only asks them and writes down what they say.
//!
//! A position is written as moves from the empty board, columns 0 to 6, or as
//! `@MINE,THEIRS` (the two boards of a State) and then `+MOVES`.
//! What is switched off is written `p12,v3`: term 12 of the policy, term 3 of the
//! evaluation. `-` is nothing.
pub mod net;
use knotrail_zero::arena::Kind;
use knotrail_zero::game::{State, C4};
use knotrail_zero::knot::{hex, Evaluator, Run, OUTPUT};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::mind::Mind;
use knotrail_zero::model::{Compiled, Model, Term};
use knotrail_zero::policy::{cell_of, fits, regions::{Plan, Regions}, softmax, CompiledPolicy};
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::Solver;
use knotrail_zero::strategy::verify_with_limit;
use net::{Net, Tree};
use std::collections::HashMap;
use std::rc::Rc;
use std::time::Instant;
use std::{cell::RefCell, path::Path};

type Said = Result<String, String>;

/// A search that reads knowledge it owns.
struct Learned {
    // Dropped before the knowledge it reads.
    search: Option<Search<'static>>,
    knowledge: *mut (Option<Compiled>, Option<CompiledPolicy>),
}
impl Learned {
    fn new(mind: Option<&Mind>, s: State, seed: u64) -> Learned {
        // What has learned nothing judges by random playouts, as Mind::player does.
        let mind = mind.filter(|m| !m.model.terms.is_empty());
        let policy = mind.map(|m| &m.policy).filter(|p| !p.terms.is_empty());
        let knowledge = Box::into_raw(Box::new((mind.map(|m| m.model.compile(&C4)), policy.map(|p| p.compile(&C4)))));
        // Made just now, freed only in drop, after the search.
        let k = unsafe { &*knowledge };
        let leaf = if k.0.is_none() { Leaf::Rollout } else { Kind::Ordered.leaf(k.0.as_ref(), k.1.as_ref()) };
        Learned { search: Some(Search::new(C4, s, leaf, Config::new(u32::MAX), Rng::new(seed))), knowledge }
    }
}
impl Drop for Learned {
    fn drop(&mut self) {
        self.search = None;
        drop(unsafe { Box::from_raw(self.knowledge) });
    }
}
enum Thought {
    Zero(Learned),
    Neural(Rc<Net>, Tree),
}
impl Thought {
    fn simulate(&mut self) {
        match self {
            Thought::Zero(l) => l.search.as_mut().unwrap().simulate(),
            Thought::Neural(net, tree) => tree.simulate(net),
        }
    }
    fn report(&self, us: u128, branches: usize) -> String {
        let path = |p: &[u8]| p.iter().map(|m| m.to_string()).collect::<String>();
        let (sims, positions, (best, value), line, moves, tree) = match self {
            Thought::Zero(l) => {
                let s = l.search.as_ref().unwrap();
                (s.sims as u64, s.nodes(), s.best(), s.line(), s.moves(), s.branches(branches))
            }
            Thought::Neural(_, t) => (t.sims as u64, t.positions(), t.best(), t.line(), t.moves(), vec![]),
        };
        let moves = list(moves.into_iter().map(|(m, n, q)| format!("{{\"move\":{m},\"visits\":{n},\"value\":{}}}", num(q))));
        let tree = list(tree.into_iter().map(|(p, n, q)| format!("{{\"path\":\"{}\",\"visits\":{n},\"value\":{}}}", path(&p), num(q))));
        format!("{{\"simulations\":{sims},\"positions\":{positions},\"best\":{best},\"value\":{},\"line\":\"{}\",\"moves\":{moves},\"tree\":{tree},\"microseconds\":{us}}}", num(value), path(&line))
    }
}
#[derive(Default)]
struct Page {
    input: Vec<u8>,
    output: String,
    minds: HashMap<String, Mind>,
    /// Two policies and the learned moment to pass from one to the other.
    pairs: HashMap<String, Regions>,
    nets: HashMap<String, Rc<Net>>,
    thoughts: HashMap<String, Thought>,
}
thread_local!(static PAGE: RefCell<Page> = RefCell::default());

#[no_mangle]
pub extern "C" fn input(length: usize) -> *mut u8 {
    PAGE.with_borrow_mut(|p| {
        p.input.clear();
        p.input.resize(length, 0);
        p.input.as_mut_ptr()
    })
}
#[no_mangle]
pub extern "C" fn play() -> usize {
    PAGE.with_borrow_mut(|p| {
        let input = std::mem::take(&mut p.input);
        p.output = p.answer(&input).unwrap_or_else(|why| format!("{{\"error\":{why:?}}}"));
        p.output.len()
    })
}
#[no_mangle]
pub extern "C" fn output() -> *const u8 {
    PAGE.with_borrow(|p| p.output.as_ptr())
}
/// The same for a test or a program without a browser.
pub fn ask(request: &[u8]) -> String {
    PAGE.with_borrow_mut(|p| p.answer(request).unwrap_or_else(|why| format!("{{\"error\":{why:?}}}")))
}

fn num(x: f64) -> String {
    if x.is_finite() { format!("{x}") } else { "null".into() }
}
fn list(items: impl IntoIterator<Item = String>) -> String {
    format!("[{}]", items.into_iter().collect::<Vec<_>>().join(","))
}
fn follow(mut s: State, moves: &str) -> Result<State, String> {
    for c in moves.bytes() {
        let m = c.checked_sub(b'0').ok_or("not a column")?;
        if C4.outcome(&s).is_some() || !C4.moves(&s).as_slice().contains(&m) {
            return Err("a move that is not legal".into());
        }
        s = C4.play(&s, m);
    }
    Ok(s)
}
pub fn position(text: &str) -> Result<State, String> {
    let Some(rest) = text.strip_prefix('@') else {
        return follow(C4.start(), text.trim_matches('-'));
    };
    let (board, moves) = rest.split_once('+').unwrap_or((rest, ""));
    let (mine, theirs) = board.split_once(',').ok_or("no board")?;
    let read = |x: &str| x.parse::<u64>().map_err(|_| "no board".to_string());
    let s = State { mine: read(mine)?, theirs: read(theirs)? };
    let on = (0..6).flat_map(|y| (0..7).map(move |x| C4.bit(x, y))).fold(0, |a, b| a | b);
    let all = s.mine | s.theirs;
    // Nothing off the board, no two stones in a cell, nothing in the air.
    if s.mine & s.theirs != 0 || all & !on != 0 || (all >> C4.stride()) & !all != 0 || s.theirs.count_ones().wrapping_sub(s.mine.count_ones()) > 1 {
        return Err("no such board".into());
    }
    follow(s, moves)
}
fn open(s: State) -> Result<State, String> {
    C4.outcome(&s).map_or(Ok(s), |_| Err("the game is over".into()))
}
/// The mind with some terms off. A term that is off weighs nothing, so the rest keep their numbers.
fn without(mind: &Mind, gone: &str) -> Mind {
    let mut m = mind.clone();
    for g in gone.split(',') {
        let Some((of, i)) = g.split_at_checked(1).and_then(|(of, i)| Some((of, i.parse::<usize>().ok()?))) else { continue };
        let terms = match of {
            "p" => &mut m.policy.terms,
            "v" => &mut m.model.terms,
            _ => continue,
        };
        if let Some(t) = terms.get_mut(i) {
            t.weight = 0.
        }
    }
    m
}
/// The first legal move with the highest score, as Player::Direct has it.
fn direct(p: &CompiledPolicy, s: &State) -> u8 {
    let moves = C4.moves(s);
    let mut best = (moves.m[0], f64::NEG_INFINITY);
    for &m in moves.as_slice() {
        let score = p.raw(s, C4.landing(s, m));
        if score > best.1 {
            best = (m, score)
        }
    }
    best.0
}
fn board(s: &State) -> String {
    let first = C4.ply(s) % 2 == 0;
    let (one, two) = if first { (s.mine, s.theirs) } else { (s.theirs, s.mine) };
    let cells: Vec<u8> = (0..6).flat_map(|y| (0..7).map(move |x| C4.bit(x, y))).map(|b| (one & b != 0) as u8 + 2 * (two & b != 0) as u8).collect();
    let over = C4.outcome(s);
    let mut line = vec![];
    if over.is_some_and(|v| v < 0.) {
        for y in 0..6i32 {
            for x in 0..7i32 {
                for (dx, dy) in [(1, 0), (0, 1), (1, 1), (1, -1)] {
                    let at: Vec<(i32, i32)> = (0..4).map(|i| (x + dx * i, y + dy * i)).collect();
                    if at.iter().all(|&(x, y)| (0..7).contains(&x) && (0..6).contains(&y) && s.theirs & C4.bit(x as usize, y as usize) != 0) {
                        line.extend(at.iter().map(|&(x, y)| y * 7 + x));
                    }
                }
            }
        }
        line.sort();
        line.dedup();
    }
    let winner = if line.is_empty() { 0 } else if first { 2 } else { 1 };
    let legal = if over.is_some() { vec![] } else { C4.moves(s).as_slice().to_vec() };
    format!("{{\"cells\":{cells:?},\"turn\":{},\"legal\":{legal:?},\"over\":{},\"winner\":{winner},\"line\":{line:?}}}", if first { 1 } else { 2 }, over.is_some())
}
fn terms(terms: &[Term]) -> String {
    list(terms.iter().map(|t| {
        let tests = list(t.template.preds.iter().map(|p| format!("[{},{},{}]", p.dx, p.dy, p.mask)));
        format!("{{\"weight\":{},\"born\":{},\"tests\":{tests}}}", t.weight, t.born)
    }))
}
/// For every legal move, the policy's terms that fit there; then the evaluation's terms on this board.
fn explain(mind: &Mind, gone: &str, s: &State) -> String {
    let left = without(mind, gone);
    let moves = C4.moves(s);
    let raw: Vec<f64> = moves.as_slice().iter().map(|&m| left.policy.raw(&C4, s, m)).collect();
    let mut share = raw.clone();
    softmax(&mut share);
    let rows = list(moves.as_slice().iter().enumerate().map(|(i, &m)| {
        let (x, y) = cell_of(&C4, C4.landing(s, m));
        let fired = (mind.policy.terms.iter().enumerate()).filter(|(_, t)| fits(&C4, &t.template, s, x, y));
        let fired = list(fired.map(|(id, t)| format!("[{id},{}]", t.weight)));
        format!("{{\"move\":{m},\"cell\":{},\"score\":{},\"share\":{},\"fired\":{fired}}}", y * 7 + x, raw[i], share[i])
    }));
    let seen = list(mind.model.terms.iter().enumerate().filter_map(|(id, t)| {
        let n = Model::matches(&C4, &t.template, s);
        (n > 0).then(|| {
            let at = t.template.placements(&C4).into_iter().filter(|cells| cells.iter().all(|c| C4.content(s, c.x as i32, c.y as i32) & c.mask != 0));
            let at = list(at.map(|cells| format!("{:?}", cells.iter().map(|c| c.y * 7 + c.x).collect::<Vec<_>>())));
            format!("{{\"id\":{id},\"count\":{n},\"part\":{},\"places\":{at}}}", t.weight * n as f64)
        })
    }));
    let value = left.model.compile(&C4).value(s);
    let best = direct(&left.policy.compile(&C4), s);
    format!("{{\"best\":{best},\"moves\":{rows},\"value\":{},\"bias\":{},\"seen\":{seen}}}", num(value), mind.model.bias)
}
fn proved((status, calls, line): (char, usize, String)) -> String {
    // The library counts columns from 1 here. The page counts from 0, like every other answer.
    let line: String = line.bytes().filter(u8::is_ascii_digit).map(|c| char::from(c - 1)).collect();
    format!("{{\"status\":\"{status}\",\"calls\":{calls},\"line\":\"{line}\"}}")
}
/// The same decision, computed by Knotrail from a stored graph, with its provenance.
fn knot(mind: &Mind, gone: &str, s: &State) -> Said {
    let m = without(mind, gone);
    let file = Path::new("/knotrail/zero.knotrail");
    let _ = std::fs::remove_file(file);
    let made = (|| -> Said {
        let mut e = Evaluator::create(file, &C4)?;
        let commit = e.install_mind(&m, "asked on knotrail.org")?;
        let (nodes, uses) = e.counts(commit)?;
        let mut run = Run::tracing(&e, commit)?;
        let start = Instant::now();
        let raw = run.raw(&e, s)?;
        let us = start.elapsed().as_micros();
        let scores = if m.policy.terms.is_empty() { vec![] } else { run.moves(&e, s)? };
        let (cause, provenance) = run.proof(0, OUTPUT).ok_or("no result is held")?;
        let same = raw.to_bits() == m.model.compile(&C4).raw(s).to_bits()
            && scores.iter().zip(C4.moves(s).as_slice()).all(|(x, &mv)| x.to_bits() == m.policy.raw(&C4, s, mv).to_bits());
        Ok(format!(
            "{{\"same\":{same},\"scores\":{},\"raw\":{raw},\"commit\":\"{}\",\"cause\":\"{}\",\"provenance\":\"{}\",\"operations\":{nodes},\"uses\":{uses},\"ran\":{},\"microseconds\":{us}}}",
            list(scores.iter().map(|x| num(*x))), hex(&commit), hex(&cause), hex(&provenance), run.last.ran
        ))
    })();
    let _ = std::fs::remove_file(file);
    made
}
impl Page {
    fn mind(&self, name: &str) -> Result<&Mind, String> {
        self.minds.get(name).ok_or_else(|| format!("no player {name}"))
    }
    fn answer(&mut self, input: &[u8]) -> Said {
        let end = input.iter().position(|b| *b == b'\n').unwrap_or(input.len());
        let head = std::str::from_utf8(&input[..end]).map_err(|_| "not text")?;
        let body = &input[(end + 1).min(input.len())..];
        let text = || std::str::from_utf8(body).map_err(|_| "not text".to_string());
        let words: Vec<&str> = head.split_whitespace().collect();
        let number = |x: &str| x.parse::<u64>().map_err(|_| "not a number".to_string());
        match words[..] {
            ["load", name] => {
                let mind = Mind::from_text(text()?).ok_or("no player in this text")?;
                let said = format!("{{\"policy\":{},\"value\":{}}}", mind.policy.terms.len(), mind.model.terms.len());
                self.minds.insert(name.into(), mind);
                Ok(said)
            }
            ["pair", name] => {
                let pair = Plan::decode(text()?).ok_or("no pair in this text")?.compile(&C4);
                self.pairs.insert(name.into(), pair);
                Ok("{}".into())
            }
            ["net", name] => {
                let net = Net::read(body).ok_or("no network in these bytes")?;
                let said = format!("{{\"parameters\":{}}}", net.parameters);
                self.nets.insert(name.into(), Rc::new(net));
                Ok(said)
            }
            ["board", at] => Ok(board(&position(at)?)),
            ["terms", name] => {
                let m = self.mind(name)?;
                Ok(format!("{{\"policy\":{},\"value\":{},\"bias\":{}}}", terms(&m.policy.terms), terms(&m.model.terms), m.model.bias))
            }
            ["explain", name, gone, at] => Ok(explain(self.mind(name)?, gone, &open(position(at)?)?)),
            ["direct", name, gone, at] => {
                let s = open(position(at)?)?;
                let m = without(self.mind(name)?, gone);
                let start = Instant::now();
                let moves = C4.moves(&s);
                let policy = m.policy.compile(&C4);
                let mut p: Vec<f64> = moves.as_slice().iter().map(|&m| policy.raw(&s, C4.landing(&s, m))).collect();
                let best = direct(&policy, &s);
                softmax(&mut p);
                let rows = list(moves.as_slice().iter().zip(p).map(|(m, p)| format!("{{\"move\":{m},\"visits\":0,\"value\":{}}}", num(p))));
                Ok(format!("{{\"simulations\":0,\"positions\":1,\"best\":{best},\"value\":null,\"line\":\"\",\"moves\":{rows},\"tree\":[],\"microseconds\":{}}}", start.elapsed().as_micros()))
            }
            // Who thinks: a mind, "playouts" (nothing learned), or a network.
            ["think", id, name, gone, at, seed] => {
                let s = open(position(at)?)?;
                let thought = if let Some(net) = self.nets.get(name) {
                    Thought::Neural(net.clone(), Tree::new(s))
                } else if name == "playouts" {
                    Thought::Zero(Learned::new(None, s, number(seed)?))
                } else {
                    Thought::Zero(Learned::new(Some(&without(self.mind(name)?, gone)), s, number(seed)?))
                };
                self.thoughts.insert(id.into(), thought);
                Ok("{}".into())
            }
            // So many simulations, or fewer if the time is up. At least one.
            ["step", id, sims, ms, branches] => {
                let (sims, ms, branches) = (number(sims)?, number(ms)?, number(branches)?);
                let thought = self.thoughts.get_mut(id).ok_or("no such search")?;
                let start = Instant::now();
                for i in 0..sims.max(1) {
                    if i > 0 && start.elapsed().as_millis() as u64 >= ms {
                        break;
                    }
                    thought.simulate();
                }
                Ok(thought.report(start.elapsed().as_micros(), branches as usize))
            }
            ["drop", id] => {
                self.thoughts.remove(id);
                Ok("{}".into())
            }
            ["truth", at, limit] => {
                let s = open(position(at)?)?;
                let mut solver = Solver::new(C4, number(limit)?);
                Ok(list(C4.moves(&s).as_slice().iter().map(|&m| {
                    let v = solver.solve(&C4.play(&s, m)).map_or("null".into(), |v| (-v).to_string());
                    format!("{{\"move\":{m},\"value\":{v}}}")
                })))
            }
            // Does the player without search win against every legal defence?
            ["prove", name, gone, at, limit] => {
                let s = open(position(at)?)?;
                let limit = number(limit)? as usize;
                if let Some(pair) = self.pairs.get(name) {
                    return Ok(proved(verify_with_limit(s, |_, s| pair.choose(&C4, &s), limit)));
                }
                let p = without(self.mind(name)?, gone).policy.compile(&C4);
                Ok(proved(verify_with_limit(s, |_, s| direct(&p, &s), limit)))
            }
            ["choose", name, at] => {
                let s = open(position(at)?)?;
                let pair = self.pairs.get(name).ok_or("no such pair")?;
                Ok(format!("{{\"best\":{}}}", pair.choose(&C4, &s)))
            }
            ["knot", name, gone, at] => knot(self.mind(name)?, gone, &open(position(at)?)?),
            _ => Err("no such request".into()),
        }
    }
}
