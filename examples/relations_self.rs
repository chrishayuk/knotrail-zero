//! Independent acquisition stream. Inputs are six legal moves and a random seed.
//! No examination code, labels, inferred patterns or diagnostic weights.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    rng::Rng,
};
use std::io::{self, BufRead};

fn main() {
    let seed = std::env::args().nth(1).unwrap().parse().unwrap();
    let guide = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = guide.policy.compile(&C4);
    let v = guide.model.compile(&C4);
    for (i, input) in io::stdin().lock().lines().enumerate() {
        let mut line = input.unwrap();
        assert_eq!(line.len(), 6);
        let mut rng = Rng::of(seed, 77, i as u64);
        let mut s = line.bytes().fold(C4.start(), |b, c| C4.play(&b, c - b'0'));
        while C4.outcome(&s).is_none() {
            let mut t = Search::new(
                C4,
                s,
                Leaf::Ordered(&v, &p),
                Config::new(512),
                Rng::new(rng.draw()),
            );
            t.run();
            let mut visits = [0u32; 7];
            for (c, n, _) in t.moves() {
                visits[c as usize] = n;
            }
            let count = visits.iter().sum::<u32>();
            assert_eq!(count, 511);
            let action = if rng.unit() < 0.35 {
                let mut draw = rng.below(count as usize) as i32;
                visits
                    .iter()
                    .position(|&n| {
                        draw -= n as i32;
                        draw < 0
                    })
                    .unwrap() as u8
            } else {
                t.best().0
            };
            println!(
                "{i} {line} {action} {} {} {} {} {} {} {}",
                visits[0], visits[1], visits[2], visits[3], visits[4], visits[5], visits[6]
            );
            s = C4.play(&s, action);
            line.push(char::from(b'0' + action));
        }
    }
}
