//! Whether other votes for the same patterns would play better. A diagnosis: the
//! votes that are fitted here are told about and then thrown away.
//! diagnose exam PLAYER OUT    the player on the 742 solved positions
//! diagnose probe PLAYER ASK OUT    see results/diagnose/PROTOCOL.md
use knotrail_zero::{
    exam::{questions, SOLVER_NODES},
    game::C4,
    general::{
        mind::{Mind, Ready, View},
        Rules,
    },
    par,
    rng::Rng,
};
use std::{env, fmt::Write, fs, ops::Range};
const THREADS: usize = 12;
const BATCH: usize = 1024;
const PARTS: usize = 24;

fn line(text: &str) -> <C4Rules as Rules>::State {
    text.bytes().fold(Rules::start(&C4), |s, c| {
        Rules::play(&C4, &s, (c - b'0') as u16)
    })
}
type C4Rules = knotrail_zero::game::Game;
/// An open position: for each legal move which patterns fit in both images, and
/// whether it keeps the value.
struct Asked {
    moves: Vec<u16>,
    fits: Vec<Vec<u16>>,
    keeps: Vec<bool>,
    folds: u32,
    mine: bool,
}
fn sums(w: &[f64], a: &Asked) -> Vec<f64> {
    (a.fits.iter())
        .map(|f| f.iter().map(|&k| w[k as usize]).sum::<f64>() / 2.0)
        .collect()
}
fn best(v: &[f64]) -> usize {
    (1..v.len()).fold(0, |b, i| if v[i] > v[b] { i } else { b })
}
#[derive(Clone, Copy, Debug)]
struct How {
    passes: usize,
    rate: f64,
    /// How strongly a vote is held near what the player has.
    hold: f64,
}
/// Fit votes so that some move that keeps the value is chosen. All votes go
/// downhill together, as in the learner, and the answers are the solver's.
fn fit(first: &[f64], all: &[Asked], train: &[u32], keeps: &[Vec<bool>], h: How) -> Vec<f64> {
    let n = first.len();
    let (mut w, mut slope, mut power) = (first.to_vec(), vec![0f64; n], vec![0f64; n]);
    let (mut order, mut rng, mut step) = (train.to_vec(), Rng::of(5, 71, 0), 0);
    let steps = h.passes * order.len().div_ceil(BATCH);
    for _ in 0..h.passes {
        for i in (1..order.len()).rev() {
            order.swap(i, rng.below(i + 1));
        }
        for batch in order.chunks(BATCH) {
            let parts: Vec<&[u32]> = batch.chunks(batch.len().div_ceil(PARTS)).collect();
            let down = par::map(&parts, THREADS, |_, part| {
                let mut down = vec![0f64; n];
                for &i in *part {
                    let (a, k) = (&all[i as usize], &keeps[i as usize]);
                    let v = sums(&w, a);
                    let top = v.iter().copied().fold(f64::NEG_INFINITY, f64::max);
                    let e: Vec<f64> = v.iter().map(|x| (x - top).exp()).collect();
                    let whole: f64 = e.iter().sum();
                    let right: f64 = (e.iter().zip(k))
                        .map(|(e, k)| if *k { *e } else { 0. })
                        .sum();
                    for (j, f) in a.fits.iter().enumerate() {
                        let want = if k[j] { e[j] / right.max(1e-300) } else { 0.0 };
                        let more = (want - e[j] / whole) / 2.0;
                        f.iter().for_each(|&p| down[p as usize] += more);
                    }
                }
                down
            });
            step += 1;
            let rate = h.rate * (1.0 - (step - 1) as f64 / steps as f64);
            let (a, b) = (1.0 - 0.9f64.powi(step), 1.0 - 0.999f64.powi(step));
            for k in 0..n {
                let e = down.iter().map(|d| d[k]).sum::<f64>() / batch.len() as f64
                    - h.hold * (w[k] - first[k]);
                slope[k] = 0.9 * slope[k] + 0.1 * e;
                power[k] = 0.999 * power[k] + 0.001 * e * e;
                w[k] += rate * (slope[k] / a) / ((power[k] / b).sqrt() + 1e-8);
            }
        }
    }
    w
}
fn choose(w: &[f64], all: &[Asked]) -> Vec<usize> {
    par::map(all, THREADS, |_, a| best(&sums(w, a)))
}
fn kept(at: impl Iterator<Item = usize>, chosen: &[usize], keeps: &[Vec<bool>]) -> (usize, usize) {
    at.fold((0, 0), |(a, b), i| {
        (a + keeps[i][chosen[i]] as usize, b + 1)
    })
}
fn say(what: &str, (a, b): (usize, usize)) {
    println!("{what}: {a} of {b}, {:.2}%", 100.0 * a as f64 / b as f64);
}
fn main() {
    let a: Vec<String> = env::args().collect();
    let mind = Mind::from_text(&fs::read_to_string(&a[2]).unwrap()).unwrap();
    let ready = Ready::new(&C4, &mind);
    if a[1] == "exam" {
        let (mut all, _) = questions(&C4, 2000, SOLVER_NODES, THREADS);
        all.retain(|q| q.is_open());
        let (mut out, mut right) = (String::new(), 0);
        for q in &all {
            let text: String = q.moves.iter().map(|m| (b'0' + m) as char).collect();
            let m = ready.choose(&C4, &line(&text)) as u8;
            right += q.is_kept_by(m) as usize;
            writeln!(
                out,
                "{text} {m} {} {:.6}",
                q.is_kept_by(m) as u8,
                q.chance()
            )
            .unwrap();
        }
        fs::write(&a[3], out).unwrap();
        return say("the older exam", (right, all.len()));
    }
    let text = fs::read_to_string(&a[3]).unwrap();
    let rows: Vec<Vec<&str>> = text.lines().map(|l| l.split(' ').collect()).collect();
    let images: Range<usize> = 0..ready.eye.images.len();
    assert_eq!(images.len(), 2);
    let all: Vec<Asked> = par::map(&rows, THREADS, |_, r| {
        let (s, mut moves) = (line(r[0]), vec![]);
        Rules::moves(&C4, &s, &mut moves);
        let (mut v, mut turned) = (View::default(), View::default());
        ready.eye.see(&C4, &s, &mut v);
        let mut fits = vec![vec![]; moves.len()];
        for k in images.clone() {
            ready.eye.turn(&v, k, &mut turned);
            for (f, &m) in fits.iter_mut().zip(&moves) {
                let to = Rules::place(&C4, &s, m).to.unwrap() as usize;
                ready.each(&turned, ready.eye.images[k][to], |p| {
                    f.push(ready.order[p] as u16)
                });
            }
        }
        fits.iter_mut().for_each(|f| f.sort());
        let class = |m: &u16| {
            b"LDW"
                .iter()
                .position(|&c| c == r[1].as_bytes()[*m as usize])
        };
        let top = moves.iter().map(class).max().unwrap();
        Asked {
            keeps: moves.iter().map(|m| class(m) == top).collect(),
            folds: r[2].bytes().map(|b| 1 << (b - b'0')).sum(),
            mine: r[3] == "1",
            moves,
            fits,
        }
    });
    let first: Vec<f64> = mind.patterns.iter().map(|p| p.weight).collect();
    let keeps: Vec<Vec<bool>> = all.iter().map(|a| a.keeps.clone()).collect();
    let own = choose(&first, &all);
    // The sums here are in another order than the player's, so its own move is asked too.
    let real = par::map(&rows, THREADS, |_, r| ready.choose(&C4, &line(r[0])));
    let same = (0..all.len())
        .filter(|&i| all[i].moves[own[i]] == real[i])
        .count();
    println!(
        "{} open positions; the sums give the player's own move in {same}",
        all.len()
    );
    let ids: Vec<u32> = (0..all.len() as u32).collect();
    let outside = |f: usize| -> Vec<u32> {
        ids.iter()
            .copied()
            .filter(|&i| all[i as usize].folds >> f & 1 == 0)
            .collect()
    };
    say(
        "the player, all open positions",
        kept(0..all.len(), &own, &keeps),
    );
    if a[1] == "more" {
        // Added after the first results: does a longer fit, or more positions, help?
        let judge: Vec<usize> = (0..all.len()).filter(|&i| all[i].folds & 1 == 1).collect();
        say(
            "the player, fold 0",
            kept(judge.iter().copied(), &own, &keeps),
        );
        let train = outside(0);
        let show = |what: String, train: &[u32], h: How| {
            let c = choose(&fit(&first, &all, train, &keeps, h), &all);
            let seen = kept(train.iter().map(|&i| i as usize), &c, &keeps);
            let bad = || judge.iter().copied().filter(|&i| !keeps[i][own[i]]);
            let (k, r) = (
                kept(judge.iter().copied(), &c, &keeps),
                kept(bad(), &c, &keeps),
            );
            let at = |k: (usize, usize)| 100.0 * k.0 as f64 / k.1 as f64;
            println!("{what}: {} positions, kept there {:.2}%, held out {:.2}%, of the player's mistakes there {:.1}%", train.len(), at(seen), at(k), at(r));
        };
        for (passes, rate, hold) in [
            (12, 0.003, 0.0003),
            (40, 0.003, 0.0003),
            (40, 0.01, 0.0003),
            (40, 0.01, 0.003),
            (120, 0.01, 0.0003),
            (120, 0.01, 0.001),
        ] {
            let h = How { passes, rate, hold };
            show(format!("{h:?}"), &train, h);
        }
        // The same number of steps for every size.
        for part in [16, 8, 4, 2, 1] {
            let few: Vec<u32> = train
                .iter()
                .copied()
                .filter(|&i| Rng::of(8, 73, (i / 64) as u64).below(part) == 0)
                .collect();
            show(
                format!("one in {part}"),
                &few,
                How {
                    passes: 12 * part,
                    rate: 0.003,
                    hold: 0.0003,
                },
            );
        }
        return;
    }
    // The size of the fit is chosen on fold 1, by votes that saw neither fold 0 nor fold 1.
    let inner: Vec<u32> = outside(0)
        .into_iter()
        .filter(|&i| all[i as usize].folds >> 1 & 1 == 0)
        .collect();
    let judge: Vec<usize> = (0..all.len())
        .filter(|&i| all[i].folds >> 1 & 1 == 1)
        .collect();
    say(
        "the player, fold 1",
        kept(judge.iter().copied(), &own, &keeps),
    );
    let mut top = (
        0,
        How {
            passes: 0,
            rate: 0.,
            hold: 0.,
        },
    );
    for rate in [0.0003, 0.003] {
        for passes in [3, 12] {
            for hold in [0.0, 0.0003, 0.003] {
                let h = How { passes, rate, hold };
                let w = fit(&first, &all, &inner, &keeps, h);
                let k = kept(judge.iter().copied(), &choose(&w, &all), &keeps);
                say(&format!("  {h:?}"), k);
                if k.0 > top.0 {
                    top = (k.0, h);
                }
            }
        }
    }
    println!("chosen: {:?}", top.1);
    let mut held = vec![0; all.len()];
    for f in 0..5 {
        let c = choose(&fit(&first, &all, &outside(f), &keeps, top.1), &all);
        for i in 0..all.len() {
            // A position in two folds is asked in its first one.
            if all[i].folds.trailing_zeros() as usize == f {
                held[i] = c[i];
            }
        }
    }
    let hard = How {
        passes: 60,
        rate: 0.01,
        hold: 0.0,
    };
    let w = fit(&first, &all, &ids, &keeps, hard);
    let included = choose(&w, &all);
    // The same number of right answers in each position, on moves drawn by lot.
    let mixed: Vec<Vec<bool>> = (keeps.iter().enumerate())
        .map(|(i, k)| {
            let (mut k, mut rng) = (k.clone(), Rng::of(6, 72, i as u64));
            for j in (1..k.len()).rev() {
                k.swap(j, rng.below(j + 1));
            }
            k
        })
        .collect();
    let m = choose(&fit(&first, &all, &ids, &mixed, hard), &all);
    for (name, only) in [("all open positions", false), ("where Zero decided", true)] {
        let at = || (0..all.len()).filter(|&i| !only || all[i].mine);
        println!("{name}");
        say("  the player", kept(at(), &own, &keeps));
        say("  held out", kept(at(), &held, &keeps));
        say("  included", kept(at(), &included, &keeps));
        say("  mixed answers, learned by heart", kept(at(), &m, &mixed));
        let n = at().count() as f64;
        let by_chance: f64 = at()
            .map(|i| keeps[i].iter().filter(|k| **k).count() as f64 / keeps[i].len() as f64)
            .sum();
        println!("  a random move: {:.2}%", 100.0 * by_chance / n);
    }
    let mut out = String::new();
    for (i, a) in all.iter().enumerate() {
        let beyond = (0..a.moves.len()).all(|j| !a.keeps[j] || a.fits[j] == a.fits[own[i]]);
        writeln!(
            out,
            "{} {} {} {} {}",
            rows[i][0], a.moves[own[i]], a.moves[held[i]], a.moves[included[i]], beyond as u8
        )
        .unwrap();
    }
    fs::write(&a[4], out).unwrap();
}
