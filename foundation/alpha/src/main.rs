//! Isolated consumer. Only the single-writer laboratory uses this executable.
use knotrail::{ordered2::*, Id};
use knotrail_learn::{
    evidence::{Independence, Permissions},
    history::{Decision, Evidence, History},
};
use knotrail_zero::{foundation as zero, knot::hex};
use serde::Deserialize;
use serde_json::{json, Value as J};
use std::{env, io, path::Path};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const MAIN: &str = "main";
// Above the experimental producer's index, panel chunks, predicates and trial records.
fn subject(i: Id) -> Id {
    10_000_000 + i * 4096
}
fn acquisition(i: Id) -> Id {
    subject(i) + 1
}
fn grant(i: Id) -> Id {
    subject(i) + 2
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Item {
    definition: J,
    scope: String,
    origins: Vec<String>,
    checks: Vec<String>,
    complete: bool,
    parents: Vec<Id>,
    promoted: Vec<Id>,
    execute: bool,
    promote: bool,
    reason: String,
    #[serde(default)]
    producers: Vec<(Id, Vec<String>)>,
}

fn record(id: Id, label: &str, value: &J) -> Result<Edit> {
    Ok(Edit::PutNode(
        id,
        Body::new(
            label,
            1,
            &[("payload", Value::Bytes(&serde_json::to_vec(value)?))],
        )?,
    ))
}
fn publish(repo: &mut Repository, s: &mut Store, h: &mut History, c: Commit) -> Result<()> {
    if repo.head(MAIN)? != Some(h.head()) {
        return Err("stale producer".into());
    }
    let pin = repo.publish(MAIN, &c, &[])?;
    if c.admit(s)? != pin {
        return Err("pin mismatch".into());
    }
    h.advance(s, pin)?;
    Ok(())
}
fn append(
    repo: &mut Repository,
    s: &mut Store,
    h: &mut History,
    id: Id,
    d: Decision,
) -> Result<()> {
    let c = h.append(s, id, 10000 * id, &d)?;
    publish(repo, s, h, c)
}

// Immutable snapshots keep a scoring mask edit distinct from a definition edit.
// Each observation ID identifies a receipt occurrence. Equal groups can recur.
fn register(
    repo: &mut Repository,
    s: &mut Store,
    h: &mut History,
    i: Id,
    item: Item,
) -> Result<()> {
    let root = subject(i);
    if item.origins.len() + item.checks.len() > 4000
        || item.scope.is_empty()
        || item.parents.iter().chain(&item.promoted).any(|p| *p >= i)
    {
        return Err("bad input or forward reference".into());
    }
    let mut edits = vec![record(root, "zero_definition", &item.definition)?];
    let mut evidence = |groups: Vec<String>| -> Result<Vec<Evidence>> {
        groups
            .into_iter()
            .map(|name| {
                let node = root + 32 + edits.len() as Id;
                edits.push(record(node, "zero_origin", &json!(name))?);
                Ok(Evidence {
                    node,
                    group: (!name.is_empty()).then_some(name),
                })
            })
            .collect()
    };
    let teaching = evidence(item.origins)?;
    let checks = evidence(item.checks)?;
    let c = commit(s, &[h.head()], &edits)?;
    publish(repo, s, h, c)?;
    // Assess the exact per-fold label producer against the groups it labelled.
    // Its acquisition ancestry can differ from the deployed suffix.
    if item.producers.len() > 2 {
        return Err("expected at most two folds".into());
    }
    for (j, (source, names)) in item.producers.iter().enumerate() {
        if !item.parents.contains(source) {
            return Err("undeclared producer".into());
        }
        let panel: Vec<_> = teaching
            .iter()
            .filter(|e| e.group.as_ref().is_some_and(|g| names.contains(g)))
            .cloned()
            .collect();
        if panel.len() != names.len() {
            return Err("missing group".into());
        }
        append(
            repo,
            s,
            h,
            root + 3 + j as Id,
            Decision::Qualify {
                acquisition: acquisition(*source),
                scope: format!("label-audit/{i}/{j}"),
                evidence: panel,
                complete: true,
                permissions: Permissions {
                    execute: false,
                    promote: false,
                },
                reason: "retrospective opening overlap only".into(),
            },
        )?;
    }
    let parents = item
        .parents
        .into_iter()
        .map(acquisition)
        .chain(item.promoted.into_iter().map(grant))
        .collect();
    append(
        repo,
        s,
        h,
        acquisition(i),
        Decision::Acquire {
            subject: root,
            parents,
            evidence: teaching,
            offers: vec![root],
            complete: item.complete,
            reason: "retain nominated definition including refusals".into(),
        },
    )?;
    append(
        repo,
        s,
        h,
        grant(i),
        Decision::Qualify {
            acquisition: acquisition(i),
            scope: item.scope,
            evidence: checks,
            complete: item.complete,
            permissions: Permissions {
                execute: item.execute,
                promote: item.promote,
            },
            reason: item.reason,
        },
    )
}

fn report(s: &Store, h: &History) -> Result<J> {
    let g = Graph::open(s, h.head())?;
    let view = h.current();
    let mut rows = vec![];
    let mut audits = serde_json::Map::new();
    for e in h.entries() {
        let Decision::Qualify {
            acquisition: a,
            scope,
            ..
        } = &e.decision
        else {
            continue;
        };
        let independence = match view.independence(e.id)? {
            Independence::DeclaredDisjoint => json!([]),
            Independence::Unknown => J::Null,
            Independence::Overlap(groups) => json!(groups),
        };
        if scope.starts_with("label-audit/") {
            audits.insert(scope.clone(), independence);
            continue;
        }
        let i = rows.len() as Id;
        if *a != acquisition(i) || e.id != grant(i) {
            return Err("unexpected event sequence".into());
        }
        let p = view.standing(*a, scope);
        let definition: J = match g.get(subject(i))?.record.get("payload") {
            Some(Value::Bytes(bytes)) => serde_json::from_slice(bytes)?,
            _ => return Err("missing definition".into()),
        };
        rows.push(
            json!({"definition":definition,"scope":scope,"execute":p.map(|x|x.execute),
            "promote":p.map(|x|x.promote),"overlap":independence}),
        );
    }
    Ok(json!({"pin":hex(&h.head()),"rows":rows,"audits":audits}))
}

fn open(path: &Path) -> Result<(Repository, Store<'static>, History)> {
    let db = Repository::open(path, Durability::System)?;
    let s = db.load(Verify::Now)?;
    let h = History::open(&s, db.head(MAIN)?.ok_or("empty database")?)?;
    Ok((db, s, h))
}
fn read(path: &Path) -> Result<J> {
    let (_, s, h) = open(path)?;
    report(&s, &h)
}

fn import(path: &Path) -> Result<J> {
    let items: Vec<Item> = serde_json::from_reader(io::stdin())?;
    let mut db = Repository::create(path, Durability::System)?;
    let mut s = db.load(Verify::Now)?;
    let c = commit(
        &s,
        &[],
        &[record(1, "zero_replay", &json!("research-only"))?],
    )?;
    db.publish(MAIN, &c, &[])?;
    let first = c.admit(&mut s)?;
    let mut h = History::open(&s, first)?;
    for (i, item) in items.into_iter().enumerate() {
        register(&mut db, &mut s, &mut h, i as Id, item)?;
    }
    report(&s, &h)
}
// One deliberate intervention on an isolated copy of the eight-path library.
fn withdraw(path: &Path, expected: &str, index: usize) -> Result<J> {
    let (mut repo, mut s, mut h) = open(path)?;
    let before = report(&s, &h)?;
    if before["pin"] != expected
        || Graph::open(&s, h.head())?.get(1)?.record.label != "zero_replay"
        || before["rows"][index]["execute"] != true
        || h.get(3).is_some()
    {
        return Err("unexpected library".into());
    }
    let c = commit(
        &s,
        &[h.head()],
        &[record(
            2,
            "zero_finding",
            &json!("counterfactual withdrawal"),
        )?],
    )?;
    publish(&mut repo, &mut s, &mut h, c)?;
    append(
        &mut repo,
        &mut s,
        &mut h,
        3,
        Decision::Revoke {
            target: grant(index as Id),
            finding: 2,
            reason: "measure selection under loss of one replay grant".into(),
        },
    )?;
    report(&s, &h)
}

fn revision(path: &Path, expected: &str) -> Result<J> {
    let (_, s, h) = open(path)?;
    let pin = h
        .entries()
        .find(|e| hex(&e.revision) == expected)
        .ok_or("not a recorded event")?
        .revision;
    report(&s, &History::open(&s, pin)?)
}
mod live;
fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let arg = |i: usize| args.get(i).map(String::as_str).ok_or("missing argument");
    let db = Path::new(arg(1)?);
    let result = match arg(0)? {
        "import" => import(db)?,
        "read" => read(db)?,
        "withdraw" => withdraw(db, arg(2)?, arg(3)?.parse()?)?,
        "revision" => revision(db, arg(2)?)?,
        "export" => live::export(db, serde_json::from_str(arg(2)?)?)?,
        "step" => live::step(db, serde_json::from_str(arg(2)?)?)?,
        _ => return Err("expected import/read/step/export/withdraw/revision".into()),
    };
    println!("{}", result);
    Ok(())
}
