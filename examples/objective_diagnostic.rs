//! Isolated in-sample diagnosis. Read soft targets on stdin and emit only move
//! indices and scalar losses. This binary never serializes coefficients.
use knotrail_zero::{
    game::C4,
    mind::Mind,
    rng::Rng,
    teach::{self, Cfg, Lesson},
};
use std::{
    fs,
    io::{self, BufRead},
};
fn main() {
    let parent = Mind::from_text(include_str!("../results/championship/direct.model")).unwrap();
    let mut base =
        Mind::from_text(&fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap()).unwrap();
    for (i, t) in base.policy.terms.iter_mut().enumerate() {
        t.weight = parent.policy.terms.get(i).map_or(0., |p| {
            assert_eq!(t.template, p.template);
            p.weight
        });
    }
    let cfg = Cfg {
        passes: 2,
        batch: 128,
        rate: 0.009,
        ..Cfg::new(2)
    };
    let mut input = io::stdin().lock().lines();
    while let Some(name) = input.next() {
        let name = name.unwrap();
        let lessons: Vec<_> = (0..618)
            .map(|_| {
                let line = input.next().unwrap().unwrap();
                let mut row = line.split_whitespace();
                let s = row
                    .next()
                    .unwrap()
                    .bytes()
                    .fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
                let share: Vec<_> = row.map(|x| x.parse::<f64>().unwrap()).collect();
                assert_eq!(share.len(), C4.moves(&s).as_slice().len());
                assert!((share.iter().sum::<f64>() - 1.).abs() < 1e-9);
                Lesson { s, share }
            })
            .collect();
        let mut rows = lessons.clone();
        let mut p = base.policy.clone();
        for stage in 0..4 {
            let seed = 303022 + stage;
            let mut rng = Rng::new(seed);
            for i in (1..rows.len()).rev() {
                rows.swap(i, rng.below(i + 1));
            }
            teach::fit(&C4, &mut p, &rows, &cfg, seed);
        }
        for mode in ["adam", "half"] {
            if mode == "half" {
                for (t, a) in p.terms.iter_mut().zip(&base.policy.terms) {
                    t.weight = 0.5 * (t.weight + a.weight);
                }
            }
            let mut logloss = 0.;
            let mut moves = String::new();
            for r in &lessons {
                let m = C4.moves(&r.s);
                let mut z: Vec<_> = m.as_slice().iter().map(|&c| p.raw(&C4, &r.s, c)).collect();
                moves.push(char::from(b'0' + m.as_slice()[teach::first(&z)]));
                knotrail_zero::policy::softmax(&mut z);
                for (q, a) in z.iter().zip(&r.share) {
                    logloss -= a * q.ln();
                }
            }
            let cost = logloss / 618.
                + cfg.decay * 0.5 * p.terms.iter().map(|t| t.weight * t.weight).sum::<f64>();
            println!("{name} {mode} {cost:.10} {moves}");
        }
    }
}
