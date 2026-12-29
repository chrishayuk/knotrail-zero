//! Produce new evaluation trajectories, without running any student or solver.
use knotrail_zero::{arena::Player, game::C4, mind::Mind, rng::Rng};

fn main() {
    let openings = include_str!("../results/represent2/openings.txt");
    let guide = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let policies = [Player::Random, Player::rollout(30), guide.player(&C4, 100)];
    for (family, player) in policies.iter().enumerate() {
        for (index, start) in openings.lines().enumerate() {
            let mut rng = Rng::of(307040, family as u64, index as u64);
            let mut line = start.to_string();
            let mut s = start.bytes().fold(C4.start(), |p, c| C4.play(&p, c - b'0'));
            while C4.outcome(&s).is_none() {
                let c = player.choose(&C4, &s, &mut rng);
                assert!(C4.moves(&s).as_slice().contains(&c));
                s = C4.play(&s, c);
                line.push(char::from(b'0' + c));
            }
            println!("{family} {index} {line}");
        }
    }
}
