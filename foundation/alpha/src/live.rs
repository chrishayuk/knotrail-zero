//! A fresh trial starts with neither permission. Cold Learn standing controls
//! both scoring and eligibility for the next nomination.
use super::*;
use zero::{Authority, Game};
fn scope(game: Game, definition: &J) -> String {
    let panels = &definition["evidence"];
    if panels[0]
        .as_str()
        .is_some_and(|v| v.starts_with("results/"))
    {
        format!("XII/{game:?}/paired-weighted-6/greedy/once/v1")
    } else {
        format!("F2/{game:?}/paired-weighted-6/greedy/once/v1/{panels}")
    }
}

fn validate(path: &Path, game: Game) -> Result<Vec<J>> {
    let program = serde_json::to_value(zero::restore(path, game)?)?;
    let ledger = read(path)?;
    let rows = ledger["rows"].as_array().ok_or("missing ledger")?;
    let rules = program["entries"].as_array().ok_or("missing rules")?;
    if rows.len() != rules.len() {
        return Err("incomplete trial, recover from last complete pin".into());
    }
    for (r, a) in rules.iter().zip(rows) {
        let d = &a["definition"];
        if a["scope"] != scope(game, d)
            || r["rule"] != d["rule"]
            || r["accepted"] != d["accepted"]
            || r["authority"]["discovery"] != a["promote"]
            || r["authority"]["execution"] != a["execute"]
        {
            return Err("unqualified programme change".into());
        }
    }
    Ok(rows.clone())
}

pub(super) fn step(path: &Path, game: Game) -> Result<J> {
    let prior = validate(path, game)?;
    let mut trial = zero::acquire(
        path,
        Authority {
            discovery: false,
            execution: false,
        },
    )?;
    let i = prior.len() as Id;
    if trial["index"] != i {
        return Err("stale trial".into());
    }
    let accepted = trial["accepted"].as_bool().ok_or("missing verdict")?;
    // All earlier trials constrain what can be nominated. A rule which
    // consumes an earlier predicate cites the exact grant that enabled it.
    let parent = trial["rule"]["parent"].as_u64();
    let origin = |j: usize| trial["evidence"][j].as_str().unwrap().to_owned();
    let mut origins = vec![origin(0)];
    // Earlier private tests affected the deployed baseline. Reusing that
    // panel must remain visible, including decisions to reject candidates.
    if i > 0 {
        origins.push(origin(1));
    }
    {
        let (mut db, mut s, mut h) = open(path)?;
        if trial["revision"] != hex(&h.head()) {
            return Err("moved trial head".into());
        }
        register(
            &mut db,
            &mut s,
            &mut h,
            i,
            Item {
                definition: trial.clone(),
                producers: vec![],
                scope: scope(game, &trial),
                origins,
                checks: vec![origin(1)],
                complete: false,
                parents: (0..i).filter(|p| Some(*p) != parent).collect(),
                promoted: parent.into_iter().collect(),
                execute: accepted,
                promote: accepted,
                reason: trial["criterion"]
                    .as_str()
                    .ok_or("missing criterion")?
                    .to_string(),
            },
        )?;
    }
    let receipt = read(path)?;
    let row = &receipt["rows"][i as usize];
    if row["scope"] != scope(game, &trial) {
        return Err("wrong deployment".into());
    }
    let mask = Authority {
        discovery: row["promote"].as_bool().unwrap(),
        execution: row["execute"].as_bool().unwrap(),
    };
    if mask.discovery || mask.execution {
        zero::change(path, i as usize, mask)?;
    }
    validate(path, game)?;
    trial["granted"] = json!(mask);
    trial["overlap"] = row["overlap"].clone();
    trial["revision"] = read(path)?["pin"].clone();
    Ok(trial)
}

pub(super) fn export(path: &Path, game: Game) -> Result<J> {
    validate(path, game)?;
    Ok(serde_json::to_value(zero::restore(path, game)?)?)
}
