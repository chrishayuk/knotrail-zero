//! A check of the general learner on lessons from examples/vote_lessons.rs.
//! general LESSONS MAX ROUNDS places|counts|shapes|plain THREADS [OUT]
//! general play FILE      one line in, BUDGET MOVES; one line out, MOVE 0 CPU_US 1 0
use knotrail_zero::{
    game::{State, C4},
    general::{
        discover,
        grow::{self, Lesson},
        mind::{Mind, Ready},
        Rules,
    },
};
use std::{env, fs, time::Instant};
fn board(line: &str) -> State {
    line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'))
}
fn exam(mind: &Mind) -> f32 {
    let r = Ready::new(&C4, mind);
    let class = |x: i32| if x == -1000 { -2 } else { x.signum() };
    let text = fs::read_to_string("work/arena/exam.txt").unwrap();
    let all: Vec<&str> = text.lines().collect();
    let ok = knotrail_zero::par::map(&all, 6, |_, l| {
        let w: Vec<_> = l.split(' ').collect();
        let v: Vec<i32> = w[1..].iter().map(|x| class(x.parse().unwrap())).collect();
        v[r.choose(&C4, &board(w[0])) as usize] == *v.iter().max().unwrap()
    });
    100. * ok.iter().filter(|x| **x).count() as f32 / ok.len() as f32
}
fn main() {
    let a: Vec<String> = env::args().collect();
    if a[1] == "play" {
        let r = Ready::new(
            &C4,
            &Mind::from_text(&fs::read_to_string(&a[2]).unwrap()).unwrap(),
        );
        for line in std::io::stdin().lines() {
            let (line, t) = (line.unwrap(), knotrail_zero::arena::cpu());
            let m = r.choose(&C4, &board(line.split_once(' ').map_or("", |x| x.1).trim()));
            println!("{m} 0 {:.2} 1 0", (knotrail_zero::arena::cpu() - t) * 1e6);
        }
        return;
    }
    let mut all = vec![];
    for l in fs::read_to_string(&a[1])
        .unwrap()
        .lines()
        .take(a[2].parse().unwrap())
    {
        let w: Vec<_> = l.split(' ').collect();
        if w.len() != 9 {
            continue;
        }
        let s = board(&w[0][1..]);
        let mut moves = vec![];
        Rules::moves(&C4, &s, &mut moves);
        let v: Vec<f32> = moves
            .iter()
            .map(|&m| w[2 + m as usize].parse().unwrap())
            .collect();
        let sum: f32 = v.iter().sum();
        if sum > 0.5 {
            all.push(Lesson {
                s,
                moves,
                share: v.iter().map(|x| x / sum).collect(),
            })
        }
    }
    let others = all.split_off(all.len() * 19 / 20);
    if a[3] == "tune" {
        // general LESSONS MAX tune FILE THREADS OUT PASSES RATE HOLD
        let mind = Mind::from_text(&fs::read_to_string(&a[4]).unwrap()).unwrap();
        let x = |i: usize| a[i].parse::<f64>().unwrap();
        let how = grow::Tune {
            passes: x(7) as usize,
            rate: x(8),
            hold: x(9),
        };
        let t = Instant::now();
        let (m, p) = grow::tune(&C4, &mind, &all, &others, &how, 1, x(5) as usize);
        fs::write(&a[6], m.to_text()).unwrap();
        println!("tuned {how:?}: patterns {} error {:.4}, on other games {:.4}, keeps the value {:.2}% (before {:.2}%) after {:.0} s", p.patterns, p.known, p.other, exam(&m), exam(&mind), t.elapsed().as_secs_f32());
        return;
    }
    let mut mind = Mind::default();
    if a[4] != "plain" {
        let cfg = discover::Cfg::default();
        mind.shapes = discover::never(&C4, &discover::boards(&C4, cfg.games, 1), &cfg);
    }
    let cfg = grow::Cfg {
        rounds: a[3].parse().unwrap(),
        counts: a[4] == "counts" || a[4] == "places",
        places: a[4] == "places",
        tune: Some(grow::Tune {
            hold: env::var("HOLD").map_or(0.001, |h| h.parse().unwrap()),
            ..Default::default()
        }),
        ..grow::Cfg::new(a[5].parse().unwrap())
    };
    let t = Instant::now();
    let m = grow::revise(&C4, &mind, &all, &others, &cfg, 1, 1, |p, m| {
        println!("{:6} patterns {:5} error {:.4}, on other games {:.4}, keeps the value {:.2}% after {:.0} s", a[4], p.patterns, p.known, p.other, exam(m), t.elapsed().as_secs_f32());
        if let Some(out) = a.get(6) {
            fs::write(out, m.to_text()).unwrap()
        }
    });
    let mut by: Vec<u32> = (0..m.patterns.len() as u32).collect();
    by.sort_by(|a, b| {
        m.patterns[*b as usize]
            .weight
            .abs()
            .total_cmp(&m.patterns[*a as usize].weight.abs())
    });
    for &i in by.iter().take(6) {
        println!(
            "   {:+.2} {}",
            m.patterns[i as usize].weight,
            m.show(&C4, i)
        )
    }
}
