//! Same strategy roots and complete defence verifier as DIRECT-016.
use knotrail_zero::{arena::Player, game::C4, mind::Mind, par, rng::Rng, strategy::verify};
use std::{fs, sync::Arc};
fn main() {
    let players: Vec<_> = fs::read_to_string("results/investigate/students.sha256")
        .unwrap()
        .lines()
        .map(|r| r.split_whitespace().nth(1).unwrap())
        .filter(|p| p.ends_with(".model"))
        .map(|path| {
            let m = Mind::from_text(&fs::read_to_string(path).unwrap()).unwrap();
            Player::Direct(Arc::new(m.policy.compile(&C4)))
        })
        .collect();
    assert_eq!(players.len(), 145);
    let prior = fs::read_to_string("results/structure/proofs.txt").unwrap();
    let roots: Vec<_> = prior.lines().collect();
    for r in par::map(&roots, 6, |_, row| {
        let mut fields = row.split_whitespace();
        let group = fields.next().unwrap();
        let line = fields.next().unwrap();
        let s = line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let mut flags = String::new();
        for p in &players {
            let (flag, _, _) = verify(s, |_, pos| p.choose(&C4, &pos, &mut Rng::new(0)));
            assert!(matches!(flag, 'W' | 'F'));
            flags.push(flag);
        }
        assert!(flags.starts_with(fields.next().unwrap()));
        format!("{group} {line} {flags}")
    }) {
        println!("{r}");
    }
}
