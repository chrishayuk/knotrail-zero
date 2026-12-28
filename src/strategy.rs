//! Against the frozen policy, does every legal defence lose?
//! A loss or draw needs one legal witness. An exhausted budget proves neither.
use crate::game::{State, C4};
const LIMIT: usize = 5_000_000;
fn tree(
    old: Option<State>,
    s: State,
    choose: &impl Fn(Option<State>, State) -> u8,
    left: &mut usize,
    line: &mut Vec<u8>,
) -> Option<bool> {
    if let Some(z) = C4.outcome(&s) {
        return Some(z > 0.);
    }
    *left = left.checked_sub(1)?;
    let m = choose(old, s);
    let t = C4.play(&s, m);
    line.push(m);
    if let Some(z) = C4.outcome(&t) {
        if z < 0. {
            line.pop();
            return Some(true);
        }
        return Some(false);
    }
    for &reply in C4.moves(&t).as_slice() {
        line.push(reply);
        if !tree(Some(s), C4.play(&t, reply), choose, left, line)? {
            return Some(false);
        }
        line.pop();
    }
    line.pop();
    Some(true)
}
/// Frozen Connect Four policy against all replies. W proves a win, F gives a
/// one-based counterexample, ? exhausts the budget. The count is policy calls.
pub fn verify(s: State, choose: impl Fn(Option<State>, State) -> u8) -> (char, usize, String) {
    verify_with_limit(s, choose, LIMIT)
}
/// As in [verify], with a caller-supplied policy-call budget.
pub fn verify_with_limit(
    s: State,
    choose: impl Fn(Option<State>, State) -> u8,
    limit: usize,
) -> (char, usize, String) {
    let mut left = limit;
    let mut line = vec![];
    let result = tree(None, s, &choose, &mut left, &mut line);
    let status = match result {
        Some(true) => 'W',
        Some(false) => 'F',
        None => '?',
    };
    let text = if result == Some(false) {
        let mut t = s;
        let mut prev = None;
        for (j, &m) in line.iter().enumerate() {
            assert!(C4.outcome(&t).is_none() && C4.moves(&t).as_slice().contains(&m));
            if j % 2 == 0 {
                assert_eq!(choose(prev, t), m);
                prev = Some(t)
            }
            t = C4.play(&t, m);
        }
        let z = C4.outcome(&t).unwrap();
        assert!(z == 0. || line.len().is_multiple_of(2));
        line.iter().map(|&x| char::from(b'1' + x)).collect()
    } else {
        "-".to_owned()
    };
    (status, limit - left, text)
}
#[cfg(test)]
mod tests {
    use super::*;
    fn at(line: &[u8]) -> State {
        line.iter().fold(C4.start(), |s, &m| C4.play(&s, m))
    }
    #[test]
    fn two_winning_ends_cover_every_legal_defence() {
        let s = at(&[1, 6, 2, 6]);
        let play = |_: Option<State>, s: State| {
            if C4.ply(&s) == 4 {
                3
            } else if s.theirs & 1 == 0 {
                0
            } else {
                4
            }
        };
        let (status, count, _) = verify(s, play);
        assert_eq!((status, count), ('W', 8));
        assert_eq!(verify_with_limit(s, play, 1), ('?', 1, "-".to_string()));
    }
    #[test]
    fn a_single_reply_can_refute_a_policy() {
        let s = at(&[6, 0, 5, 0, 6, 0]);
        let (status, _, line) = verify(s, |_, _| 4);
        assert_eq!(status, 'F');
        assert_eq!(line, "51");
    }
}
