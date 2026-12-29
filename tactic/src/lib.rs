//! The tactic of Zero III as a Knotrail graph: three patterns that were found
//! in unfinished games, and a rule built from them.
//!
//! The graph is stored in a Knotrail repository. Finding the patterns is one
//! commit and building the tactic is another. Taking the tactic out is
//! Knotrail's own revert of that commit, and putting it back reverts the
//! revert. Letting go of a pattern changes one declaration.
//!
//! The search that found the patterns and chose the rule ran before, outside
//! Knotrail (results/discover). This graph holds its result.
//!
//! What is not in the graph: the scores of the moves and the earlier filter.
//! They come from the frozen Zero III, and the filter there keeps using all
//! three patterns whatever is switched here.
pub mod graph;
use graph::*;
use knotrail::{compute::*, ordered2::*, Id, Pin};
use knotrail_zero::game::{State, C4};
use knotrail_zero::knot::{hex, say};
use std::path::Path;
use zero_iii::{Engine, Role};

const BRANCH: &str = "main";
const NOTE: &str = "knotrail-zero.why";
/// Edits that a revert may look through.
const MAX_REVERTED: usize = 10_000;

/// What can be taken out and put back.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Part {
    Pattern(usize),
    Tactic,
}
/// The cost of the last call: operations looked at, and operations that ran.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Cost {
    pub examined: u64,
    pub ran: u64,
}
/// One line that a move could use: its pattern, its cells, and where it would be finished.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Chance {
    pub line: Id,
    pub pattern: usize,
    pub cells: Vec<usize>,
    pub finish: usize,
}
#[derive(Clone, Debug, PartialEq)]
pub struct Answer {
    /// The choice of the earlier player, which does not have the tactic.
    pub before: u8,
    /// The choice with what the graph says now.
    pub after: u8,
    /// The columns that the tactic prefers. None if the graph does not hold it.
    pub prefers: Option<Vec<u8>>,
    /// The same scores, bit for bit, as the frozen Zero III.
    pub same: bool,
    pub cost: Cost,
}
pub struct Tactic {
    store: Store<'static>,
    repository: Repository,
    pub tip: Pin,
    pub history: Vec<(Pin, String)>,
    session: Session<Ops>,
    state: State,
    lines: Vec<(usize, Vec<usize>)>,
    held: [bool; 3],
    built: bool,
    /// The last commit that changed each part: the patterns, then the tactic.
    last: [Option<Pin>; 4],
    zero: Engine,
}
fn used(id: &mut Id, target: Id) -> Result<EdgeDecl, String> {
    *id += 1;
    Ok(EdgeDecl {
        id: *id,
        target,
        port: 0,
        weight: 1.0,
        body: body("USES", &[])?,
    })
}
fn observation(s: &State) -> Vec<(Id, u64)> {
    let legal: u64 = C4
        .moves(s)
        .as_slice()
        .iter()
        .map(|&c| C4.landing(s, c))
        .sum();
    (0..CELLS)
        .map(|i| {
            let bit = 1u64 << (i / WIDTH * 8 + i % WIDTH);
            let holds = if s.mine & bit != 0 {
                MINE
            } else if s.theirs & bit != 0 {
                THEIRS
            } else if legal & bit != 0 {
                PLAYABLE
            } else {
                0
            };
            (cell(i), holds)
        })
        .collect()
}
fn held(k: usize, on: bool) -> Result<Edit, String> {
    let (name, mask) = PATTERNS[k];
    Ok(Edit::PutNode(
        pattern(k),
        body(
            "Pattern",
            &[
                ("name", Value::Text(name)),
                ("mask", Value::Uint(mask)),
                ("held", Value::Uint(on.into())),
            ],
        )?,
    ))
}
impl Tactic {
    /// A new repository with three commits: the board, the patterns, the tactic.
    pub fn create(file: &Path) -> Result<Self, String> {
        let lines = lines();
        let mut edge = 1000;
        let mut board = vec![];
        for i in 0..CELLS {
            board.push(Edit::PutNode(
                cell(i),
                body(
                    "Cell",
                    &[
                        ("column", Value::Uint((i % WIDTH) as u64 + 1)),
                        ("row", Value::Uint((i / WIDTH) as u64 + 1)),
                    ],
                )?,
            ));
        }
        let mut found = vec![];
        for k in 0..PATTERNS.len() {
            found.push(held(k, true)?);
        }
        for (i, (k, cells)) in lines.iter().enumerate() {
            let mut row = vec![used(&mut edge, pattern(*k))?];
            for &c in cells {
                row.push(used(&mut edge, cell(c))?);
            }
            found.push(Edit::PutNode(line(i), body("Line", &[])?));
            found.push(Edit::SetRow(line(i), row));
        }
        // The rule that three separate streams of games selected.
        let mut built = vec![Edit::PutNode(
            RULE,
            body(
                "Rule",
                &[
                    ("mine", Value::Uint(2)),
                    ("theirs", Value::Uint(0)),
                    ("playable", Value::Uint(2)),
                ],
            )?,
        )];
        for c in 0..CELLS {
            let mut row = vec![used(&mut edge, RULE)?, used(&mut edge, cell(c))?];
            for (i, l) in lines.iter().enumerate() {
                if l.1.contains(&c) {
                    row.push(used(&mut edge, line(i))?);
                }
            }
            built.push(Edit::PutNode(reply(c), body("Reply", &[])?));
            built.push(Edit::SetRow(reply(c), row));
        }
        let mut all = vec![];
        for x in 0..WIDTH {
            let row = (0..6)
                .map(|y| used(&mut edge, reply(y * WIDTH + x)))
                .collect::<Result<_, _>>()?;
            built.push(Edit::PutNode(column(x), body("Column", &[])?));
            built.push(Edit::SetRow(column(x), row));
            all.push(used(&mut edge, column(x))?);
        }
        built.push(Edit::PutNode(
            TACTIC,
            body("Tactic", &[("different_cells", Value::Uint(2))])?,
        ));
        built.push(Edit::SetRow(TACTIC, all));

        let mut store = Store::new();
        let mut repository = Repository::create(file, Durability::System).map_err(say)?;
        let mut history = vec![];
        let mut parents = vec![];
        for (edits, why) in [
            (board, "An empty board"),
            (found, "Three patterns that were found in unfinished games"),
            (built, "A tactic that was built from the three patterns"),
        ] {
            let next = commit(&store, &parents, &edits).map_err(say)?;
            let tip = publish(&mut store, &mut repository, next, why)?;
            parents = vec![tip];
            history.push((tip, why.to_string()));
        }
        let tip = parents[0];
        let state = C4.start();
        let session = {
            let g = Graph::open(&store, tip).map_err(say)?;
            let mut session = Session::new(Ops, &g, Options::DEFAULT).map_err(say)?;
            session.observe(&g, observation(&state)).map_err(say)?;
            session
        };
        Ok(Tactic {
            store,
            repository,
            tip,
            history,
            session,
            state,
            lines,
            held: [true; 3],
            built: true,
            last: [None, None, None, Some(tip)],
            zero: Engine::new(Role::Direct),
        })
    }
    fn cost(&self) -> Cost {
        let s = self.session.spent();
        Cost {
            examined: s.logical.operations,
            ran: s.physical.operations,
        }
    }
    pub fn holds(&self, part: Part) -> bool {
        match part {
            Part::Pattern(k) => self.held[k],
            Part::Tactic => self.built,
        }
    }
    /// Look at a position. A new session, so every operation runs once.
    pub fn look(&mut self, s: State) -> Result<Answer, String> {
        let g = Graph::open(&self.store, self.tip).map_err(say)?;
        let mut session = Session::new(Ops, &g, Options::DEFAULT).map_err(say)?;
        session.observe(&g, observation(&s)).map_err(say)?;
        self.session = session;
        self.state = s;
        self.answer()
    }
    /// Take a part out, or put it back: one published commit. The session
    /// follows it, and runs only what the change reaches.
    pub fn switch(&mut self, part: Part) -> Result<Answer, String> {
        let (slot, name) = match part {
            Part::Pattern(k) => (k, PATTERNS.get(k).ok_or("no such pattern")?.0),
            Part::Tactic => (3, "tactic"),
        };
        let on = !self.holds(part);
        let next = match self.last[slot] {
            Some(done) => match revert(&self.store, self.tip, done, MAX_REVERTED).map_err(say)? {
                Merged::Clean(next) => next,
                Merged::Conflicts(c) => return Err(format!("cannot take the commit back: {c:?}")),
            },
            None => commit(&self.store, &[self.tip], &[held(slot, false)?]).map_err(say)?,
        };
        let why = format!("{} the {name}", if on { "Put back" } else { "Took out" });
        let tip = publish(&mut self.store, &mut self.repository, next, &why)?;
        self.tip = tip;
        self.last[slot] = Some(tip);
        self.history.push((tip, why));
        match part {
            Part::Pattern(k) => self.held[k] = on,
            Part::Tactic => self.built = on,
        }
        let g = Graph::open(&self.store, tip).map_err(say)?;
        self.session.revise(&g).map_err(say)?;
        self.answer()
    }
    fn value(&self, id: Id) -> Option<u64> {
        self.session.value(0, id).copied()
    }
    /// The columns that the graph prefers, as bits. None without the tactic.
    pub fn prefers(&self) -> Option<u64> {
        self.built.then(|| self.value(TACTIC)).flatten()
    }
    pub fn answer(&mut self) -> Result<Answer, String> {
        let cost = self.cost();
        let prefers = self.prefers();
        if self.built && prefers.is_none() {
            return Err("the tactic has no value".into());
        }
        let earlier = self.zero.scores(&self.state, false);
        let mut scores = earlier;
        if let Some(bits) = prefers {
            let chosen: [f32; 7] = std::array::from_fn(|x| {
                if bits >> x & 1 == 1 {
                    earlier[x]
                } else {
                    f32::NEG_INFINITY
                }
            });
            if chosen.iter().any(|v| v.is_finite()) {
                scores = chosen;
            }
        }
        let frozen = self.zero.scores(&self.state, true);
        Ok(Answer {
            before: best(&earlier),
            after: best(&scores),
            prefers: prefers.map(|bits| (0..7).filter(|x| bits >> x & 1 == 1).collect()),
            same: scores
                .iter()
                .zip(&frozen)
                .all(|(a, b)| a.to_bits() == b.to_bits()),
            cost,
        })
    }
    /// Why the tactic says so: the lines behind each move, read from the results that the session holds.
    pub fn chances(&self, x: usize) -> Vec<Chance> {
        if !self.built {
            return vec![];
        }
        let Some(own) = (0..6)
            .map(|y| y * WIDTH + x)
            .find(|&c| self.value(cell(c)) == Some(PLAYABLE))
        else {
            return vec![];
        };
        let rule = self.value(RULE).unwrap_or(0);
        self.lines
            .iter()
            .enumerate()
            .filter(|(_, l)| l.1.contains(&own))
            .filter_map(|(i, (k, cells))| {
                let s = Seen::read(self.value(line(i))?)?;
                let fits = s.mine << 8 | s.theirs << 4 | u64::from(s.open.count_ones()) == rule;
                fits.then(|| Chance {
                    line: line(i),
                    pattern: *k,
                    cells: cells.clone(),
                    finish: (s.open & !(1 << own)).trailing_zeros() as usize,
                })
            })
            .collect()
    }
    /// The distinct cells that the graph holds for a column.
    pub fn ends(&self, x: usize) -> u64 {
        if self.built {
            self.value(column(x)).unwrap_or(0)
        } else {
            0
        }
    }
    pub fn counts(&self) -> Result<(u64, u64), String> {
        Graph::open(&self.store, self.tip)
            .map_err(say)?
            .counts()
            .map_err(say)
    }
    pub fn provenance(&self) -> Option<Pin> {
        self.built
            .then(|| self.session.provenance(0, TACTIC))
            .flatten()
    }
    /// Everything above as JSON, for a page.
    pub fn json(&mut self) -> Result<String, String> {
        let a = self.answer()?;
        let (operations, uses) = self.counts()?;
        let join = |v: Vec<String>| v.join(",");
        let columns = join(
            (0..7)
                .map(|x| {
                    let lines = join(
                        self.chances(x)
                            .iter()
                            .map(|c| {
                                format!(
                                    "{{\"pattern\":{},\"cells\":{:?},\"finish\":{}}}",
                                    c.pattern, c.cells, c.finish
                                )
                            })
                            .collect(),
                    );
                    let ends = self.ends(x);
                    let cells: Vec<_> = (0..CELLS).filter(|c| ends >> c & 1 == 1).collect();
                    format!("{{\"lines\":[{lines}],\"cells\":{cells:?}}}")
                })
                .collect(),
        );
        let history = join(
            self.history
                .iter()
                .map(|(p, why)| format!("{{\"commit\":\"{}\",\"why\":\"{why}\"}}", hex(p)))
                .collect(),
        );
        Ok(format!(
            "{{\"before\":{},\"after\":{},\"same\":{},\"prefers\":{},\"patterns\":{:?},\"tactic\":{},\"columns\":[{columns}],\"operations\":{operations},\"uses\":{uses},\"examined\":{},\"ran\":{},\"provenance\":{},\"history\":[{history}]}}",
            a.before, a.after, a.same,
            a.prefers.map_or("null".into(), |p| format!("{p:?}")),
            self.held, self.built, a.cost.examined, a.cost.ran,
            self.provenance().map_or("null".into(), |p| format!("\"{}\"", hex(&p))),
        ))
    }
}
fn publish(
    store: &mut Store<'static>,
    repository: &mut Repository,
    next: Commit,
    why: &str,
) -> Result<Pin, String> {
    let note = Note {
        kind: NOTE.into(),
        data: format!("{} {why}", hex(&next.pin())).into_bytes(),
    };
    repository.publish(BRANCH, &next, &[note]).map_err(say)?;
    next.admit(store).map_err(say)
}
/// The first of the best, as the frozen player chooses.
fn best(z: &[f32; 7]) -> u8 {
    (1..7).fold(0, |b, i| if z[i] > z[b] { i } else { b }) as u8
}
