//! Isolated ordered2 consumer. Storage contains executable nodes, never a model file.
use knotrail::{ordered2::*, Id};
use knotrail_learn::{
    evidence::Permissions,
    history::{Decision, Evidence, History},
};
use knotrail_zero::knot::hex;
use serde_json::{json, Value as J};
use std::{
    collections::BTreeMap,
    env,
    fmt::Write as _,
    io::{self, BufRead},
};
type Res<T> = Result<T, Box<dyn std::error::Error>>;
const SCOPE: &str = "connect-four/direct/private";
const BR: &str = "main";
const ROOT: Id = 1;
const F1: Id = 2;
const TEACH: Id = 3;
const ACQ: Id = 6;
#[allow(dead_code)]
#[path = "../../../examples/relations/miner.rs"]
mod miner;
#[allow(dead_code)]
#[path = "../../../examples/relations/observe.rs"]
mod observe;
mod old;

struct Build {
    ed: Vec<Edit>,
    next: Id,
    edge: Id,
}
fn body(label: &str, props: &[(&str, Value)]) -> Body {
    Body::new(label, 1, props).unwrap()
}
impl Build {
    fn node(&mut self, b: Body) -> Id {
        let id = self.next;
        self.next += 1;
        self.ed.push(Edit::PutNode(id, b));
        id
    }
    fn row(&mut self, id: Id, uses: Vec<(&str, Id)>) {
        let edges = uses
            .into_iter()
            .map(|(label, target)| {
                self.edge += 1;
                EdgeDecl {
                    id: self.edge,
                    target,
                    port: 0,
                    weight: 1.,
                    body: body(label, &[]),
                }
            })
            .collect();
        self.ed.push(Edit::SetRow(id, edges))
    }
    fn forest(&mut self, name: &str, train: &str) -> Id {
        let mut lines = train.lines();
        let level: i64 = lines.next().unwrap().parse().unwrap();
        assert!((3..=5).contains(&level));
        let id = self.node(body(
            "sum",
            &[("name", Value::Text(name)), ("level", Value::Int(level))],
        ));
        let mut members = vec![];
        for s in lines {
            let mut words = s.split_whitespace().map(|w| w.parse::<i64>().unwrap());
            let n = words.next().unwrap() as u64;
            assert!((1..=127).contains(&n));
            let start = self.next;
            members.push(("add", start));
            for i in 0..n {
                let [key, cut, right, amount] = std::array::from_fn(|_| words.next().unwrap());
                if key < 0 {
                    assert_eq!(key, -1);
                    assert!(amount.abs() < 1_000_000);
                    self.node(body("contribution", &[("units", Value::Int(amount))]));
                } else {
                    assert!(
                        (0..31).contains(&cut)
                            && key < 229
                            && right as u64 > i + 1
                            && (right as u64) < n
                    );
                    let p = self.node(body("predicate", &[("threshold", Value::Int(cut))]));
                    self.row(
                        p,
                        vec![
                            ("observe", 100 + key as u64),
                            ("le", start + i + 1),
                            ("gt", start + right as u64),
                        ],
                    );
                }
            }
            assert!(words.next().is_none());
        }
        assert!(!members.is_empty());
        self.row(id, members);
        id
    }
}
fn int(r: Record, k: &str) -> i64 {
    match r.get(k).unwrap() {
        Value::Int(x) => x,
        _ => panic!("expected integer"),
    }
}
fn text<'a>(r: Record<'a>, k: &str) -> &'a str {
    match r.get(k).unwrap() {
        Value::Text(x) => x,
        _ => panic!("expected text"),
    }
}
fn links<'a>(g: &Graph<'a>, id: Id) -> Vec<Outgoing<'a>> {
    g.row(id).unwrap().uses().to_vec()
}
fn target(edge: &Outgoing, label: &str) -> Id {
    assert_eq!(edge.record.label, label);
    assert_eq!(edge.port, 0);
    assert_eq!(edge.weight, 1.);
    edge.target
}
fn publish(repo: &mut Repository, s: &mut Store, h: &mut History, c: Commit) -> Res<()> {
    if repo.head(BR)? != Some(h.head()) {
        return Err("stale".into());
    }
    let pin = repo.publish(BR, &c, &[])?;
    assert_eq!(c.admit(s)?, pin);
    h.advance(s, pin)?;
    Ok(())
}
fn append(repo: &mut Repository, s: &mut Store, h: &mut History, id: Id, d: Decision) -> Res<()> {
    let c = h.append(s, id, 50_000_000 + id * 10000, &d)?;
    publish(repo, s, h, c)
}
fn admit(
    repo: &mut Repository,
    s: &mut Store,
    h: &mut History,
    id: Id,
    ev: Vec<Evidence>,
) -> Res<()> {
    append(
        repo,
        s,
        h,
        id,
        Decision::Acquire {
            subject: ROOT,
            evidence: vec![],
            parents: vec![4, 5],
            offers: vec![ROOT],
            complete: false,
            reason: "typed player, ancestral coverage incomplete".into(),
        },
    )?;
    append(
        repo,
        s,
        h,
        id + 1,
        Decision::Qualify {
            acquisition: id,
            scope: SCOPE.into(),
            evidence: ev,
            complete: false,
            permissions: Permissions {
                execute: true,
                promote: false,
            },
            reason: "restricted to isolated comparisons and causal probes".into(),
        },
    )
}
fn install(path: &str, v: J) -> Res<()> {
    let mut b = Build {
        ed: vec![],
        next: 100,
        edge: 10_000_000,
    };
    for j in 0..229 {
        b.node(body("input", &[("index", Value::Int(j))]));
    }
    let p = &v["plan"];
    let keys = ["from", "to", "switch", "fallback", "blend"];
    b.ed.push(Edit::PutNode(
        ROOT,
        body(
            "choose",
            &keys.map(|k| (k, Value::Int(p[k].as_i64().unwrap()))),
        ),
    ));
    b.ed.push(Edit::PutNode(
        TEACH,
        body(
            "evidence",
            &[("manifest", Value::Text(v["manifest"].as_str().unwrap()))],
        ),
    ));
    let train: Vec<_> = v["sources"]
        .as_array()
        .unwrap()
        .iter()
        .map(|x| {
            let name = x.as_str().unwrap();
            let node = b.node(body("origin", &[("digest", Value::Text(name))]));
            Evidence {
                node,
                group: Some(name.into()),
            }
        })
        .collect();
    let checks: Vec<_> = v["checks"]
        .as_array()
        .unwrap()
        .iter()
        .map(|x| {
            let name = x.as_str().unwrap();
            let node = b.node(body("check", &[("group", Value::Text(name))]));
            Evidence {
                node,
                group: Some(name.into()),
            }
        })
        .collect();
    old::install(&mut b, &v["tables"]);
    let mut root = vec![("fallback", F1)];
    for (role, k) in [("old", "old"), ("member", "members"), ("pair", "pairs")] {
        let names = if k == "old" {
            vec!["old"]
        } else {
            p[k].as_array()
                .unwrap()
                .iter()
                .map(|z| z.as_str().unwrap())
                .collect()
        };
        for name in names {
            let id = b.forest(name, v["models"][name].as_str().unwrap());
            root.push((role, id));
        }
    }
    b.row(ROOT, root);
    let mut repo = Repository::create(std::path::Path::new(path), Durability::System)?;
    let mut s = repo.load(Verify::Now)?;
    let c = commit(&s, &[], &b.ed)?;
    let pin = repo.publish(BR, &c, &[])?;
    c.admit(&mut s)?;
    let mut h = History::open(&s, pin)?;
    append(
        &mut repo,
        &mut s,
        &mut h,
        4,
        Decision::Acquire {
            subject: TEACH,
            evidence: train,
            parents: vec![],
            offers: vec![TEACH],
            complete: false,
            reason: "prior fits, generation, nomination and paired-label sources".into(),
        },
    )?;
    append(
        &mut repo,
        &mut s,
        &mut h,
        5,
        Decision::Qualify {
            acquisition: 4,
            scope: "teaching".into(),
            evidence: vec![],
            complete: false,
            permissions: Permissions {
                execute: false,
                promote: true,
            },
            reason: "admit as research ingredient".into(),
        },
    )?;
    admit(&mut repo, &mut s, &mut h, ACQ, checks)?;
    println!("{}", hex(&h.head()));
    Ok(())
}

