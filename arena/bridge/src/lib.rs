//! The Arena's way into Knotrail Zero. Rust holds the rules, the positions, the
//! search and the learned graph. Swift draws what these functions return.
// The no_mangle entry points are exported for the C header only. Keep raw
// pointer calls inside the bridge and its tests on the Rust side.
mod third;
use knotrail_zero::arena::Kind;
use knotrail_zero::game::{Game, State, C4};
use knotrail_zero::knot::{hex, Evaluator, Run, OUTPUT};
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::mind::Mind;
use knotrail_zero::model::{Compiled, Model};
use knotrail_zero::policy::{softmax, CompiledPolicy};
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::Solver;
use std::ffi::{c_char, CStr, CString};

const GAME: Game = C4;
/// A learned evaluation, and a learned move policy if the text has one.
pub struct ZeroModel(Model, Option<CompiledPolicy>);
/// What a search reads, made ready for the board.
struct Knowledge {
    model: Compiled,
    policy: Option<CompiledPolicy>,
}
pub struct ZeroSearch {
    // Dropped before the model it reads.
    search: Option<Search<'static>>,
    model: *mut Knowledge,
}
impl Drop for ZeroSearch {
    fn drop(&mut self) {
        self.search = None;
        if !self.model.is_null() {
            // Made by Box::into_raw in zero_search, and nothing reads it now.
            drop(unsafe { Box::from_raw(self.model) });
        }
    }
}

fn give(text: String) -> *mut c_char {
    CString::new(text)
        .map(CString::into_raw)
        .unwrap_or(std::ptr::null_mut())
}
fn take<'a>(text: *const c_char) -> &'a str {
    if text.is_null() {
        return "";
    }
    unsafe { CStr::from_ptr(text) }.to_str().unwrap_or("")
}
fn quoted(text: &str) -> String {
    let mut out = String::from("\"");
    for c in text.chars() {
        match c {
            '"' | '\\' => out.extend(['\\', c]),
            c if (c as u32) < 32 => out += &format!("\\u{:04x}", c as u32),
            c => out.push(c),
        }
    }
    out + "\""
}
fn error(text: &str) -> *mut c_char {
    give(format!("{{\"error\":{}}}", quoted(text)))
}
fn list(items: impl IntoIterator<Item = String>) -> String {
    format!("[{}]", items.into_iter().collect::<Vec<_>>().join(","))
}
/// The position after some moves. None if a move is not legal or comes after
/// the end.
fn position(moves: &str) -> Option<State> {
    let mut s = GAME.start();
    for c in moves.bytes() {
        let mv = c.checked_sub(b'0')?;
        if GAME.outcome(&s).is_some() || !GAME.moves(&s).as_slice().contains(&mv) {
            return None;
        }
        s = GAME.play(&s, mv);
    }
    Some(s)
}
fn without(model: &Model, list: &str) -> Model {
    let gone: Vec<usize> = list
        .split(',')
        .filter_map(|i| i.trim().parse().ok())
        .collect();
    let mut m = model.clone();
    let mut i = 0;
    m.terms.retain(|_| {
        i += 1;
        !gone.contains(&(i - 1))
    });
    m
}
/// The number of a cell for Swift: row from the bottom * 7 + column.
fn cell(x: usize, y: usize) -> usize {
    y * GAME.w + x
}
/// The four in a row of a player, if any.
fn line_of(stones: u64) -> Vec<usize> {
    let mut out = vec![];
    for y in 0..GAME.h as i32 {
        for x in 0..GAME.w as i32 {
            for (dx, dy) in [(1, 0), (0, 1), (1, 1), (1, -1)] {
                let cells: Vec<(i32, i32)> = (0..GAME.k as i32)
                    .map(|i| (x + dx * i, y + dy * i))
                    .collect();
                let on = |&(x, y): &(i32, i32)| {
                    x >= 0
                        && y >= 0
                        && x < GAME.w as i32
                        && y < GAME.h as i32
                        && stones & GAME.bit(x as usize, y as usize) != 0
                };
                if cells.iter().all(on) {
                    out.extend(cells.iter().map(|&(x, y)| cell(x as usize, y as usize)));
                }
            }
        }
    }
    out.sort();
    out.dedup();
    out
}

