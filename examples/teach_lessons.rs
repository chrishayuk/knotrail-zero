//! Zero's own move learner, `teach::revise`, on lessons from examples/vote_lessons.rs.
//! teach_lessons learn OUT START|nothing LESSONS_MAX STAGES ROUNDS GROW CELLS THREADS FILES...
//! teach_lessons play MODEL      one line in, BUDGET MOVES; one line out, MOVE 0 CPU_US 1 0
use knotrail_zero::{
    arena::{cpu, Player},
    game::{State, C4},
    mind::Mind,
    policy::Policy,
    rng::Rng,
    teach::{self, Cfg, Lesson},
};
use std::{env, fs, io::BufRead, sync::Arc, time::Instant};
fn board(line: &str) -> State {
    line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'))
}
fn direct(p: &Policy) -> Player {
    Player::Direct(Arc::new(p.compile(&C4)))
}
fn exam(p: &Policy) -> f32 {
    let (player, text) = (
        direct(p),
        fs::read_to_string("work/arena/exam.txt").unwrap(),
    );
    let class = |x: i32| if x == -1000 { -2 } else { x.signum() };
    let (mut ok, mut n) = (0, 0);
    for l in text.lines() {
        let w: Vec<_> = l.split(' ').collect();
        let v: Vec<i32> = w[1..].iter().map(|x| class(x.parse().unwrap())).collect();
        ok += i32::from(
            v[player.choose(&C4, &board(w[0]), &mut Rng::new(0)) as usize]
                == *v.iter().max().unwrap(),
        );
        n += 1;
    }
    100. * ok as f32 / n as f32
}
fn main() {
    let a: Vec<String> = env::args().collect();
    if a[1] == "play" {
        let p = direct(
            &Mind::from_text(&fs::read_to_string(&a[2]).unwrap())
                .unwrap()
                .policy,
        );
        for line in std::io::stdin().lock().lines() {
            let (line, t) = (line.unwrap(), cpu());
            let m = p.choose(
                &C4,
                &board(line.split_once(' ').map_or("", |x| x.1).trim()),
                &mut Rng::new(0),
            );
            println!("{m} 0 {:.2} 1 0", (cpu() - t) * 1e6);
        }
        return;
    }
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    let mut all = vec![];
    for f in &a[10..] {
        for l in fs::read_to_string(f).unwrap().lines() {
            let w: Vec<_> = l.split(' ').collect();
            if w.len() != 9 {
                continue;
            }
            let s = board(&w[0][1..]);
            let v: Vec<f64> = C4
                .moves(&s)
                .as_slice()
                .iter()
                .map(|&m| w[2 + m as usize].parse().unwrap())
                .collect();
            let sum: f64 = v.iter().sum();
            if sum > 0.5 {
                all.push(Lesson {
                    s,
                    share: v.iter().map(|x| x / sum).collect(),
                })
            }
        }
    }
    all.truncate(n(4));
    // The last part of the file is other games. Those decide what stays.
    let held = all.split_off(all.len() * 19 / 20);
    let mut rng = Rng::new(900_000);
    for i in (1..all.len()).rev() {
        all.swap(i, rng.below(i + 1))
    }
    let mut p = if a[3] == "nothing" {
        Policy::default()
    } else {
        Mind::from_text(&fs::read_to_string(&a[3]).unwrap())
            .unwrap()
            .policy
    };
    let mut cfg = Cfg {
        rounds: n(6),
        grow: n(7),
        cells: n(8),
        ..Cfg::new(n(9))
    };
    // Settings that Zero's learner already has, as NAME=VALUE in the environment.
    let set = |name: &str| {
        env::var(name).ok().map(|v| {
            v.parse::<f64>()
                .unwrap_or_else(|_| panic!("{name} is not a number"))
        })
    };
    if let Some(v) = set("REACH") {
        cfg.reach = v as i32
    }
    if let Some(v) = set("SCORED") {
        cfg.scored = v as usize
    }
    if let Some(v) = set("BETTER") {
        cfg.better = v
    }
    if let Some(v) = set("PASSES") {
        cfg.passes = v as usize
    }
    println!("{} {cfg:?}", a[2]);
    println!(
        "{} lessons {} held out {} patterns {} keeps the value {:.2}%",
        a[2],
        all.len(),
        held.len(),
        p.terms.len(),
        exam(&p)
    );
    let begun = Instant::now();
    for stage in 1..=n(5) {
        let before = p.terms.len();
        let (next, progress) = teach::revise(
            &C4,
            &p,
            &all,
            &held,
            &cfg,
            stage as u32,
            stage as u64 * 1000,
        );
        p = next;
        fs::write(
            &a[2],
            Mind {
                policy: p.clone(),
                ..Mind::default()
            }
            .to_text(),
        )
        .unwrap();
        println!("{} stage {stage} patterns {} error on other games {:.4} keeps the value {:.2}% after {:.0} s", a[2], p.terms.len(), progress.last().unwrap().held_out, exam(&p), begun.elapsed().as_secs_f32());
        if p.terms.len() == before {
            println!("{} stopped: another pattern no longer helps", a[2]);
            break;
        }
    }
}
