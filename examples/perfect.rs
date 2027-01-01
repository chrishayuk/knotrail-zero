//! Lessons from a solver, for a player that should keep every win. Not the way
//! the published players learned: those never saw a solved position.
//! perfect promote MIND OUT IDEAS    see src/general/ideas.rs
//! perfect teach MIND OUT ROUNDS THREADS PASSES SEED BOARDS...
//! BOARDS has a line for each board: the moves from 0, the column that a player
//! chose there once or -, and the solver's score of each column (-1000 for a
//! full one). With a column, the board is one that Zero reaches when it moves
//! first and every reply is tried. With -, it is a board of an ordinary game.
//! A lesson is what the player says now, with the columns that give the best
//! result away taken out. So a board that it plays well asks for no change.
//! Boards that were ever played wrongly are all lessons, and so many of the
//! others for each. Early boards are repeated, since more hangs under them.
//! Only new patterns get votes: the votes that it has stay as they are.
use knotrail_zero::{
    game::C4,
    general::{
        grow::{self, Lesson},
        ideas,
        mind::{Mind, Ready},
        Rules,
    },
    par,
    policy::softmax,
    rng::Rng,
};
use std::{collections::HashMap, env, fs, time::Instant};

fn main() {
    let a: Vec<String> = env::args().collect();
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    if a[1] == "promote" {
        // perfect promote MIND OUT IDEAS: the largest votes become ideas to ask about.
        let mind = Mind::from_text(&fs::read_to_string(&a[2]).unwrap()).unwrap();
        let more = ideas::promote(&C4, &mind, n(4));
        for (k, rule) in more
            .ideas
            .iter()
            .enumerate()
            .skip(mind.ideas.len())
            .step_by(2)
        {
            let sorted = |i: u32| {
                let mut c = ideas::chain(&mind, i);
                c.sort();
                c.dedup();
                c
            };
            let from = (0..mind.patterns.len() as u32).find(|&i| sorted(i) == *rule);
            let told = from.map_or("its mirror image".into(), |i| {
                format!(
                    "{:+.2} {}",
                    mind.patterns[i as usize].weight,
                    mind.show(&C4, i)
                )
            });
            println!(
                "idea {} and, for the other side, {}: {told}",
                k / 2 * 2 + 1,
                k / 2 * 2 + 2
            );
        }
        return fs::write(&a[3], more.to_text()).unwrap();
    }
    let (g, threads, seed) = (&C4, n(5), n(7) as u64);
    let mind = Mind::from_text(&fs::read_to_string(&a[2]).unwrap()).unwrap();
    let ready = Ready::new(g, &mind);
    // One row for a board, and whether it was ever played wrongly.
    let mut rows: HashMap<String, (bool, bool, Vec<i32>)> = HashMap::new();
    for file in &a[8..] {
        for l in fs::read_to_string(file).unwrap().lines() {
            let w: Vec<&str> = l.split(' ').collect();
            if w.len() != 9 {
                continue;
            }
            let score: Vec<i32> = w[2..].iter().map(|x| x.parse().unwrap()).collect();
            let best = score.iter().map(|x| x.signum()).max().unwrap();
            let wrong = w[1].parse().is_ok_and(|c: usize| score[c].signum() < best);
            let row = rows
                .entry(w[0].into())
                .or_insert((false, w[1] != "-", score));
            row.0 |= wrong;
        }
    }
    let mut rows: Vec<_> = rows.into_iter().collect();
    rows.sort();
    let made = par::map(&rows, threads, |_, (line, (ever, tree, score))| {
        let s = (line.bytes()).fold(g.start(), |s, c| Rules::play(g, &s, (c - b'0') as u16));
        let mut moves = vec![];
        Rules::moves(g, &s, &mut moves);
        let class = |m: &u16| score[*m as usize].signum();
        let best = moves.iter().map(class).max()?;
        let good: Vec<bool> = moves.iter().map(|m| class(m) == best).collect();
        if moves.len() < 2 || good.iter().all(|x| *x) {
            return None;
        }
        let mut p = ready.scores(g, &s, &moves, usize::MAX);
        let top = p.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let now = !good[p.iter().position(|x| *x == top)?];
        softmax(&mut p);
        let kept: f64 = (p.iter().zip(&good))
            .map(|(p, ok)| if *ok { *p } else { 0.0 })
            .sum();
        let count = good.iter().filter(|x| **x).count() as f64;
        let share = (p.iter().zip(&good))
            .map(|(p, ok)| match (*ok, kept > 1e-6) {
                (false, _) => 0.0,
                (true, true) => (p / kept) as f32,
                (true, false) => (1.0 / count) as f32,
            })
            .collect();
        // A board of Zero's move 2 counts 27 times, and one from move 9 once.
        let early = 9usize.saturating_sub(line.len() / 2 + 1) as i32;
        let times = if *tree {
            1.6f64.powi(early).ceil() as usize
        } else {
            1
        };
        Some((*ever || now, now, times, Lesson { s, moves, share }))
    });
    let (mut rng, mut all, mut others) = (Rng::of(seed, 71, 0), vec![], vec![]);
    let wrong = made.iter().flatten().filter(|x| x.0).count();
    let now = made.iter().flatten().filter(|x| x.1).count();
    let right = made.iter().flatten().count() - wrong;
    let part = (n(6) * wrong) as f64 / right.max(1) as f64;
    for (w, _, times, l) in made.into_iter().flatten() {
        if w || rng.unit() < part {
            let to = if rng.below(10) == 0 {
                &mut others
            } else {
                &mut all
            };
            to.extend(vec![l; times])
        }
    }
    for i in (1..all.len()).rev() {
        all.swap(i, rng.below(i + 1))
    }
    println!(
        "{now} boards played wrongly now and {wrong} ever, of {}. {} lessons and {} held back",
        wrong + right,
        all.len(),
        others.len()
    );
    let cfg = grow::Cfg {
        rounds: n(4),
        block: 10,
        patience: 6,
        tune: None,
        places: env::var("PLACES").is_ok(),
        rate: env::var("RATE").map_or(0.7, |x| x.parse().unwrap()),
        caution: env::var("CAUTION").map_or(3.0, |x| x.parse().unwrap()),
        ..grow::Cfg::new(threads)
    };
    let t = Instant::now();
    let next = grow::revise(g, &mind, &all, &others, &cfg, 100, seed, |p, _| {
        println!(
            "{} patterns, error {:.5}, on boards held back {:.5} | {:.0} s",
            p.patterns,
            p.known,
            p.other,
            t.elapsed().as_secs_f32()
        );
    });
    fs::write(&a[3], next.to_text()).unwrap();
    println!(
        "{} patterns, {} new",
        next.patterns.len(),
        next.patterns.len() - mind.patterns.len()
    );
}
