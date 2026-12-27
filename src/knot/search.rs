//! A search as a graph, saved as changes.
use super::names::*;
use super::record::*;
use crate::dump::{DumpEdge, DumpNode, SearchDump};
use crate::game::{Game, State};
use knotrail::{ordered2::*, Id, Pin};
use std::collections::HashMap;
use std::path::Path;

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
        (property::GAME, Value::Text(&dump.game)),
        (property::RNG, Value::Uint(dump.rng)),
        (property::SIMULATIONS, Value::Uint(dump.sims)),
        (property::ROOT_MINE, Value::Uint(dump.root.0)),
        (property::ROOT_THEIRS, Value::Uint(dump.root.1)),
        (property::NODES, Value::Uint(dump.nodes.len() as u64)),
    ];
    edits.push(Edit::PutNode(SEARCH, body(label::SEARCH, &props)?));
    for (i, n) in dump.nodes.iter().enumerate() {
        let id = NODES + i as Id;
        let props = [
            (property::MINE, Value::Uint(n.mine)),
            (property::THEIRS, Value::Uint(n.theirs)),
            (property::PATH, Value::Uint(n.path)),
            (property::VISITS, Value::Uint(n.n as u64)),
        ];
        edits.push(Edit::PutNode(id, body(label::POSITION, &props)?));
    }
    for (i, n) in dump.nodes.iter().enumerate() {
        if n.edges.len() > MAX_MOVES {
            return Err("a position with too many moves".into());
        }
        let s = State {
            mine: n.mine,
            theirs: n.theirs,
        };
        let legal = game
            .filter(|g| g.outcome(&s).is_none())
            .map(|g| g.moves(&s));
        let mut row = vec![];
        for (slot, e) in n.edges.iter().enumerate() {
            let mut target = SEARCH;
            if let (Some(g), Some(moves)) = (&game, &legal) {
                if shared && moves.as_slice().contains(&e.mv) {
                    let child = g.play(&s, e.mv);
                    target = place
                        .get(&(child.mine, child.theirs))
                        .copied()
                        .unwrap_or(SEARCH);
                }
            }
            let props = [
                (property::MOVE, Value::Uint(e.mv as u64)),
                (property::VISITS, Value::Uint(e.n as u64)),
                (property::REWARD, number(e.w)),
                (property::PRIOR, number(e.prior)),
                (property::FIRST_VALUE, number(e.q0)),
            ];
            let id = EDGES | (i as Id) << MOVE_BITS | slot as Id;
            row.push(EdgeDecl {
                id,
                target,
                port: 0,
                weight: 1.0,
                body: body(role::MOVE, &props)?,
            });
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
/// Leave out of the edits what the graph already holds, so that a commit keeps
/// a history of changes and not a copy of the search. What is compared is the
/// graph itself. In a row that keeps its uses in their order only the uses
/// that differ are given.
pub fn only_what_differs(graph: &Graph<'_>, edits: Vec<Edit>) -> Result<Vec<Edit>, String> {
    let rows = graph.rows().map_err(say)?;
    let mut kept = vec![];
    for edit in edits {
        match edit {
            Edit::PutNode(id, body) => {
                let same = match graph.get(id) {
                    Ok(old) => old.record == body.record(),
                    Err(knotrail::Error::Missing) => false,
                    Err(e) => return Err(say(e)),
                };
                if !same {
                    kept.push(Edit::PutNode(id, body));
                }
            }
            Edit::SetRow(id, row) => {
                let old = match rows.row(id) {
                    Ok(old) => old,
                    Err(knotrail::Error::Missing) => {
                        kept.push(Edit::SetRow(id, row));
                        continue;
                    }
                    Err(e) => return Err(say(e)),
                };
                let old = old.uses();
                let same = |a: &Outgoing<'_>, b: &EdgeDecl| {
                    (a.id, a.target, a.port, a.weight.to_bits())
                        == (b.id, b.target, b.port, b.weight.to_bits())
                        && a.record == b.body.record()
                };
                if old.len() == row.len() && old.iter().zip(&row).all(|(a, b)| a.id == b.id) {
                    kept.extend(
                        old.iter()
                            .zip(row)
                            .filter(|(a, b)| !same(a, b))
                            .map(|(_, b)| Edit::ReplaceEdge(b)),
                    );
                } else {
                    kept.push(Edit::SetRow(id, row));
                }
            }
            other => kept.push(other),
        }
    }
    Ok(kept)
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
        Some(tip) => uint(
            &Graph::open(&store, tip)
                .map_err(say)?
                .get(SEARCH)
                .map_err(say)?
                .record,
            property::NODES,
        )?,
        None => 0,
    };
    let edits = search_edits(dump, before)?;
    let edits = match tip {
        Some(tip) => only_what_differs(&Graph::open(&store, tip).map_err(say)?, edits)?,
        None => edits,
    };
    let next = commit(&store, tip.as_slice(), &edits).map_err(say)?;
    let why = format!(
        "{} search of {} with {} simulations and {} positions",
        hex(&next.pin()),
        dump.game,
        dump.sims,
        dump.nodes.len()
    );
    let note = Note {
        kind: SEARCH_NOTE.into(),
        data: why.into_bytes(),
    };
    repository.publish(name, &next, &[note]).map_err(say)
}
/// Read a search back from the tip of the branch name.
pub fn load_search(file: &Path, name: &str) -> Result<SearchDump, String> {
    let repository = Repository::open(file, Durability::System).map_err(say)?;
    let store = repository.load(Verify::Now).map_err(say)?;
    let tip = repository
        .head(name)
        .map_err(say)?
        .ok_or(format!("there is no search {name}"))?;
    search_of(&Graph::open(&store, tip).map_err(say)?)
}
/// The search that a graph holds.
pub fn search_of(g: &Graph<'_>) -> Result<SearchDump, String> {
    let head = g.get(SEARCH).map_err(say)?.record;
    let count = uint(&head, property::NODES)?;
    let mut dump = SearchDump {
        game: text(&head, property::GAME)?.to_string(),
        rng: uint(&head, property::RNG)?,
        sims: uint(&head, property::SIMULATIONS)?,
        root: (
            uint(&head, property::ROOT_MINE)?,
            uint(&head, property::ROOT_THEIRS)?,
        ),
        nodes: Vec::with_capacity(count as usize),
    };
    let rows = g.rows().map_err(say)?;
    for i in 0..count {
        let r = g.get(NODES + i).map_err(say)?.record;
        let mut node = DumpNode {
            mine: uint(&r, property::MINE)?,
            theirs: uint(&r, property::THEIRS)?,
            path: uint(&r, property::PATH)?,
            n: uint(&r, property::VISITS)? as u32,
            edges: vec![],
        };
        for u in rows.row(NODES + i).map_err(say)?.uses() {
            let r = u.record;
            node.edges.push(DumpEdge {
                mv: uint(&r, property::MOVE)? as u8,
                n: uint(&r, property::VISITS)? as u32,
                w: float(&r, property::REWARD)?,
                prior: float(&r, property::PRIOR)?,
                q0: float(&r, property::FIRST_VALUE)?,
            });
        }
        dump.nodes.push(node);
    }
    Ok(dump)
}
