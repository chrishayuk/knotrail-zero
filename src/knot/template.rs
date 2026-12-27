//! Learned terms as they are stored.
use super::names::*;
use super::record::*;
use crate::model::{Pred, Template, Term};
use knotrail::{ordered2::*, Id};

/// One term as it is stored.
pub struct Stored {
    pub id: Id,
    pub term: Term,
    pub matches: Vec<Id>,
}
pub fn preds_of(bytes: &[u8]) -> Result<Vec<Pred>, String> {
    if !bytes.len().is_multiple_of(PRED_BYTES) {
        return Err("a template of a wrong length".into());
    }
    Ok(bytes
        .chunks(PRED_BYTES)
        .map(|c| Pred {
            dy: c[0] as i8,
            dx: c[1] as i8,
            mask: c[2],
        })
        .collect())
}
pub fn bytes_of(t: &Template) -> Vec<u8> {
    t.preds
        .iter()
        .flat_map(|p| [p.dy as u8, p.dx as u8, p.mask])
        .collect()
}
/// The term that a declaration describes.
pub fn term_of(r: &Record<'_>) -> Result<Term, String> {
    let preds = match r.get(property::PREDS) {
        Some(Value::Bytes(b)) => preds_of(b)?,
        other => return Err(format!("a term with the template {other:?}")),
    };
    Ok(Term {
        template: Template { preds },
        weight: float(r, property::WEIGHT)?,
        born: uint(r, property::BORN)? as u32,
    })
}
/// The declaration of a term.
pub fn body_of(label: &str, t: &Term) -> Result<Body, String> {
    body(
        label,
        &[
            (property::WEIGHT, number(t.weight)),
            (property::BORN, Value::Uint(t.born as u64)),
            (property::PREDS, Value::Bytes(&bytes_of(&t.template))),
            (property::SHAPE, Value::Text(&t.template.show())),
        ],
    )
}
/// Whether the declaration has to be written again for this term.
pub fn differs(old: &Term, new: &Term) -> bool {
    old.weight.to_bits() != new.weight.to_bits() || old.born != new.born
}
/// A use with nothing special about it.
pub fn used(id: Id, target: Id, body: Body) -> EdgeDecl {
    EdgeDecl {
        id,
        target,
        port: 0,
        weight: 1.0,
        body,
    }
}
pub fn stored(g: &Graph<'_>) -> Result<(f64, Vec<Stored>), String> {
    let out = g.get(OUTPUT).map_err(say)?;
    let bias = float(&out.record, property::BIAS)?;
    let mut terms = vec![];
    for u in g.row(OUTPUT).map_err(say)?.uses() {
        let node = g.get(u.target).map_err(say)?;
        let r = node.record;
        if r.label != label::TERM {
            return Err(format!("the output uses a {}", r.label));
        }
        let term = term_of(&r)?;
        let matches = g
            .row(u.target)
            .map_err(say)?
            .uses()
            .iter()
            .map(|m| m.target)
            .collect();
        terms.push(Stored {
            id: u.target,
            term,
            matches,
        });
    }
    Ok((bias, terms))
}
