//! Diagnostic only. No exports to the competitive player.
use knotrail_zero::game::{State, C4};
use std::io::{self, BufRead};
mod branch;
mod capacity;
mod fit;
mod miner;
mod observe;
mod packed;
mod player;
mod rules;
fn board(s: &str) -> State {
    s.bytes()
        .fold(State::default(), |state, c| C4.play(&state, c - b'0'))
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    if args[2].ends_with(".packed") || args[2].ends_with(".q8") {
        let mut packed = packed::Packed::open(&args[2]);
        player::serve(&args[1], |s| packed.scores(s, args[3] == "share"));
    } else if args[1] == "capacity" {
        capacity::run(&args[2], &args[3], args[4].parse().unwrap());
    } else if args[1] == "mine" {
        let states: Vec<_> = io::stdin()
            .lock()
            .lines()
            .map(|line| board(&line.unwrap()))
            .collect();
        miner::mine(&states, args[2] == "shuffle");
    } else if matches!(args[1].as_str(), "fit" | "gate") {
        let patterns: Vec<u64> = args[4]
            .split('/')
            .filter(|s| *s != "-")
            .map(|s| u64::from_str_radix(s, 16).unwrap())
            .collect();
        let layout = observe::Layout::new(&args[3], &patterns);
        if args[1] == "gate" {
            return rules::discover(
                &args[2],
                &layout,
                args[5].parse().unwrap(),
                args[6].parse().unwrap(),
                &args[7],
            );
        }
        let seed = args[5].parse().unwrap();
        let limit = args[6].parse().unwrap();
        let order = args[7].parse().unwrap();
        let passes = args[8].parse().unwrap();
        let penalty = args[9].parse().unwrap();
        let mut data = fit::Data::new(&args[2], &layout, seed);
        eprintln!(
            "boards={} actions={} inputs={} bins={} placements={}",
            data.examples,
            data.n,
            layout.fields.len(),
            layout.bins.len(),
            layout.edges.len()
        );
        let (mut model, codes) = match &args[10][..] {
            "tree" | "list" => branch::learn(&data, seed, limit, order, args[10] == "list"),
            "learn" | "random" => fit::learn(&data, seed, limit, order, args[10] == "random"),
            _ => panic!(),
        };
        data.inputs.clear();
        player::record(
            &format!("{}.initial", args[11]),
            &args[3],
            &patterns,
            &model,
        );
        fit::refit(&data, &mut model, &codes, passes, penalty);
        player::record(&args[11], &args[3], &patterns, &model);
    } else {
        let mut p = player::Player::open(&args[2]);
        let gate = args
            .get(4)
            .filter(|file| *file != "-")
            .map(|file| rules::Rules::load(file));
        if let Some(intervention) = args.get(5) {
            p.layout.disconnect(intervention);
        }
        let predict = |s: &State| {
            if let Some(z) = gate.as_ref().and_then(|g| g.run(&p.layout, s, &mut p.view)) {
                return z;
            }
            p.predict(s, &args[3])
        };
        if args[1] == "verify" {
            // Assessments only. Recheck against the original, independent
            // depth-first all-defences verifier. The policy sees just s.
            let choose = std::cell::RefCell::new(predict);
            for line in io::stdin().lock().lines() {
                let line = line.unwrap();
                let (status, n, path) = knotrail_zero::strategy::verify(board(&line), |_, s| {
                    player::choose(choose.borrow_mut()(&s))
                });
                println!("{line} {status} {n} {path}");
            }
        } else {
            player::serve(&args[1], predict);
        }
    }
}
