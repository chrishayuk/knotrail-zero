//! One writer per experiment. Each trial is executable on a private branch.
//! Main records the decision and the private pin, including refusals.
use super::*;
use crate::knot::hex;
use knotrail::{ordered2::*, Id, Pin};
use knotrail_learn::replay::reopen;
use serde_json::{json, Value as Json};
use std::path::Path;

const MAIN: &str = "main";
const INDEX: Id = 1;
const EVIDENCE: Id = 10;
const RULE: Id = 10000;
const DECISION: Id = 1000000;
const LIMIT: usize = 1000;

#[derive(Serialize, Deserialize)]
struct Index {
    count: usize,
    chunks: usize,
    game: Game,
}
struct State {
    index: Index,
    program: Program,
    evidence: Evidence,
}

fn edit(id: Id, label: &str, item: &impl Serialize) -> Result<Edit, String> {
    let bytes = serde_json::to_vec(item).map_err(say)?;
    Ok(Edit::PutNode(
        id,
        Body::new(label, 1, &[("record", Value::Bytes(&bytes))]).map_err(say)?,
    ))
}
fn bytes(g: &Graph<'_>, id: Id) -> Result<Vec<u8>, String> {
    match g.get(id).map_err(say)?.record.get("record") {
        Some(Value::Bytes(b)) => Ok(b.to_vec()),
        _ => Err("missing foundation record".into()),
    }
}
fn current(repo: &Repository) -> Result<Pin, String> {
    repo.head(MAIN).map_err(say)?.ok_or("missing main".into())
}
fn load(store: &Store<'_>, pin: &str) -> Result<State, String> {
    let g = reopen(store, pin).map_err(say)?;
    let index: Index = serde_json::from_slice(&bytes(&g, INDEX)?).map_err(say)?;
    if index.count > LIMIT || index.chunks as Id >= RULE - EVIDENCE {
        return Err("invalid index".into());
    }
    let mut raw = vec![];
    for i in 0..index.chunks {
        raw.extend(bytes(&g, EVIDENCE + i as Id)?)
    }
    let evidence: Evidence = serde_json::from_slice(&raw).map_err(say)?;
    let mut program = Program {
        game: index.game,
        entries: vec![],
    };
    for i in 0..index.count {
        let id = RULE + i as Id;
        let item: Entry = serde_json::from_slice(&bytes(&g, id)?).map_err(say)?;
        let r = g.row(id).map_err(say)?;
        let parents = r.uses();
        let expected = item.rule.parent.map(|j| RULE + j as Id);
        if item.rule.feature >= 15
            || item
                .rule
                .parent
                .is_some_and(|j| j >= i || !program.entries[j].accepted)
            || (!item.accepted && (item.authority.discovery || item.authority.execution))
            || parents.len() != usize::from(expected.is_some())
            || parents.first().map(|e| e.target) != expected
        {
            return Err("invalid dependency or unauthorised use".into());
        }
        program.entries.push(item);
    }
    Ok(State {
        index,
        program,
        evidence,
    })
}

/// Initialise from autonomous continuations only. Both panels travel with the repository.
pub fn begin(path: &Path, evidence: Evidence) -> Result<String, String> {
    let mut seen = HashSet::new();
    let game = evidence.discovery.game;
    evidence.discovery.validate(game, &mut seen)?;
    evidence.qualification.validate(game, &mut seen)?;
    if evidence.discovery.source == evidence.qualification.source {
        return Err("same evidence source".into());
    }
    let raw = serde_json::to_vec(&evidence).map_err(say)?;
    let mut edits = vec![];
    for (i, b) in raw.chunks(48000).enumerate() {
        if i as Id >= RULE - EVIDENCE - 1 {
            return Err("evidence capacity".into());
        }
        edits.push(Edit::PutNode(
            EVIDENCE + i as Id,
            Body::new("evidence", 1, &[("record", Value::Bytes(b))]).map_err(say)?,
        ))
    }
    edits.push(edit(
        INDEX,
        "foundation",
        &Index {
            game,
            count: 0,
            chunks: edits.len(),
        },
    )?);
    let mut repo = Repository::create(path, Durability::System).map_err(say)?;
    let store = repo.load(Verify::Now).map_err(say)?;
    let c = commit(&store, &[], &edits).map_err(say)?;
    repo.publish(MAIN, &c, &[]).map(|p| hex(&p)).map_err(say)
}

/// Admit only a qualified private computation. A rejected trial stays inspectable.
pub fn step(path: &Path) -> Result<Json, String> {
    acquire(
        path,
        Authority {
            discovery: true,
            execution: true,
        },
    )
}

