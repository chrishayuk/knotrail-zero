//! Browser interface: text in, JSON out. "look MOVES" or "look -", and
//! "switch 0", "switch 1", "switch 2" or "switch tactic".
use std::cell::RefCell;
use std::path::Path;
use zero_iii::parse;
use zero_tactic::{Part, Tactic};

#[derive(Default)]
struct Page {
    input: Vec<u8>,
    output: String,
    tactic: Option<Tactic>,
}
thread_local! {
    static PAGE: RefCell<Page> = RefCell::default();
}
fn answer(p: &mut Page) -> Result<String, String> {
    let text = String::from_utf8(std::mem::take(&mut p.input)).map_err(|_| "not text")?;
    if p.tactic.is_none() {
        p.tactic = Some(Tactic::create(Path::new("/knotrail/tactic.knotrail"))?);
    }
    let t = p.tactic.as_mut().unwrap();
    match text.trim().split_once(' ') {
        Some(("look", at)) => {
            t.look(parse(if at == "-" { "" } else { at }).ok_or("not an open position")?)?;
        }
        Some(("switch", "tactic")) => {
            t.switch(Part::Tactic)?;
        }
        Some(("switch", k)) => {
            t.switch(Part::Pattern(k.parse().map_err(|_| "no such part")?))?;
        }
        _ => return Err("unknown request".into()),
    }
    t.json()
}
/// Room for a request of this length.
#[no_mangle]
pub extern "C" fn input(length: usize) -> *mut u8 {
    PAGE.with_borrow_mut(|p| {
        p.input = vec![0; length];
        p.input.as_mut_ptr()
    })
}
/// Answer it. Gives the length of the answer.
#[no_mangle]
pub extern "C" fn play() -> usize {
    PAGE.with_borrow_mut(|p| {
        p.output = answer(p)
            .unwrap_or_else(|e| format!("{{\"error\":\"{}\"}}", e.replace(['"', '\\'], "'")));
        p.output.len()
    })
}
#[no_mangle]
pub extern "C" fn output() -> *const u8 {
    PAGE.with_borrow(|p| p.output.as_ptr())
}
