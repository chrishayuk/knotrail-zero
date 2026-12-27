//! Reading and making declarations.
use knotrail::{ordered2::*, Pin};

pub fn say<E: std::fmt::Debug>(e: E) -> String {
    format!("{e:?}")
}
pub fn hex(p: &Pin) -> String {
    p.iter().map(|b| format!("{b:02x}")).collect()
}
pub fn body(label: &str, properties: &[(&str, Value<'_>)]) -> Result<Body, String> {
    Body::new(label, 1, properties).map_err(say)
}
pub fn uint(r: &Record<'_>, name: &str) -> Result<u64, String> {
    match r.get(name) {
        Some(Value::Uint(v)) => Ok(v),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
pub fn float(r: &Record<'_>, name: &str) -> Result<f64, String> {
    match r.get(name) {
        Some(Value::Float(v)) => Ok(v),
        // A value that is not finite is kept as its bits.
        Some(Value::Uint(v)) => Ok(f64::from_bits(v)),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
pub fn text<'a>(r: &Record<'a>, name: &str) -> Result<&'a str, String> {
    match r.get(name) {
        Some(Value::Text(v)) => Ok(v),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
/// Knotrail stores only finite numbers as floats.
pub fn number<'a>(v: f64) -> Value<'a> {
    if v.is_finite() {
        Value::Float(v)
    } else {
        Value::Uint(v.to_bits())
    }
}
