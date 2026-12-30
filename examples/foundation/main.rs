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
        _ => return Err("expected vi, pin or qualify".into()),
    }
    Ok(())
}
