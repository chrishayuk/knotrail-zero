//! Read-only address inspector. No current or historical permission to play.
use knotrail::ordered2::*;
use knotrail_zero::knot::hex;
use serde_json::{json, Value as J};
use std::env;
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let path = args.next().ok_or("need a database")?;
    let db = Repository::open(std::path::Path::new(&path), Durability::System)?;
    let pin = db.head("main")?.ok_or("missing head")?;
    if hex(&pin) != args.next().ok_or("need expected pin")? {
        return Err("wrong graph revision".into());
    }
    let s = db.load(Verify::Now)?;
    let graph = Graph::open(&s, pin)?;
    let mut result = json!({});
    for address in args {
        let id = address.parse()?;
        let node = graph.get(id)?;
        let mut props = json!({});
        for (key, val) in node.record.properties() {
            props[key] = match val {
                Value::Int(x) => json!(x),
                Value::Uint(x) => json!(x),
                Value::Float(x) => json!(x),
                Value::Text(x) => json!(x),
                Value::Bool(x) => json!(x),
                _ => return Err("opaque property".into()),
            }
        }
        let row = graph.row(id)?;
        let edges: Vec<J> = row
            .uses()
            .iter()
            .map(|e| json!({"id":e.id,"role":e.record.label,"target":e.target}))
            .collect();
        result[address] = json!({"label":node.record.label,"properties":props,"edges":edges});
    }
    println!("{result}");
    Ok(())
}
