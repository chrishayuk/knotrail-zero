//! Historical VI operations stay in the original executable. Learn controls the
//! two cold replays and checks the actual opportunity, evidence and work receipts.
use knotrail::ordered2::{Durability, Repository, Value, Verify};
use knotrail_learn::{
    compare, replay::reopen, Failure, Lesson, Observation, Plan, Result, Step, Subject,
};
use knotrail_zero::knot::hex;
use serde_json::json;
use std::{
    cell::Cell,
    path::{Path, PathBuf},
    process::Command,
};

fn invalid(e: impl std::fmt::Debug) -> Failure {
    Failure::Invalid(format!("{e:?}"))
}

pub fn pin(path: &Path) -> Result<String> {
    let repo = Repository::open(path, Durability::System).map_err(invalid)?;
    let store = repo.load(Verify::Now).map_err(invalid)?;
    let tip = hex(&repo
        .head("main")
        .map_err(invalid)?
        .ok_or_else(|| invalid("missing head"))?);
    reopen(&store, &tip)?;
    Ok(tip)
}

const SOURCE: &str = "priority/3/16";
struct VI {
    root: PathBuf,
    serial: Cell<usize>,
}
struct Session {
    file: PathBuf,
    offered: bool,
    block: usize,
}
impl Session {
    fn run(&self, action: &str) -> Result<String> {
        let mut cmd = Command::new("work/vi/learn");
        cmd.args([action]).arg(&self.file);
        if action == "vi-step" {
            cmd.arg("1");
        }
        let out = cmd.output().map_err(invalid)?;
        if !out.status.success() {
            return Err(invalid(String::from_utf8_lossy(&out.stderr)));
        }
        String::from_utf8(out.stdout).map_err(invalid)
    }
    fn lesson(&self, index: usize) -> Result<Lesson> {
        let repo = Repository::open(&self.file, Durability::System).map_err(invalid)?;
        let store = repo.load(Verify::Now).map_err(invalid)?;
        let head = repo
            .head("main")
            .map_err(invalid)?
            .ok_or_else(|| invalid("missing graph"))?;
        let g = reopen(&store, &hex(&head))?;
        let uint = |id| match g.get(id).map_err(invalid)?.record.get("value") {
            Some(Value::Uint(x)) => Ok(x),
            _ => Err(invalid("missing counter")),
        };
        let mut scope = [("ordinary".into(), "VI/screen".into())]
            .into_iter()
            .collect::<std::collections::BTreeMap<_, _>>();
        if g.row(520)
            .map_err(invalid)?
            .uses()
            .iter()
            .any(|u| u.target == 522)
        {
            if g.get(522).map_err(invalid)?.record.get("examples") != Some(Value::Bytes(&[3, 16])) {
                return Err(invalid("wrong inherited address"));
            }
            scope.insert("directory".into(), SOURCE.into());
        }
        // Bind the ordered teaching and private panels, including candidate actions.
        let mut evidence = vec![];
        for id in [1, 2, 530, 531, 501, 502] {
            for entry in g.row(id).map_err(invalid)?.uses() {
                let r = g.get(entry.target).map_err(invalid)?;
                let Some(Value::Bytes(data)) = r.record.get("examples") else {
                    return Err(invalid("missing evidence"));
                };
                evidence.extend((data.len() as u64).to_le_bytes());
                evidence.extend(data);
            }
        }
        Ok(Lesson {
            id: format!("block-{index}"),
            seed: vec![uint(523)?],
            evidence: json!({"rows":uint(513)?,"digest":crate::hash(&evidence)}),
            budget: [
                ("screen".into(), 64),
                ("offers".into(), 8),
                ("trials".into(), 3),
            ]
            .into(),
            scope,
        })
    }
}
impl Subject for VI {
    type Run = Session;
    fn reopen(&self, _: &Plan) -> Result<Session> {
        let n = self.serial.get();
        self.serial.set(n + 1);
        let file = self.root.join(n.to_string()).join("state");
        Ok(Session {
            file,
            offered: true,
            block: 0,
        })
    }
    fn inspect(&self, s: &mut Session) -> Result<Observation> {
        let text = s.run("vi-show")?;
        let f: Vec<_> = text
            .lines()
            .next()
            .unwrap_or_default()
            .split_whitespace()
            .collect();
        if f.len() != 8 || f[2] != pin(&s.file)? || f[1] != s.block.to_string() {
            return Err(invalid("invalid snapshot"));
        }
        Ok(Observation {
            pin: f[2].into(),
            eligible: s.offered,
            panel: "VI-h0".into(),
            output: f[3].into(),
            measures: vec![("private-hits".into(), Some(f[6].parse().map_err(invalid)?))],
            detail: json!({"loss":f[4],"share":f[5]}),
        })
    }
    fn withhold(&self, s: &mut Session, target: &str) -> Result<String> {
        if target != SOURCE {
            return Err(invalid("unknown priority"));
        }
        s.offered = false;
        Ok(SOURCE.into())
    }
    fn advance(&self, s: &mut Session, _: &Lesson) -> Result<Step> {
        // Stage eligibility privately. Commit the index edit only after Learn
        // has compared the identical pre-lesson revisions.
        if s.block == 0 {
            let before = self.inspect(s)?.output;
            s.run(if s.offered { "vi-retain" } else { "vi-cut" })?;
            if self.inspect(s)?.output != before {
                return Err(invalid("changed incumbent"));
            }
        }
        let used = s.lesson(s.block)?;
        let trace = s.run("vi-step")?;
        if !trace.starts_with("offer 64 ")
            || trace.lines().next().unwrap().split_whitespace().count() != 34
            || trace.lines().filter(|r| r.starts_with("trial ")).count() != 3
        {
            return Err(invalid("changed budget"));
        }
        s.block += 1;
        Ok(Step {
            used,
            result: json!({"pin":pin(&s.file)?,"trace":trace}),
        })
    }
}
pub fn verify(root: PathBuf) -> Result<()> {
    let subject = VI {
        root: root.clone(),
        serial: Cell::new(0),
    };
    let start = Session {
        file: root.join("0/state"),
        offered: true,
        block: 0,
    };
    let plan = Plan {
        producer: "Zero-VI/1".into(),
        start: pin(&start.file)?,
        panel: "VI-h0".into(),
        target: SOURCE.into(),
        lessons: vec![start.lesson(0)?, start.lesson(1)?],
    };
    println!(
        "{}",
        serde_json::to_string(&compare(&subject, &plan)?).map_err(invalid)?
    );
    Ok(())
}