/// The candidate is evaluated privately at full authority. A qualified proposal
/// can enter the library without changing scoring or becoming a parent yet.
pub fn acquire(path: &Path, permission: Authority) -> Result<Json, String> {
    let mut repo = Repository::open(path, Durability::System).map_err(say)?;
    let mut store = repo.load(Verify::Now).map_err(say)?;
    let tip = current(&repo)?;
    let State {
        mut index,
        program,
        evidence,
    } = load(&store, &hex(&tip))?;
    let i = index.count;
    if i >= LIMIT {
        return Err("trial limit".into());
    }
    let (rule, gain, tried) = program.propose(&evidence.discovery)?;
    index.count += 1;
    let id = RULE + i as Id;
    let mut candidate = Entry {
        rule,
        accepted: true,
        authority: Authority {
            discovery: true,
            execution: true,
        },
    };
    let mut edits = vec![
        edit(id, "predicate", &candidate)?,
        edit(INDEX, "foundation", &index)?,
    ];
    if let Some(j) = rule.parent {
        edits.push(Edit::SetRow(
            id,
            vec![EdgeDecl {
                id: 2 * DECISION + i as Id,
                target: RULE + j as Id,
                port: 0,
                weight: 1.,
                body: Body::new("requires", 1, &[]).map_err(say)?,
            }],
        ));
    }
    let trial = commit(&store, &[tip], &edits).map_err(say)?;
    let branch = format!("trial/{}", hex(&trial.pin()));
    let private = match repo.head(&branch).map_err(say)? {
        Some(pin) if pin == trial.pin() => pin,
        Some(p) if p != tip => return Err("inconsistent private branch".into()),
        old => {
            if old.is_none() {
                repo.branch(&branch, MAIN).map_err(say)?;
            }
            let p = repo.publish(&branch, &trial, &[]).map_err(say)?;
            trial.admit(&mut store).map_err(say)?;
            p
        }
    };
    let proposed = load(&store, &hex(&private))?;
    let result = compare(&program, &proposed.program, &evidence.qualification)?;
    let ok = accept(&result);
    let mut decision = json!({
        "base": hex(&tip), "trial": hex(&private), "index": i, "rule": rule,
        "discovery_gain": gain, "examined": tried, "qualification": result,
        "accepted": ok, "criterion": "net-positive-full-coverage-v1",
        "evidence": [evidence.discovery.source,evidence.qualification.source]
    });
    candidate.accepted = ok;
    candidate.authority = Authority {
        discovery: ok && permission.discovery,
        execution: ok && permission.execution,
    };
    decision["granted"] = json!(candidate.authority);
    edits[0] = edit(id, "predicate", &candidate)?;
    edits.push(edit(DECISION + i as Id, "decision", &decision)?);
    let next = commit(&store, &[tip], &edits).map_err(say)?;
    if current(&repo)? != tip {
        return Err("concurrent revision".into());
    }
    decision["revision"] = json!(hex(&repo.publish(MAIN, &next, &[]).map_err(say)?));
    Ok(decision)
}

/// An explicit permission revision. Discovery does not imply scoring permission.
pub fn change(path: &Path, index: usize, authority: Authority) -> Result<String, String> {
    let mut repo = Repository::open(path, Durability::System).map_err(say)?;
    let store = repo.load(Verify::Now).map_err(say)?;
    let tip = current(&repo)?;
    let mut program = load(&store, &hex(&tip))?.program;
    program.grant(index, authority)?;
    let next = commit(
        &store,
        &[tip],
        &[edit(
            RULE + index as Id,
            "predicate",
            &program.entries[index],
        )?],
    )
    .map_err(say)?;
    repo.publish(MAIN, &next, &[]).map(|p| hex(&p)).map_err(say)
}

/// Restore the current research policy without exposing unqualified trial heads.
/// Compile once per session. Calling choose requires only observations.
pub fn restore(path: &Path, game: Game) -> Result<Program, String> {
    let repo = Repository::open(path, Durability::System).map_err(say)?;
    let store = repo.load(Verify::Now).map_err(say)?;
    let program = load(&store, &hex(&current(&repo)?))?.program;
    if program.game != game {
        return Err("wrong game".into());
    }
    Ok(program)
}

/// Read an exact historical revision without moving the writer. Outcomes are
/// consulted only after the policy has been reconstructed.
pub fn inspect(path: &Path, revision: Option<&str>, panel: &Panel) -> Result<Json, String> {
    let repo = Repository::open(path, Durability::System).map_err(say)?;
    let store = repo.load(Verify::Now).map_err(say)?;
    let tip = hex(&current(&repo)?);
    let pin = revision.unwrap_or(&tip);
    let State {
        program, evidence, ..
    } = load(&store, pin)?;
    let mut seen = HashSet::new();
    for p in [&evidence.discovery, &evidence.qualification, panel] {
        p.validate(program.game, &mut seen)?;
    }
    let actions: Vec<_> = panel
        .rows
        .iter()
        .map(|r| program.choose(r.actions, &r.features))
        .collect();
    let empty = Program {
        game: program.game,
        entries: vec![],
    };
    let result = compare(&empty, &program, panel)?;
    Ok(json!({"pin":pin,"program":program,"actions":actions,"qualification":result}))
}
