mod history;
use sha2::{Digest, Sha256};
use std::io;
fn hash(data: &[u8]) -> String {
    knotrail_zero::knot::hex(&Sha256::digest(data).into())
}
type Measures = Vec<(String, Option<i64>)>;
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("vi") => history::verify(args[2].clone().into())?,
        Some("pin") => println!("{}", history::pin(args[2].as_ref())?),
        Some("qualify") => {
            let [a, b]: [Measures; 2] = serde_json::from_reader(io::stdin())?;
            println!(
                "{}",
                serde_json::to_string(&knotrail_learn::qualify(&a, &b)?)?
            );
        }
        _ => cycle(&args)?,
    }
    Ok(())
}
fn cycle(args: &[String]) -> Result<(), String> {
    use knotrail_zero::foundation::{begin, change, inspect, step, Authority};
    use serde_json::json;
    let db = args.get(2).ok_or("missing repository")?.as_ref();
    let value = match args[1].as_str() {
        "begin" => json!(begin(
            db,
            serde_json::from_reader(io::stdin()).map_err(|e| e.to_string())?
        )?),
        "step" => step(db)?,
        "change" if args.len() == 6 => json!(change(
            db,
            args[3].parse().map_err(|_| "invalid index")?,
            Authority {
                discovery: args[4].parse().map_err(|_| "invalid discovery flag")?,
                execution: args[5].parse().map_err(|_| "invalid execution flag")?
            }
        )?),
        "inspect" => inspect(
            db,
            args.get(3).map(String::as_str),
            &serde_json::from_reader(io::stdin()).map_err(|e| e.to_string())?,
        )?,
        _ => return Err("expected begin, step, change, inspect, vi, pin or qualify".into()),
    };
    println!("{value}");
    Ok(())
}
