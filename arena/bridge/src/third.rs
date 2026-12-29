//! Arena uses the same fixed-budget decision as the championship executable.
use super::*;
use zero_iii::{Engine, Role};

#[no_mangle]
pub(crate) extern "C" fn zero_iii_play(
    role: u32,
    moves: *const c_char,
    simulations: u32,
) -> *mut c_char {
    let role = match (role, simulations) {
        (0, 0) => Role::Direct,
        (1, 1..=10_000) => Role::Guided,
        (2, 1..=10_000) => Role::Champion,
        _ => return error("Invalid Zero III role or budget"),
    };
    let Some(s) = zero_iii::parse(take(moves)) else {
        return error("No legal decision");
    };
    let mut player = Engine::new(role);
    let start = std::time::Instant::now();
    let d = player.decide(s, simulations, || false);
    let elapsed = start.elapsed().as_micros();
    let best = d.action;
    let sims = d.sims;
    let mut value = 0.;
    let mut weights = d.scores.map(|x| 4. * x as f64);
    softmax(&mut weights);
    let mut edges = vec![];
    let mut branches = vec![];
    for &m in GAME.moves(&s).as_slice() {
        let (_, n, q) =
            d.moves
                .iter()
                .find(|v| v.0 == m)
                .copied()
                .unwrap_or((m, 0, weights[m as usize]));
        if n > 0 {
            if m == best {
                value = q;
            }
            branches.push(format!(r#"{{"path":"{m}","visits":{n},"value":{q}}}"#));
        }
        edges.push(format!(r#"{{"move":{m},"visits":{n},"value":{q}}}"#));
    }
    let line = if sims == 0 {
        String::new()
    } else {
        best.to_string()
    };
    let rows = list(edges);
    let tree = list(branches);
    let positions = 1 + d.moves.iter().filter(|r| r.1 > 0).count();
    give(format!(
        r#"{{"simulations":{sims},"positions":{positions},"best":{best},"value":{value},"line":"{line}","moves":{rows},"tree":{tree},"microseconds":{elapsed},"rootOnly":true}}"#
    ))
}

#[test]
fn bounds_and_seven_replies() {
    let act = |role, line: &str, n| {
        let arg = CString::new(line).unwrap();
        let raw = zero_iii_play(role, arg.as_ptr(), n);
        let text = take(raw).to_string();
        zero_free(raw);
        text
    };
    let root = "13402631126055463";
    for (role, n) in [(0, 0), (1, 100), (2, 100)] {
        assert!(act(role, root, n).contains("\"best\":3"));
        for i in 0..7 {
            let response = if i == 4 || (i == 0 && role != 0) {
                2
            } else {
                4
            };
            let s = position(&format!("{root}3{i}")).unwrap();
            assert!(GAME.moves(&s).as_slice().contains(&response));
            assert_eq!(GAME.outcome(&GAME.play(&s, response)), Some(-1.));
            assert!(act(role, &format!("{root}3{i}"), n).contains(&format!("\"best\":{response}")));
        }
    }
    for (role, line, n) in [
        (1, "", 0),
        (0, "", 1),
        (3, "", 100),
        (2, "", 10001),
        (0, "7", 0),
        (0, "0101010", 0),
    ] {
        assert!(act(role, line, n).contains("error"));
    }
}
