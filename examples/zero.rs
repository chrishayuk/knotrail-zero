//! The general loop. zero learn GAME FILE GENERATIONS SEED THREADS GAMES SIMS [RESERVE [PRACTICE STEPS]]
//! zero train GAME FOLDER SEED THREADS [RESERVE]    the whole way, from nothing to a player. FOLDER/player.knot
//! zero practise GAME FILE OUT THREADS STEPS GAMES RATE [RESERVE [PARENTS]]    games without search; files are exports
//! zero join GAME OUT PLAYER...    one player that adds up the votes of several
//! zero keep GAME FILE PLAYER [RESERVE]    put a practised player into the history that it came from
//! zero show GAME FILE           what it knows, for people
//! zero export GAME FILE OUT [GENERATION]    the player as text, or an earlier generation of it
//! zero play GAME FILE           one line in, BUDGET MOVES; one line out, MOVE 0 CPU_US 1 0. FILE is an export
//! zero against-search GAME FILE SIMS PAIRS THREADS SEED    without search, against plain search
use knotrail_zero::{
    arena::cpu,
    game::C4,
    general::{
        course,
        cycle::*,
        games::Othello,
        mind::{Mind, Ready},
        play, practise,
        store::Book,
        Rules,
    },
    par,
    rng::Rng,
};
use std::{collections::HashSet, env, fs, path::Path, time::Instant};
fn line<R: Rules>(g: &R, text: &str) -> R::State {
    text.bytes()
        .fold(g.start(), |s, c| g.play(&s, (c - b'0') as u16))
}
/// The reserved positions of a file, and what they are in a mirror. Connect Four only.
fn reserved<R: Rules>(g: &R, file: &str) -> HashSet<R::State> {
    let mut out = HashSet::new();
    for l in fs::read_to_string(file).unwrap().lines() {
        let other: String = l.bytes().map(|c| (b'6' - (c - b'0')) as char).collect();
        out.extend([line(g, l), line(g, &other)]);
    }
    out
}
fn run<R: Rules>(g: &R, a: &[String]) {
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    match a[1].as_str() {
        "learn" => {
            let mut cfg = Cfg::new(n(5) as u64, n(6));
            (cfg.play.games, cfg.play.sims) = (n(7), n(8) as u32);
            if let Some(steps) = a.get(10) {
                let steps = steps.parse().unwrap();
                cfg.practise.as_mut().unwrap().steps = steps;
                if steps == 0 {
                    cfg.practise = None;
                }
            }
            let reserve = a.get(9).map_or(HashSet::new(), |f| reserved(g, f));
            let mut c = Cycle::open(g, Path::new(&a[3]), cfg, reserve).unwrap();
            let t = Instant::now();
            while (c.generation as usize) < n(4) {
                println!("{} | {:.0} s", c.step().unwrap(), t.elapsed().as_secs_f32())
            }
        }
        "train" => {
            let cfg = course::Cfg::new(n(4) as u64, n(5));
            let reserve = a.get(6).map_or(HashSet::new(), |f| reserved(g, f));
            let mut c = course::Course::open(g, Path::new(&a[3]), cfg, reserve).unwrap();
            let t = Instant::now();
            while let Some(told) = c.step().unwrap() {
                println!("{told} | {:.0} s", t.elapsed().as_secs_f32())
            }
        }
        "practise" => {
            let mind = Mind::from_text(&fs::read_to_string(&a[3]).unwrap()).unwrap();
            let mut cfg = practise::Cfg::new(n(5));
            (cfg.steps, cfg.games, cfg.rate) = (n(6), n(7), a[8].parse().unwrap());
            let reserve = a.get(9).map_or(HashSet::new(), |f| reserved(g, f));
            if let Some(p) = a.get(10) {
                cfg.parents = p.parse().unwrap();
            }
            let (first, t) = (Ready::new(g, &mind), Instant::now());
            practise::practise(g, &mind, &cfg, &reserve, 1, |step, points, m| {
                fs::write(&a[4], m.to_text()).unwrap();
                let now = Ready::new(g, m);
                let (x, k) = play::duel(g, &now, &first, 1000, 6, &reserve, 9, cfg.threads);
                println!("step {step}: {} patterns, {:.1}% against its opponents in practice; best moves only, {:.1}% against the player it began as in {} games | {:.0} s", m.patterns.len(), 100. * points, 100. * x, 2 * k, t.elapsed().as_secs_f32());
            });
        }
        "keep" => {
            // A practised player goes into the history that it came from, as its next generation.
            let path = Path::new(&a[3]);
            let mut b = Book::open(path, &Book::read(path).unwrap()).unwrap();
            let holder = b.mind(b.tip).unwrap();
            let next = Mind::from_text(&fs::read_to_string(&a[4]).unwrap()).unwrap();
            let (x, y) = (Ready::new(g, &next), Ready::new(g, &holder));
            let reserve = a.get(5).map_or(HashSet::new(), |f| reserved(g, f));
            let (points, games) = play::duel(g, &x, &y, 1000, 4, &reserve, 77, 8);
            assert!(points > 0.5, "no better than the holder: {points}");
            let now = b.generation(b.tip).unwrap() + 1;
            let pin = b.finish(now, &holder, &next, true).unwrap();
            let again = Book::open(path, &Book::read(path).unwrap()).unwrap();
            assert_eq!(
                again.mind(again.tip).unwrap(),
                next,
                "the graph gives back another player"
            );
            println!(
                "generation {now}: {:.1}% against the holder in {} games, {}",
                100.0 * points,
                2 * games,
                knotrail_zero::general::store::name(&pin)
            );
        }
        "join" => {
            let read = |f: &String| Mind::from_text(&fs::read_to_string(f).unwrap()).unwrap();
            let all: Vec<Mind> = a[4..].iter().map(read).collect();
            let m = knotrail_zero::general::join::join(g, &all).expect("not the same shapes");
            fs::write(&a[3], m.to_text()).unwrap();
            println!(
                "{} patterns from {:?}",
                m.patterns.len(),
                all.iter().map(|m| m.patterns.len()).collect::<Vec<_>>()
            );
        }
        "show" | "export" => {
            let b = Book::open(Path::new(&a[3]), &Book::read(Path::new(&a[3])).unwrap()).unwrap();
            let pin = a.get(5).map_or(b.tip, |k| {
                let k: u32 = k.parse().unwrap();
                *(b.history().unwrap().iter())
                    .find(|p| b.generation(**p).unwrap() == k)
                    .expect("no such generation")
            });
            let m = b.mind(pin).unwrap();
            if a[1] == "export" {
                return fs::write(&a[4], m.to_text()).unwrap();
            }
            for s in b.sources(pin).unwrap() {
                let pin = knotrail_zero::general::store::name(&s.pin);
                println!(
                    "joined from {} generation {}, {pin}",
                    s.history, s.generation
                );
            }
            let mut by: Vec<u32> = (0..m.patterns.len() as u32).collect();
            by.sort_by(|x, y| {
                m.patterns[*y as usize]
                    .weight
                    .abs()
                    .total_cmp(&m.patterns[*x as usize].weight.abs())
            });
            for &i in by.iter().take(12) {
                println!("{:+.2} {}", m.patterns[i as usize].weight, m.show(g, i))
            }
        }
        "play" => {
            let r = Ready::new(
                g,
                &Mind::from_text(&fs::read_to_string(&a[3]).unwrap()).unwrap(),
            );
            for l in std::io::stdin().lines() {
                let (l, t) = (l.unwrap(), cpu());
                let m = r.choose(g, &line(g, l.split_once(' ').map_or("", |x| x.1).trim()));
                println!("{m} 0 {:.2} 1 0", (cpu() - t) * 1e6);
            }
        }
        _ => {
            let r = Ready::new(
                g,
                &Mind::from_text(&fs::read_to_string(&a[3]).unwrap()).unwrap(),
            );
            let (sims, ids) = (n(4) as u32, (0..n(5) as u64).collect::<Vec<_>>());
            let p = par::map(&ids, n(6), |_, &i| {
                let (mut rng, mut s, mut moves) = (Rng::of(n(7) as u64, 41, i), g.start(), vec![]);
                for _ in 0..6 {
                    g.moves(&s, &mut moves);
                    s = g.play(&s, moves[rng.below(moves.len())])
                }
                [true, false]
                    .map(|mut mine| {
                        let mut s = s.clone();
                        loop {
                            if let Some(v) = g.outcome(&s) {
                                return 0.5 + 0.5 * if mine { v } else { -v };
                            }
                            let m = if mine {
                                r.choose(g, &s)
                            } else {
                                let mut t = play::Search::new(g, None, &s);
                                t.run(sims, &mut rng);
                                let (m, n) = t.visits();
                                play::best(&m, &n)
                            };
                            (s, mine) = (g.play(&s, m), !mine);
                        }
                    })
                    .iter()
                    .sum::<f64>()
                    / 2.
            });
            let (k, mean) = (p.len() as f64, p.iter().sum::<f64>() / p.len() as f64);
            let sd = (p.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / (k - 1.) / k).sqrt();
            println!("{} without search against plain search with {sims} simulations: {:.2}% +- {:.2} over {} games", g.name(), 100. * mean, 196. * sd, 2 * p.len());
        }
    }
}
fn main() {
    let a: Vec<String> = env::args().collect();
    match a[2].as_str() {
        "connect-four" => run(&C4, &a),
        "othello" => run(&Othello, &a),
        g => panic!("no game {g}"),
    }
}
