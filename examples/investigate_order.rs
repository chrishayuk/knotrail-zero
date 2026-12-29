//! Post-freeze replay: expose all strict preferences, including nonwinning actions.
use knotrail_zero::{game::C4, mind::Mind, par};
use std::fs;
fn main() {
    let inputs = fs::read_to_string("results/structure/paths.txt").unwrap();
    let states: Vec<_> = inputs
        .lines()
        .map(|r| {
            r.split_whitespace()
                .nth(2)
                .unwrap()
                .bytes()
                .fold(C4.start(), |s, c| C4.play(&s, c - b'0'))
        })
        .collect();
    for line in fs::read_to_string("results/investigate/students.sha256")
        .unwrap()
        .lines()
    {
        let path = line.split_whitespace().nth(1).unwrap();
        if !path.ends_with(".model") {
            continue;
        }
        let name = std::path::Path::new(path)
            .file_stem()
            .unwrap()
            .to_str()
            .unwrap();
        if name != "direct"
            && (!name.ends_with("-4")
                || !["binary", "supported", "challenge", "visits"]
                    .contains(&name.split('-').next().unwrap()))
        {
            continue;
        }
        let model = Mind::from_text(&fs::read_to_string(path).unwrap()).unwrap();
        let p = model.policy.compile(&C4);
        let bits = par::map(&states, 6, |_, s| {
            let moves = C4.moves(s);
            let mut z = [0.; 7];
            for &a in moves.as_slice() {
                z[a as usize] = p.raw(s, C4.landing(s, a));
            }
            let mut mask = 0u64;
            for &a in moves.as_slice() {
                for &b in moves.as_slice() {
                    if z[a as usize] > z[b as usize] {
                        mask |= 1 << (7 * a + b);
                    }
                }
            }
            format!("{mask:x}")
        });
        println!("{name} {}", bits.join(" "));
    }
}
