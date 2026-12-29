//! Generate only Zero experience. No external model, solver, or examination files.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    par,
    rng::Rng,
};
use std::fmt::Write;

fn main() {
    let teacher = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let v = teacher.model.compile(&C4);
    let p = teacher.policy.compile(&C4);
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    let games = par::map(&(0..1152).collect::<Vec<u64>>(), 8, |_, &id| {
        let mut rng = Rng::of(seed, 3, id);
        let mut line = String::new();
        let mut s = C4.start();
        for _ in 0..6 {
            let c = rng.below(7) as u8;
            s = C4.play(&s, c);
            line.push(char::from(b'0' + c));
        }
        let mut path = Vec::new();
        while C4.outcome(&s).is_none() {
            let mut t = Search::new(C4, s, Leaf::Ordered(&v, &p), Config::new(512), Rng::new(0));
            for _ in 0..100 {
                t.simulate();
            }
            let mut row = format!("{id} {line} {}", t.best().0);
            for (_, n, _) in t.moves() {
                write!(row, " {n}").unwrap();
            }
            t.run();
            let best = t.best().0;
            write!(row, " {best}").unwrap();
            let mut draw = rng.below(511) as i32;
            let mut sampled = None;
            for (c, n, _) in t.moves() {
                draw -= n as i32;
                if draw < 0 && sampled.is_none() {
                    sampled = Some(c);
                }
                write!(row, " {n}").unwrap();
            }
            let action = if rng.unit() < 0.35 {
                sampled.unwrap()
            } else {
                best
            };
            // Estimate the consequences of the two most visited alternatives.
            // Three further decisions bring the turn back to the original seat.
            let mut moves = t.moves();
            moves.sort_by_key(|(_, n, _)| std::cmp::Reverse(*n));
            for (c, _, _) in moves.into_iter().take(2) {
                let mut next = C4.play(&s, c);
                let mut future = String::new();
                let mut value = 0.;
                for step in 1..=4 {
                    if let Some(outcome) = C4.outcome(&next) {
                        value = if step % 2 == 0 { outcome } else { -outcome };
                        break;
                    }
                    let mut branch = Search::new(
                        C4,
                        next,
                        Leaf::Ordered(&v, &p),
                        Config::new(100),
                        Rng::new(0),
                    );
                    branch.run();
                    let (future_move, estimate) = branch.best();
                    if step == 4 {
                        value = estimate;
                    } else {
                        future.push(char::from(b'0' + future_move));
                        next = C4.play(&next, future_move);
                    }
                }
                write!(row, " {c}{future} {value:.7}").unwrap();
            }
            path.push((row, action));
            line.push(char::from(b'0' + action));
            s = C4.play(&s, action);
        }
        let mut z = C4.outcome(&s).unwrap() as i32;
        for (row, c) in path.iter_mut().rev() {
            z = -z;
            writeln!(row, " {c} {z}").unwrap();
        }
        path.into_iter().map(|(r, _)| r).collect::<String>()
    });
    for g in games {
        print!("{g}");
    }
}
