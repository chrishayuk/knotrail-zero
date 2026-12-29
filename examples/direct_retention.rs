//! Post-fit only. Challenge all four frozen players against every defence.
use knotrail_zero::{arena::Player, game::C4, mind::Mind, par, rng::Rng, strategy::verify};
use std::{collections::HashSet, fs, sync::Arc};
fn main() {
    let root = std::path::Path::new("results/zero-iii");
    let manifest = fs::read_to_string(root.join("students.sha256")).unwrap();
    let mut players = vec![];
    for path in std::iter::once("results/championship/direct.model".into()).chain(
        manifest
            .lines()
            .map(|r| root.join(r.split_whitespace().nth(1).unwrap())),
    ) {
        let m = Mind::from_text(&fs::read_to_string(path).unwrap()).unwrap();
        players.push(Player::Direct(Arc::new(m.policy.compile(&C4))));
    }
    assert_eq!(players.len(), 4);
    let labels = fs::read_to_string(root.join("referee.txt")).unwrap();
    let mut seen = HashSet::new();
    let mut cases = vec![];
    for row in labels.lines() {
        let (line, labels) = row.split_once(' ').unwrap();
        if line.len() < 20 || !labels.contains('W') {
            continue;
        }
        let board = |reverse| {
            line.bytes().fold(C4.start(), |s, c| {
                C4.play(&s, if reverse { b'6' - c } else { c - b'0' })
            })
        };
        let s = board(false);
        if C4
            .moves(&s)
            .as_slice()
            .iter()
            .any(|&a| C4.outcome(&C4.play(&s, a)) == Some(-1.))
        {
            continue;
        }
        if seen.insert(s.min(board(true))) {
            cases.push((line, s));
        }
    }
    for row in par::map(&cases, 6, |_, &(line, s)| {
        let mut output = line.to_string();
        for p in &players {
            let (flag, n, witness) = verify(s, |_, pos| p.choose(&C4, &pos, &mut Rng::new(0)));
            output.push_str(&format!(" {flag} {n} {witness}"));
        }
        output
    }) {
        println!("{row}")
    }
}
