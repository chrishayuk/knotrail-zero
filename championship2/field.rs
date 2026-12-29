// Extend a disposable copy of the original tournament driver. Keeping its
// original loaders matters for the stateful shared and frame controllers.
use super::*;
use zero_iii::{Engine as Modern, Role};

enum Seat {
    Old(Box<field::Engine>),
    New(Box<Modern>),
    Conventional(Player),
}
impl Seat {
    fn load(d: &Dirs, name: &str) -> Self {
        let role = match name {
            "iii-direct" => Role::Direct,
            "iii-guided" => Role::Guided,
            "iii-champion" => Role::Champion,
            "0" => return Self::Conventional(Player::Random),
            _ => {
                return match name.parse::<u32>() {
                    Ok(n) => Self::Conventional(Player::rollout(n)),
                    Err(_) => Self::Old(Box::new(field::engine(d, name))),
                };
            }
        };
        Self::New(Box::new(Modern::new(role)))
    }
    fn act(&mut self, x: State, owner: usize, rng: &mut Rng) -> Move {
        match self {
            Self::Old(p) => p.act(x, owner, rng, None),
            Self::New(p) => (p.decide(x, 100, || false).action, NONE),
            Self::Conventional(p) => (p.choose(&C4, &x, rng), NONE),
        }
    }
}

const NEW: [&str; 3] = ["iii-direct", "iii-guided", "iii-champion"];
const OLD: [&str; 3] = ["pooled-3", "joint-mirror", "mirror-ema"];

fn paired(d: &Dirs, event: &str, a: &str, b: &str, count: usize) {
    let mut seats = [Seat::load(d, a), Seat::load(d, b)];
    for (k, line) in include_str!(concat!(env!("CARGO_MANIFEST_DIR"), "/openings.txt"))
        .lines()
        .take(count)
        .enumerate()
    {
        for first in 0..2 {
            let mut moves = line.to_string();
            let mut x = zero_iii::parse(line).unwrap();
            let mut owners = [NONE; 2];
            let id = (2 * k + first) as u64;
            let mut rng = [Rng::of(309002, 1, id), Rng::of(309002, 2, id)];
            let mut used = [0.; 2];
            let mut calls = [0; 2];
            loop {
                let j = first ^ (moves.len() % 2);
                if let Some(z) = C4.outcome(&x) {
                    let score = (1. + if j == 0 { z } else { -z }) as u8;
                    println!(
                        "{event} {a} {b} {id} {moves} {score} {} {} {:.3} {:.3}",
                        calls[0],
                        calls[1],
                        used[0] * 1e6,
                        used[1] * 1e6
                    );
                    break;
                }
                let t = cpu();
                let (m, o) = seats[j].act(x, owners[j], &mut rng[j]);
                used[j] += cpu() - t;
                calls[j] += 1;
                assert!(C4.moves(&x).as_slice().contains(&m));
                x = C4.play(&x, m);
                moves.push((b'0' + m) as char);
                owners[j] = o;
            }
        }
    }
}

pub(super) fn run(d: &Dirs, stage: &str) {
    match stage {
        "ii-league" => {
            let mut all = field::finalists(d);
            assert_eq!(all.len(), 15);
            all.extend(NEW.map(String::from));
            for (i, a) in all.iter().enumerate() {
                for b in &all[i + 1..] {
                    paired(d, "league", a, b, 64);
                }
            }
        }
        "ii-duels" => {
            for (a, b) in NEW.into_iter().zip(OLD) {
                paired(d, "duel", a, b, 512);
            }
        }
        "ii-positions" => {
            let mut s = Rng::new(0);
            let positions = fs::read_to_string("work/ii/positions.txt").unwrap();
            for id in NEW.into_iter().chain(OLD) {
                let mut p = Seat::load(d, id);
                let actions: String = positions
                    .lines()
                    .map(|line| {
                        let (a, _) = p.act(zero_iii::parse(line).unwrap(), NONE, &mut s);
                        (b'0' + a) as char
                    })
                    .collect();
                println!("{id} {actions}");
            }
        }
        _ => {
            let a = stage.strip_prefix("ii-ladder-").unwrap();
            assert!(NEW.contains(&a) || OLD.contains(&a));
            for b in ["0", "30", "100", "300", "1000", "3000", "10000"] {
                paired(d, "ladder", a, b, 192);
            }
        }
    }
}
