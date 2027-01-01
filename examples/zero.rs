//! The general loop. zero learn GAME FILE GENERATIONS SEED THREADS GAMES SIMS [RESERVE]
//! zero show GAME FILE           what it knows, for people
//! zero export GAME FILE OUT     the player as text
//! zero play GAME FILE           one line in, BUDGET MOVES; one line out, MOVE 0 CPU_US 1 0. FILE is an export
//! zero against-search GAME FILE SIMS PAIRS THREADS SEED    without search, against plain search
use knotrail_zero::{
    arena::cpu,
    game::C4,
    general::{
        cycle::*,
        games::Othello,
        mind::{Mind, Ready},
        play,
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
fn run<R: Rules>(g: &R, a: &[String]) {
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    match a[1].as_str() {
        "learn" => {
            let mut cfg = Cfg::new(n(5) as u64, n(6));
            (cfg.play.games, cfg.play.sims) = (n(7), n(8) as u32);
            let mut reserve = HashSet::new();
            if let Some(f) = a.get(9) {
                for l in fs::read_to_string(f).unwrap().lines() {
                    let other: String = l.bytes().map(|c| (b'6' - (c - b'0')) as char).collect();
                    reserve.extend([line(g, l), line(g, &other)]);
                }
            }
            let mut c = Cycle::open(g, Path::new(&a[3]), cfg, reserve).unwrap();
            let t = Instant::now();
            while (c.generation as usize) < n(4) {
                println!("{} | {:.0} s", c.step().unwrap(), t.elapsed().as_secs_f32())
            }
        }
        "show" | "export" => {
            let b = Book::open(Path::new(&a[3]), &Book::read(Path::new(&a[3])).unwrap()).unwrap();
            let m = b.mind(b.tip).unwrap();
            if a[1] == "export" {
                return fs::write(&a[4], m.to_text()).unwrap();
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
