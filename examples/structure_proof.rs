//! Independent verification only, after every student has been frozen.
use knotrail_zero::{arena::Player, game::C4, mind::Mind, par, rng::Rng, strategy::verify};
use std::{collections::HashSet, fs, path::Path, sync::Arc};
fn main() {
    let root = Path::new("results/structure");
    let players: Vec<_> = fs::read_to_string(root.join("students.sha256"))
        .unwrap()
        .lines()
        .map(|row| row.split_whitespace().nth(1).unwrap())
        .filter(|file| file.ends_with(".model"))
        .map(|path| {
            let m = Mind::from_text(&fs::read_to_string(path).unwrap()).unwrap();
            Player::Direct(Arc::new(m.policy.compile(&C4)))
        })
        .collect();
    assert_eq!(players.len(), 16);
    let mut seen = HashSet::new();
    for (group, input) in [
        ("original", "results/zero-iii/referee.txt"),
        ("fresh", "results/structure/family-labels.txt"),
    ] {
        let labels = fs::read_to_string(input).unwrap();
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
            let mut text = format!("{group} {line}");
            for p in &players {
                let (flag, n, witness) = verify(s, |_, pos| p.choose(&C4, &pos, &mut Rng::new(0)));
                text.push_str(&format!(" {flag} {n} {witness}"));
            }
            text
        }) {
            println!("{row}")
        }
    }
}