#[no_mangle]
pub(crate) extern "C" fn zero_free(text: *mut c_char) {
    if !text.is_null() {
        drop(unsafe { CString::from_raw(text) });
    }
}
#[no_mangle]
pub(crate) extern "C" fn zero_board(moves: *const c_char) -> *mut c_char {
    let moves = take(moves);
    let Some(s) = position(moves) else {
        return error("a move that is not legal");
    };
    let first_to_move = moves.len() % 2 == 0;
    let (first, second) = if first_to_move {
        (s.mine, s.theirs)
    } else {
        (s.theirs, s.mine)
    };
    let mut cells = vec![0u8; GAME.cells()];
    for y in 0..GAME.h {
        for x in 0..GAME.w {
            let b = GAME.bit(x, y);
            cells[cell(x, y)] = if first & b != 0 {
                1
            } else if second & b != 0 {
                2
            } else {
                0
            };
        }
    }
    let over = GAME.outcome(&s);
    let winner = match over {
        Some(v) if v < 0.0 => {
            if first_to_move {
                2
            } else {
                1
            }
        }
        _ => 0,
    };
    let legal = if over.is_some() {
        vec![]
    } else {
        GAME.moves(&s).as_slice().to_vec()
    };
    give(format!(
        "{{\"cells\":{cells:?},\"turn\":{},\"legal\":{legal:?},\"over\":{},\"winner\":{winner},\"line\":{:?}}}",
        if first_to_move { 1 } else { 2 }, over.is_some(), line_of(s.theirs)
    ))
}
#[no_mangle]
pub(crate) extern "C" fn zero_model(text: *const c_char) -> *mut ZeroModel {
    match Mind::from_text(take(text)) {
        Some(mind) => {
            let policy = (!mind.policy.terms.is_empty()).then(|| mind.policy.compile(&GAME));
            Box::into_raw(Box::new(ZeroModel(mind.model, policy)))
        }
        None => std::ptr::null_mut(),
    }
}
#[no_mangle]
pub(crate) extern "C" fn zero_model_drop(model: *mut ZeroModel) {
    if !model.is_null() {
        drop(unsafe { Box::from_raw(model) });
    }
}
#[no_mangle]
pub(crate) extern "C" fn zero_terms(model: *const ZeroModel) -> *mut c_char {
    let Some(ZeroModel(m, _)) = (unsafe { model.as_ref() }) else {
        return error("no model");
    };
    give(list(m.terms.iter().enumerate().map(|(i, t)| {
        let tests = list(
            t.template
                .preds
                .iter()
                .map(|p| format!("{{\"x\":{},\"y\":{},\"mask\":{}}}", p.dx, p.dy, p.mask)),
        );
        format!(
            "{{\"id\":{i},\"weight\":{},\"born\":{},\"tests\":{tests}}}",
            t.weight, t.born
        )
    })))
}
#[no_mangle]
pub(crate) extern "C" fn zero_explain(
    model: *const ZeroModel,
    gone: *const c_char,
    moves: *const c_char,
) -> *mut c_char {
    let Some(ZeroModel(m, _)) = (unsafe { model.as_ref() }) else {
        return error("no model");
    };
    let Some(s) = position(take(moves)) else {
        return error("a move that is not legal");
    };
    let gone: Vec<usize> = take(gone)
        .split(',')
        .filter_map(|i| i.trim().parse().ok())
        .collect();
    let mut sum = m.bias;
    let mut terms = vec![];
    for (i, t) in m.terms.iter().enumerate() {
        let found: Vec<Vec<usize>> = t
            .template
            .placements(&GAME)
            .iter()
            .filter(|cells| {
                cells
                    .iter()
                    .all(|c| GAME.content(&s, c.x as i32, c.y as i32) & c.mask != 0)
            })
            .map(|cells| cells.iter().map(|c| cell(c.x, c.y)).collect())
            .collect();
        let count = Model::matches(&GAME, &t.template, &s);
        let part = t.weight * count as f64;
        let on = !gone.contains(&i);
        if on {
            sum += part;
        }
        terms.push(format!(
            "{{\"id\":{i},\"count\":{count},\"part\":{part},\"on\":{on},\"places\":{found:?}}}"
        ));
    }
    give(format!(
        "{{\"raw\":{sum},\"value\":{},\"bias\":{},\"terms\":{}}}",
        sum.tanh(),
        m.bias,
        list(terms)
    ))
}
#[no_mangle]
pub(crate) extern "C" fn zero_knotrail(
    model: *const ZeroModel,
    gone: *const c_char,
    moves: *const c_char,
) -> *mut c_char {
    let Some(ZeroModel(m, _)) = (unsafe { model.as_ref() }) else {
        return error("no model");
    };
    let Some(s) = position(take(moves)) else {
        return error("a move that is not legal");
    };
    let m = without(m, take(gone));
    static COUNT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let n = COUNT.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    let dir = std::env::temp_dir().join(format!("zero-arena-{}-{n}", std::process::id()));
    let made = (|| -> Result<String, String> {
        std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
        let mut e = Evaluator::create(&dir.join("model.knot"), &GAME)?;
        let commit = e.install(&m, "shown in the arena")?;
        let (nodes, uses) = e.counts(commit)?;
        let mut run = Run::tracing(&e, commit)?;
        let start = std::time::Instant::now();
        let raw = run.raw(&e, &s)?;
        let us = start.elapsed().as_micros();
        let (cause, provenance) = run.proof(0, OUTPUT).ok_or("no result is held")?;
        let same = raw.to_bits() == m.compile(&GAME).raw(&s).to_bits();
        Ok(format!(
            "{{\"raw\":{raw},\"same\":{same},\"commit\":\"{}\",\"cause\":\"{}\",\"provenance\":\"{}\",\"operations\":{nodes},\"uses\":{uses},\"microseconds\":{us}}}",
            hex(&commit), hex(&cause), hex(&provenance)
        ))
    })();
    let _ = std::fs::remove_dir_all(&dir);
    match made {
        Ok(text) => give(text),
        Err(e) => error(&e),
    }
}
#[no_mangle]
pub(crate) extern "C" fn zero_truth(moves: *const c_char, limit: u64) -> *mut c_char {
    let Some(s) = position(take(moves)) else {
        return error("a move that is not legal");
    };
    if GAME.outcome(&s).is_some() {
        return give("[]".into());
    }
    let mut solver = Solver::new(GAME, limit);
    give(list(GAME.moves(&s).as_slice().iter().map(|&m| {
        let v = solver
            .solve(&GAME.play(&s, m))
            .map(|v| (-v).to_string())
            .unwrap_or("null".into());
        format!("{{\"move\":{m},\"value\":{v}}}")
    })))
}
/// Direct policy scores at legal landing cells. No child position is evaluated.
#[no_mangle]
pub(crate) extern "C" fn zero_direct(model: *const ZeroModel, moves: *const c_char) -> *mut c_char {
    let Some(ZeroModel(_, Some(p))) = (unsafe { model.as_ref() }) else {
        return error("No move policy");
    };
    let Some(s) = position(take(moves)).filter(|x| GAME.outcome(x).is_none()) else {
        return error("No legal decision");
    };
    let start = std::time::Instant::now();
    let legal = GAME.moves(&s);
    let mut scores = Vec::new();
    let mut best = (0, f64::NEG_INFINITY);
    for &m in legal.as_slice() {
        let score = p.raw(&s, GAME.landing(&s, m));
        if score > best.1 {
            best = (m, score)
        }
        scores.push(score)
    }
    softmax(&mut scores);
    let elapsed = start.elapsed().as_micros();
    let rows = list(
        legal
            .as_slice()
            .iter()
            .zip(scores)
            .map(|(m, p)| format!(r#"{{"move":{m},"visits":0,"value":{p}}}"#)),
    );
    give(format!(
        r#"{{"simulations":0,"positions":1,"best":{},"value":0,"line":"","moves":{rows},"tree":[],"microseconds":{elapsed}}}"#,
        best.0
    ))
}
#[no_mangle]
pub(crate) extern "C" fn zero_search(
    model: *const ZeroModel,
    gone: *const c_char,
    moves: *const c_char,
    seed: u64,
) -> *mut ZeroSearch {
    let Some(s) = position(take(moves)) else {
        return std::ptr::null_mut();
    };
    if GAME.outcome(&s).is_some() {
        return std::ptr::null_mut();
    }
    let raw = match unsafe { model.as_ref() } {
        Some(ZeroModel(m, p)) => Box::into_raw(Box::new(Knowledge {
            model: without(m, take(gone)).compile(&GAME),
            policy: p.clone(),
        })),
        None => std::ptr::null_mut(),
    };
    let leaf = match unsafe { raw.as_ref() } {
        Some(k) => Kind::Ordered.leaf(Some(&k.model), k.policy.as_ref()),
        None => Leaf::Rollout,
    };
    let search = Search::new(GAME, s, leaf, Config::new(u32::MAX), Rng::new(seed));
    Box::into_raw(Box::new(ZeroSearch {
        search: Some(search),
        model: raw,
    }))
}
#[no_mangle]
pub(crate) extern "C" fn zero_search_drop(search: *mut ZeroSearch) {
    if !search.is_null() {
        drop(unsafe { Box::from_raw(search) });
    }
}
#[no_mangle]
pub(crate) extern "C" fn zero_search_step(
    search: *mut ZeroSearch,
    simulations: u32,
    branches: u32,
) -> *mut c_char {
    let Some(search) = (unsafe { search.as_mut() }).and_then(|s| s.search.as_mut()) else {
        return error("no search");
    };
    let start = std::time::Instant::now();
    for _ in 0..simulations {
        search.simulate();
    }
    let us = start.elapsed().as_micros();
    let (best, value) = search.best();
    let path = |p: &[u8]| p.iter().map(|m| m.to_string()).collect::<String>();
    let moves = list(
        search
            .moves()
            .into_iter()
            .map(|(m, n, q)| format!("{{\"move\":{m},\"visits\":{n},\"value\":{q}}}")),
    );
    let tree = list(
        search
            .branches(branches as usize)
            .into_iter()
            .map(|(p, n, q)| format!("{{\"path\":\"{}\",\"visits\":{n},\"value\":{q}}}", path(&p))),
    );
    give(format!(
        "{{\"simulations\":{},\"positions\":{},\"best\":{best},\"value\":{value},\"line\":\"{}\",\"moves\":{moves},\"tree\":{tree},\"microseconds\":{us}}}",
        search.sims, search.nodes(), path(&search.line())
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::arena::Player;
    use std::sync::Arc;

    fn read(p: *mut c_char) -> String {
        let text = unsafe { CStr::from_ptr(p) }.to_str().unwrap().to_string();
        zero_free(p);
        text
    }
    fn c(text: &str) -> CString {
        CString::new(text).unwrap()
    }
    #[test]
    fn a_shown_search_chooses_what_the_measured_player_chooses() {
        let text = include_str!("../../../bench/c4-seed-1.model");
        let model = zero_model(c(text).as_ptr());
        let compiled = Arc::new(Model::from_text(text).unwrap().compile(&GAME));
        for moves in ["", "3", "3342", "33445", "0123456"] {
            let search = zero_search(model, c("").as_ptr(), c(moves).as_ptr(), 1);
            // In pieces, as the screen does it.
            for _ in 0..30 {
                read(zero_search_step(search, 10, 50));
            }
            let shown = read(zero_search_step(search, 0, 50));
            zero_search_drop(search);
            let measured = Player::learned(300, Kind::Lookahead, &compiled).choose(
                &GAME,
                &position(moves).unwrap(),
                &mut Rng::new(9),
            );
            assert!(
                shown.contains(&format!("\"best\":{measured},")),
                "{moves}: {measured} {shown}"
            );
        }
        zero_model_drop(model);
    }
    #[test]
    fn a_player_with_a_policy_chooses_what_the_measured_one_chooses() {
        let text = include_str!("../../Players/seed-1-guided.model");
        let mind = Mind::from_text(text).unwrap();
        let model = zero_model(c(text).as_ptr());
        let value = Arc::new(mind.model.compile(&GAME));
        let order = Arc::new(mind.policy.compile(&GAME));
        for moves in ["", "3342", "33445", "0123456"] {
            let search = zero_search(model, c("").as_ptr(), c(moves).as_ptr(), 1);
            let shown = read(zero_search_step(search, 300, 0));
            zero_search_drop(search);
            let measured = Player::guided(300, Kind::Ordered, &value, &order).choose(
                &GAME,
                &position(moves).unwrap(),
                &mut Rng::new(9),
            );
            assert!(shown.contains(&format!("\"best\":{measured},")), "{moves}");
        }
        zero_model_drop(model);
    }
    #[test]
    fn championship_players_match_the_benchmark() {
        for name in ["direct", "guided", "champion"] {
            let source =
                std::fs::read_to_string(format!("../../results/championship/{name}.model"))
                    .unwrap();
            let mind = Mind::from_text(&source).unwrap();
            let model = zero_model(c(&source).as_ptr());
            let direct = name == "direct";
            let p = if direct {
                Player::Direct(Arc::new(mind.policy.compile(&GAME)))
            } else {
                mind.player(&GAME, 100)
            };
            for line in ["", "3342", "33445", "0123456", "65002345"] {
                let shown = if direct {
                    read(zero_direct(model, c(line).as_ptr()))
                } else {
                    let t = zero_search(model, c("").as_ptr(), c(line).as_ptr(), 1);
                    let shown = read(zero_search_step(t, 100, 0));
                    zero_search_drop(t);
                    shown
                };
                let measured = p.choose(&GAME, &position(line).unwrap(), &mut Rng::new(1));
                assert!(
                    shown.contains(&format!("\"best\":{measured},")),
                    "{name} {line} {shown}"
                );
            }
            assert!(read(zero_direct(model, c("0101010").as_ptr())).contains("error"));
            zero_model_drop(model)
        }
    }
    #[test]
    fn an_explanation_adds_up_and_knotrail_agrees() {
        let text = include_str!("../../../bench/c4-seed-2.model");
        let model = zero_model(c(text).as_ptr());
        for (gone, moves) in [("", "3342"), ("4,17", "33421")] {
            let told = read(zero_explain(model, c(gone).as_ptr(), c(moves).as_ptr()));
            let raw = without(&Model::from_text(text).unwrap(), gone)
                .raw(&GAME, &position(moves).unwrap());
            assert!(
                told.starts_with(&format!("{{\"raw\":{raw},")),
                "{raw} {}",
                &told[..80]
            );
            assert!(
                read(zero_knotrail(model, c(gone).as_ptr(), c(moves).as_ptr()))
                    .contains("\"same\":true")
            );
        }
        zero_model_drop(model);
    }
    #[test]
    fn a_board_ends_with_its_line_and_refuses_bad_moves() {
        let won = read(zero_board(c("0101010").as_ptr()));
        assert!(
            won.contains("\"over\":true,\"winner\":1,\"line\":[0, 7, 14, 21]"),
            "{won}"
        );
        for bad in ["01010101", "0000000", "7", "x"] {
            assert!(read(zero_board(c(bad).as_ptr())).contains("error"), "{bad}");
        }
        assert!(zero_search(std::ptr::null(), c("").as_ptr(), c("0101010").as_ptr(), 1).is_null());
    }
}