// Export is a disposable compilation. Both child pointers come from named edges.
fn flatten(g: &Graph, id: Id, tree: &mut Vec<[i64; 4]>, depth: usize) {
    assert!(depth <= 6);
    let r = g.get(id).unwrap().record;
    match r.label {
        "contribution" => tree.push([-1, 0, 0, int(r, "units")]),
        "predicate" => {
            let u = links(g, id);
            assert_eq!(u.len(), 3);
            let f = g.get(target(&u[0], "observe")).unwrap().record;
            assert_eq!(f.label, "input");
            let j = tree.len();
            tree.push([int(f, "index"), int(r, "threshold"), 0, 0]);
            flatten(g, target(&u[1], "le"), tree, depth + 1);
            tree[j][2] = tree.len() as i64;
            flatten(g, target(&u[2], "gt"), tree, depth + 1);
        }
        _ => panic!("unknown operator"),
    }
}
fn export(g: &Graph) -> J {
    let r = g.get(ROOT).unwrap().record;
    assert_eq!(r.label, "choose");
    let mut p = json!({"members":[],"pairs":[]});
    for k in ["from", "to", "fallback", "blend", "switch"] {
        p[k] = json!(int(r, k))
    }
    let mut models = json!({});
    let edges = links(g, ROOT);
    assert_eq!(target(&edges[0], "fallback"), F1);
    let mut ids = BTreeMap::new();
    for link in &edges[1..] {
        let id = link.target;
        let node = g.get(id).unwrap().record;
        assert_eq!(node.label, "sum");
        let name = text(node, "name");
        match link.record.label {
            "old" => assert_eq!(name, "old"),
            "member" => p["members"].as_array_mut().unwrap().push(json!(name)),
            "pair" => p["pairs"].as_array_mut().unwrap().push(json!(name)),
            _ => panic!("invalid route"),
        }
        let mut spec = format!("{}\n", int(node, "level"));
        let mut add = vec![];
        for e in links(g, id) {
            let mut tree = vec![];
            flatten(g, target(&e, "add"), &mut tree, 0);
            add.push((e.id, e.target));
            write!(&mut spec, "{}", tree.len()).unwrap();
            for [f, c, r, y] in tree {
                write!(&mut spec, " {f} {c} {r} {y}").unwrap();
            }
            spec.push('\n');
        }
        models[name] = json!(spec);
        ids.insert(name, add);
    }
    json!({"plan":p,"models":models,"ids":ids,"counts":g.counts().unwrap(),"manifest":text(g.get(TEACH).unwrap().record,"manifest")})
}
// Independent slow interpreter. Evaluate the pinned occurrences directly.
fn walk(g: &Graph, id: Id, x: &[usize], path: &mut Vec<Id>) -> i64 {
    path.push(id);
    let n = g.get(id).unwrap().record;
    if n.label == "contribution" {
        return int(n, "units");
    }
    assert_eq!(n.label, "predicate");
    let row = links(g, id);
    let key = int(g.get(target(&row[0], "observe")).unwrap().record, "index") as usize;
    let i = if x[key] <= int(n, "threshold") as usize {
        1
    } else {
        2
    };
    walk(
        g,
        target(&row[i], if i == 1 { "le" } else { "gt" }),
        x,
        path,
    )
}
fn probe(g: &Graph, v: J) -> J {
    let mut result = vec![];
    for req in v.as_array().unwrap() {
        let x: Vec<usize> = serde_json::from_value(req["x"].clone()).unwrap();
        let id = links(g, ROOT)
            .into_iter()
            .skip(1)
            .find(|e| {
                text(g.get(e.target).unwrap().record, "name") == req["name"].as_str().unwrap()
            })
            .unwrap()
            .target;
        let mut path = vec![];
        let mut values = vec![];
        for e in links(g, id) {
            values.push(walk(g, target(&e, "add"), &x, &mut path));
        }
        result.push(json!({"sum":values.iter().sum::<i64>(),"values":values,"path":path}));
    }
    json!(result)
}
fn main() -> Res<()> {
    let a: Vec<_> = env::args().collect();
    let op = &a[1];
    let path = &a[2];
    let input = || -> Res<J> { Ok(serde_json::from_reader(io::stdin())?) };
    if op == "install" {
        return install(path, input()?);
    }
    let mut repo = Repository::open(std::path::Path::new(path), Durability::System)?;
    let mut s = repo.load(Verify::Now)?;
    let head = repo.head(BR)?.ok_or("no head")?;
    let expected = &a[3];
    let pin = if op == "history" {
        History::open(&s, head)?
            .entries()
            .find(|e| hex(&e.revision) == *expected)
            .ok_or("unknown pin")?
            .revision
    } else {
        if hex(&head) != *expected {
            return Err("wrong graph revision".into());
        }
        head
    };
    let mut h = History::open(&s, pin)?;
    let id = h
        .entries()
        .filter(|d| matches!(d.decision, Decision::Acquire { subject: ROOT, .. }))
        .last()
        .ok_or("no acquisition")?
        .id;
    if !h.current().standing(id, SCOPE).is_some_and(|p| p.execute) {
        return Err("execution withheld".into());
    }
    let g = Graph::open(&s, pin)?;
    match op.as_str() {
        "history" | "export" => println!("{}", export(&g)),
        "walk" => println!("{}", probe(&g, input()?)),
        "base" => old::serve(&g)?,
        "mutate" => {
            let v = input()?;
            let subject = v["id"].as_u64().unwrap();
            let edit = match v["kind"].as_str().unwrap() {
                "remove" => Edit::RemoveEdge(subject),
                "substitute" => {
                    let mut e = g.edge(subject)?.declaration();
                    e.target = v["target"].as_u64().unwrap();
                    Edit::ReplaceEdge(e)
                }
                "threshold" | "units" => {
                    let n = g.get(subject)?.record;
                    let name = v["kind"].as_str().unwrap();
                    assert!(n.get(name).is_some());
                    Edit::PutNode(
                        subject,
                        body(n.label, &[(name, Value::Int(v["value"].as_i64().unwrap()))]),
                    )
                }
                _ => return Err("unknown edit".into()),
            };
            let c = commit(&s, &[pin], &[edit])?;
            publish(&mut repo, &mut s, &mut h, c)?;
            assert!(!h.current().standing(id, SCOPE).is_some_and(|p| p.execute));
            let invalid = hex(&h.head());
            admit(&mut repo, &mut s, &mut h, id + 2, vec![])?;
            println!("{}", json!({"invalidated":invalid,"pin":hex(&h.head())}));
        }
        _ => return Err("unknown command".into()),
    }
    Ok(())
}
