//! Is the limit the number of solved positions, or a sum of votes? A diagnosis:
//! the votes that are fitted here are told about and then thrown away.
//! See results/lessons/PROTOCOL.md.
//! lessons make GAMES OUT PLAYER...    play, solve, and write the open positions
//! lessons fit PLAYER POSITIONS MOST   arms A and B at every size up to MOST
use knotrail_zero::{
    game::{State, C4},
    general::{
        mind::{Mind, Ready, View},
        Rules,
    },
    par,
    rng::Rng,
};
use std::{
    collections::{HashMap, HashSet},
    env, fs,
    io::Write,
    process::{Command, Stdio},
    time::Instant,
};
const THREADS: usize = 12;
const BATCH: usize = 4096;
const SEED: u64 = 20270102;
/// Positions that are asked about in a game.
const ASKED: usize = 8;
/// Positions with fewer stones than this belong to a stage.
const STAGES: [usize; 5] = [11, 15, 19, 25, 43];
const FIRST: usize = 105_000;

fn digit(c: u8) -> u16 {
    (c - b'0') as u16
}
fn line(text: &str) -> State {
    (text.bytes()).fold(Rules::start(&C4), |s, c| Rules::play(&C4, &s, digit(c)))
}
/// One name for a position and its mirror image.
fn key(text: &str) -> State {
    let turned: String = text.bytes().map(|c| (b'0' + b'6' - c) as char).collect();
    line(text).min(line(&turned))
}
fn keys(file: &str) -> HashSet<State> {
    let text = fs::read_to_string(file).unwrap();
    (text.lines())
        .map(|l| key(l.split(' ').next().unwrap()))
        .collect()
}
/// Win, draw or loss of every column, by the solver of Pascal Pons.
fn solve(all: &[String]) -> Vec<String> {
    let mut order: Vec<usize> = (0..all.len()).collect();
    order.sort_by(|a, b| all[*a].cmp(&all[*b]));
    let parts: Vec<&[usize]> = order.chunks(4096).collect();
    let got = par::map(&parts, THREADS, |_, part| {
        let ask: String = (part.iter())
            .flat_map(|&i| all[i].bytes().map(|c| (c + 1) as char).chain(['\n']))
            .collect();
        let mut child = Command::new("./pons")
            .args(["-a", "-w"])
            .current_dir("work/crossover")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .unwrap();
        let mut into = child.stdin.take().unwrap();
        let send = ask.clone();
        let sent = std::thread::spawn(move || into.write_all(send.as_bytes()).unwrap());
        let out = child.wait_with_output().unwrap();
        sent.join().unwrap();
        let text = String::from_utf8(out.stdout).unwrap();
        let rows: Vec<String> = (text.lines().zip(ask.lines()))
            .map(|(l, a)| {
                let mut w = l.split_whitespace();
                assert_eq!(w.next(), Some(a));
                w.map(|x| match x.parse::<i32>().unwrap() {
                    -1000 => 'X',
                    x => ['L', 'D', 'W'][(x.signum() + 1) as usize],
                })
                .collect()
            })
            .collect();
        assert_eq!(rows.len(), part.len());
        assert!(rows.iter().all(|r| r.len() == 7));
        rows
    });
    let mut out = vec![String::new(); all.len()];
    for (part, rows) in parts.iter().zip(got) {
        for (&i, r) in part.iter().zip(rows) {
            out[i] = r;
        }
    }
    out
}
fn is_open(values: &str) -> bool {
    let mut seen: Vec<u8> = values.bytes().filter(|&c| c != b'X').collect();
    seen.sort();
    seen.dedup();
    seen.len() > 1
}
fn make(a: &[String]) {
    let (games, t) = (a[2].parse::<u64>().unwrap(), Instant::now());
    let minds: Vec<Mind> = (a[4..].iter())
        .map(|f| Mind::from_text(&fs::read_to_string(f).unwrap()).unwrap())
        .collect();
    let players: Vec<Ready> = minds.iter().map(|m| Ready::new(&C4, m)).collect();
    // The solver is checked first, on the published answers.
    let exam = fs::read_to_string("work/lessons/exam.txt").unwrap();
    let (ask, want): (Vec<String>, Vec<&str>) = (exam.lines())
        .map(|l| l.split_once(' ').unwrap())
        .map(|(m, v)| (m.to_string(), v))
        .unzip();
    assert!(solve(&ask) == want, "the solver disagrees");
    println!("the solver agrees with all {} published answers", ask.len());
    let mut no = keys("work/lessons/reserved.txt");
    no.extend(keys("work/lessons/record-openings.txt"));
    let mut never = keys("work/lessons/reserved.txt");
    for f in [
        "work/lessons/exam.txt",
        "work/diagnose/exam.txt",
        "work/diagnose/ask.txt",
    ] {
        never.extend(keys(f));
    }
    let ids: Vec<u64> = (0..games).collect();
    // A game: its opening, and the positions in it that are asked about.
    let played: Vec<Option<(State, Vec<String>)>> = par::map(&ids, THREADS, |_, &id| {
        let mut r = Rng::of(SEED, 1, id);
        let (mut s, mut text, mut moves) = (Rules::start(&C4), String::new(), vec![]);
        let who = [r.below(players.len()), r.below(players.len())];
        let loose = [[0.0, 0.05, 0.2][r.below(3)], [0.0, 0.05, 0.2][r.below(3)]];
        let (mut opening, mut at) = (None, vec![]);
        while C4.outcome(&s).is_none() {
            let n = text.len();
            if n == 8 {
                let k = key(&text);
                if no.contains(&k) {
                    return None;
                }
                opening = Some(k);
            }
            moves.clear();
            Rules::moves(&C4, &s, &mut moves);
            if n >= 8 {
                at.push(n);
            }
            let m = if n < 8 || r.unit() < loose[n % 2] {
                moves[r.below(moves.len())]
            } else {
                players[who[n % 2]].choose(&C4, &s)
            };
            text.push((b'0' + m as u8) as char);
            s = Rules::play(&C4, &s, m);
        }
        for i in (1..at.len()).rev() {
            at.swap(i, r.below(i + 1));
        }
        at.truncate(ASKED);
        opening.map(|o| (o, at.iter().map(|&n| text[..n].to_string()).collect()))
    });
    println!("{games} games, {:.0} s", t.elapsed().as_secs_f32());
    let mut openings: HashMap<State, u32> = HashMap::new();
    // 0 to learn from, 1 for development, 2 held out. An opening is in one of them.
    let split = |o: u32| match Rng::of(SEED, 2, o as u64).below(20) {
        0 | 1 => 2u8,
        2 => 1,
        _ => 0,
    };
    let mut of: HashMap<State, usize> = HashMap::new();
    let mut all: Vec<(String, u32, u8)> = vec![];
    let (mut met, mut left) = (0, 0);
    for (o, texts) in played.into_iter().flatten() {
        let next = openings.len() as u32;
        let o = *openings.entry(o).or_insert(next);
        for text in texts {
            met += 1;
            let k = key(&text);
            if never.contains(&k) {
                left += 1;
                continue;
            }
            match of.get(&k) {
                // A position of two parts belongs to the one that is further from learning.
                Some(&i) if split(o) > all[i].2 => all[i] = (text, o, split(o)),
                Some(_) => {}
                None => {
                    of.insert(k, all.len());
                    all.push((text, o, split(o)));
                }
            }
        }
    }
    drop(of);
    println!(
        "{met} positions, {left} left out as used elsewhere, {} distinct, {} openings, {:.0} s",
        all.len(),
        openings.len(),
        t.elapsed().as_secs_f32()
    );
    let texts: Vec<String> = all.iter().map(|x| x.0.clone()).collect();
    let values = solve(&texts);
    let (mut out, mut n) = (String::new(), [0; 3]);
    for ((text, o, part), v) in all.iter().zip(&values) {
        if is_open(v) {
            n[*part as usize] += 1;
            out += &format!("{text} {v} {part} {o}\n");
        }
    }
    fs::write(&a[3], out).unwrap();
    println!(
        "open: {} to learn from, {} for development, {} held out, {:.0} s",
        n[0],
        n[1],
        n[2],
        t.elapsed().as_secs_f32()
    );
}

/// An open position: which patterns fit each move in both images, and the moves
/// that keep the value.
struct Asked {
    fits: Box<[u16]>,
    ends: [u32; 7],
    moves: u8,
    keeps: u8,
    stones: u8,
    part: u8,
    opening: u32,
}
impl Asked {
    fn read(ready: &Ready, text: &str, values: &str, part: u8, opening: u32) -> Asked {
        let (s, mut moves) = (line(text), vec![]);
        Rules::moves(&C4, &s, &mut moves);
        let (mut v, mut turned) = (View::default(), View::default());
        ready.eye.see(&C4, &s, &mut v);
        let (mut fits, mut ends) = (vec![], [0; 7]);
        ready.eye.turn(&v, 1, &mut turned);
        for (j, &m) in moves.iter().enumerate() {
            let to = Rules::place(&C4, &s, m).to.unwrap() as usize;
            for (k, v) in [&v, &turned].into_iter().enumerate() {
                ready.each(v, ready.eye.images[k][to], |p| {
                    fits.push(ready.order[p] as u16)
                });
            }
            ends[j] = fits.len() as u32;
        }
        let class = |m: u16| {
            b"LDW"
                .iter()
                .position(|&c| c == values.as_bytes()[m as usize])
        };
        let top = moves.iter().map(|&m| class(m)).max().unwrap();
        let keeps = (moves.iter().enumerate())
            .map(|(j, &m)| ((class(m) == top) as u8) << j)
            .sum();
        Asked {
            fits: fits.into(),
            ends,
            moves: moves.len() as u8,
            keeps,
            stones: text.len() as u8,
            part,
            opening,
        }
    }
    fn of(&self, j: usize) -> &[u16] {
        let from = if j == 0 { 0 } else { self.ends[j - 1] };
        &self.fits[from as usize..self.ends[j] as usize]
    }
    fn sums(&self, w: &[f64]) -> [f64; 7] {
        let mut out = [f64::NEG_INFINITY; 7];
        for (j, x) in out.iter_mut().enumerate().take(self.moves as usize) {
            *x = self.of(j).iter().map(|&p| w[p as usize]).sum::<f64>() / 2.0;
        }
        out
    }
    fn is_kept(&self, w: &[f64]) -> bool {
        let v = self.sums(w);
        let b = (1..7).fold(0, |b, j| if v[j] > v[b] { j } else { b });
        self.keeps >> b & 1 == 1
    }
    fn stage(&self) -> usize {
        STAGES
            .iter()
            .position(|&s| (self.stones as usize) < s)
            .unwrap()
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
struct How {
    passes: usize,
    rate: f64,
    /// How strongly a vote is held near where it began.
    hold: f64,
}
/// Votes such that some move that keeps the value is chosen, beginning at `first`.
fn fit(first: &[f64], all: &[Asked], train: &[u32], h: How) -> Vec<f64> {
    let n = first.len();
    let (mut w, mut slope, mut power) = (first.to_vec(), vec![0f64; n], vec![0f64; n]);
    let (mut order, mut rng, mut step) = (train.to_vec(), Rng::of(SEED, 3, 0), 0);
    let steps = h.passes * order.len().div_ceil(BATCH);
    for _ in 0..h.passes {
        for i in (1..order.len()).rev() {
            order.swap(i, rng.below(i + 1));
        }
        for batch in order.chunks(BATCH) {
            let parts: Vec<&[u32]> = batch.chunks(batch.len().div_ceil(THREADS)).collect();
            let down = par::map(&parts, THREADS, |_, part| {
                let mut down = vec![0f64; n];
                for &i in *part {
                    let a = &all[i as usize];
                    let v = a.sums(&w);
                    let top = v.iter().copied().fold(f64::NEG_INFINITY, f64::max);
                    let e = v.map(|x| (x - top).exp());
                    let whole: f64 = e.iter().sum();
                    let right: f64 = (0..7).filter(|j| a.keeps >> j & 1 == 1).map(|j| e[j]).sum();
                    for (j, e) in e.iter().enumerate().take(a.moves as usize) {
                        let want = (a.keeps >> j & 1) as f64 * e / right.max(1e-300);
                        let more = (want - e / whole) / 2.0;
                        a.of(j).iter().for_each(|&p| down[p as usize] += more);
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
const RATES: [f64; 4] = [0.0003, 0.001, 0.003, 0.01];
const HOLDS: [f64; 8] = [0.0, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3];
const PASSES: [usize; 5] = [3, 6, 12, 24, 48];
/// The best way to fit by the development part: from a start, one step along one
/// axis at a time for as long as it helps. None if the start votes are best.
fn tune(
    first: &[f64],
    all: &[Asked],
    train: &[u32],
    judge: &[u32],
    start: [usize; 3],
    longest: usize,
) -> ([usize; 3], Vec<f64>, usize, usize) {
    let how = |p: [usize; 3]| How {
        passes: PASSES[p[0]],
        rate: RATES[p[1]],
        hold: HOLDS[p[2]],
    };
    let mut tried: HashMap<[usize; 3], usize> = HashMap::new();
    let (mut best, mut votes) = (start, fit(first, all, train, how(start)));
    let mut top = kept(all, judge, &votes);
    tried.insert(start, top);
    loop {
        let from = best;
        for axis in 0..3 {
            for up in [true, false] {
                let mut p = best;
                let most = [longest, RATES.len() - 1, HOLDS.len() - 1][axis];
                if up && p[axis] == most || !up && p[axis] == 0 {
                    continue;
                }
                p[axis] = if up { p[axis] + 1 } else { p[axis] - 1 };
                if tried.contains_key(&p) {
                    continue;
                }
                let w = fit(first, all, train, how(p));
                let k = kept(all, judge, &w);
                tried.insert(p, k);
                if k > top {
                    (best, votes, top) = (p, w, k);
                }
            }
        }
        if best == from {
            return (best, votes, top, tried.len());
        }
    }
}
fn right(all: &[Asked], at: &[u32], w: &[f64]) -> Vec<bool> {
    let parts: Vec<&[u32]> = at.chunks(4096).collect();
    par::map(&parts, THREADS, |_, p| {
        p.iter()
            .map(|&i| all[i as usize].is_kept(w))
            .collect::<Vec<_>>()
    })
    .concat()
}
fn kept(all: &[Asked], at: &[u32], w: &[f64]) -> usize {
    right(all, at, w).iter().filter(|x| **x).count()
}
fn share(x: &[bool]) -> f64 {
    100.0 * x.iter().filter(|x| **x).count() as f64 / x.len().max(1) as f64
}
/// The difference y - x in points over the positions that `only` lets through,
/// with a 95% interval from drawing whole openings again.
fn apart(
    all: &[Asked],
    at: &[u32],
    x: Option<&[bool]>,
    y: &[bool],
    only: impl Fn(&Asked) -> bool,
) -> [f64; 3] {
    let mut by: HashMap<u32, [f64; 2]> = HashMap::new();
    for (n, &i) in at.iter().enumerate() {
        let a = &all[i as usize];
        if only(a) {
            let e = by.entry(a.opening).or_default();
            e[0] += y[n] as u8 as f64 - x.map_or(0.0, |x| x[n] as u8 as f64);
            e[1] += 1.0;
        }
    }
    let mut by: Vec<(u32, [f64; 2])> = by.into_iter().collect();
    by.sort_by_key(|x| x.0);
    let of = |s: [f64; 2]| 100.0 * s[0] / s[1].max(1.0);
    let whole = by
        .iter()
        .fold([0.0; 2], |s, x| [s[0] + x.1[0], s[1] + x.1[1]]);
    let draws: Vec<u64> = (0..2000).collect();
    let mut all = par::map(&draws, THREADS, |_, &d| {
        let mut r = Rng::of(SEED, 4, d);
        of((0..by.len()).fold([0.0; 2], |s, _| {
            let x = by[r.below(by.len())].1;
            [s[0] + x[0], s[1] + x[1]]
        }))
    });
    all.sort_by(f64::total_cmp);
    [of(whole), all[50], all[1949]]
}
fn show(x: [f64; 3]) -> String {
    format!("{:.2} [{:.2}, {:.2}]", x[0], x[1], x[2])
}
fn load(ready: &Ready, file: &str, part: Option<u8>) -> Vec<Asked> {
    let text = fs::read_to_string(file).unwrap();
    let rows: Vec<&str> = text.lines().collect();
    let parts: Vec<&[&str]> = rows.chunks(1024).collect();
    let all = par::map(&parts, THREADS, |k, rows| {
        (rows.iter().enumerate())
            .map(|(i, l)| {
                let w: Vec<&str> = l.split(' ').collect();
                let (p, o) = match part {
                    None => (w[2].parse().unwrap(), w[3].parse().unwrap()),
                    // No openings of their own are known here: a record's first
                    // eight stones, and for the published ones the position.
                    Some(3) => (
                        3,
                        (key(&w[0][..8]).mine as u32).wrapping_mul(31)
                            ^ key(&w[0][..8]).theirs as u32,
                    ),
                    Some(p) => (p, (k * 1024 + i) as u32),
                };
                Asked::read(ready, w[0], w[1], p, o)
            })
            .collect::<Vec<_>>()
    });
    all.into_iter().flatten().collect()
}
fn study(a: &[String]) {
    let (most, t) = (a[4].parse::<usize>().unwrap(), Instant::now());
    let mind = Mind::from_text(&fs::read_to_string(&a[2]).unwrap()).unwrap();
    let ready = Ready::new(&C4, &mind);
    assert_eq!(ready.eye.images.len(), 2);
    let own: Vec<f64> = mind.patterns.iter().map(|p| p.weight).collect();
    let mut all = load(&ready, &a[3], None);
    all.extend(load(&ready, "work/diagnose/ask.txt", Some(3)));
    all.extend(load(&ready, "work/lessons/exam.txt", Some(4)));
    let of = |p: u8| -> Vec<u32> {
        (0..all.len() as u32)
            .filter(|&i| all[i as usize].part == p)
            .collect()
    };
    let (learn, dev, held, records, exam) = (of(0), of(1), of(2), of(3), of(4));
    let size: usize = all.iter().map(|a| a.fits.len() * 2 + 48).sum();
    println!("{} to learn from, {} development, {} held out, {} of the records, {} published; {:.1} GB, {:.0} s", learn.len(), dev.len(), held.len(), records.len(), exam.len(), size as f64 / 1e9, t.elapsed().as_secs_f32());
    let tell = |what: &str, x: &[bool], r: &[bool]| {
        println!(
            "{what}: held out {} | records {}",
            show(apart(&all, &held, None, x, |_| true)),
            show(apart(&all, &records, None, r, |_| true))
        );
        let mut from = 0;
        for to in STAGES {
            let only = |a: &Asked| (a.stones as usize) >= from && (a.stones as usize) < to;
            println!(
                "    {from:2} to {:2} stones: held out {} | records {}",
                to - 1,
                show(apart(&all, &held, None, x, only)),
                show(apart(&all, &records, None, r, only))
            );
            from = to;
        }
    };
    let zero = (right(&all, &held, &own), right(&all, &records, &own));
    tell("player", &zero.0, &zero.1);
    let by_stage = |at: &[u32], s: usize| -> Vec<u32> {
        at.iter()
            .copied()
            .filter(|&i| all[i as usize].stage() == s)
            .collect()
    };
    let mut before: Option<[Vec<bool>; 4]> = None;
    let mut last: Option<[Vec<f64>; 2]> = None;
    let (mut at, mut at_b) = ([2, 2, 5], [[1, 1, 5]; 5]);
    let mut n = FIRST;
    while n <= most.min(learn.len()) {
        let train = &learn[..n];
        let longest = if n > 1_000_000 { 2 } else { 4 };
        at[0] = at[0].min(longest);
        let (p, a_votes, k, tries) = tune(&own, &all, train, &dev, at, longest);
        at = p;
        let set = |p: [usize; 3]| {
            format!(
                "passes {} rate {} hold {}",
                PASSES[p[0]], RATES[p[1]], HOLDS[p[2]]
            )
        };
        println!(
            "\n{n} positions | A: {}, {tries} tried, development {:.2}% | {:.0} s",
            set(p),
            100.0 * k as f64 / dev.len() as f64,
            t.elapsed().as_secs_f32()
        );
        println!(
            "  A on the positions it was fitted to {:.2}%",
            share(&right(&all, train, &a_votes))
        );
        let free = fit(
            &own,
            &all,
            train,
            How {
                passes: PASSES[longest],
                rate: 0.01,
                hold: 0.0,
            },
        );
        println!(
            "  no hold, {} passes: fitted {:.2}%, held out {:.2}%",
            PASSES[longest],
            share(&right(&all, train, &free)),
            share(&right(&all, &held, &free))
        );
        // Arm B begins at the votes of arm A, and each stage may leave them on its own.
        let mut b_votes = vec![];
        for (s, at_b) in at_b.iter_mut().enumerate() {
            let (tr, de) = (by_stage(train, s), by_stage(&dev, s));
            at_b[0] = at_b[0].min(longest);
            let (p, w, k, tries) = tune(&a_votes, &all, &tr, &de, *at_b, longest);
            *at_b = p;
            let was = kept(&all, &de, &a_votes);
            println!("  B stage {s}: {} positions, {}, {tries} tried, development {:.2}% against {:.2}% | {:.0} s", tr.len(), set(p), 100.0 * k as f64 / de.len() as f64, 100.0 * was as f64 / de.len() as f64, t.elapsed().as_secs_f32());
            b_votes.push(if k > was { w } else { a_votes.clone() });
        }
        let staged = |ids: &[u32]| -> Vec<bool> {
            ids.iter()
                .map(|&i| all[i as usize].is_kept(&b_votes[all[i as usize].stage()]))
                .collect()
        };
        let now = [
            right(&all, &held, &a_votes),
            right(&all, &records, &a_votes),
            staged(&held),
            staged(&records),
        ];
        println!(
            "  B on the positions it was fitted to {:.2}%",
            share(&staged(train))
        );
        tell("  A", &now[0], &now[1]);
        tell("  B", &now[2], &now[3]);
        println!(
            "  B over A: held out {} | records {}",
            show(apart(&all, &held, Some(&now[0]), &now[2], |_| true)),
            show(apart(&all, &records, Some(&now[1]), &now[3], |_| true))
        );
        if let Some(b) = &before {
            for (name, k) in [("A", 0), ("B", 2)] {
                println!(
                    "  {name} over half as many: held out {} | records {}",
                    show(apart(&all, &held, Some(&b[k]), &now[k], |_| true)),
                    show(apart(&all, &records, Some(&b[k + 1]), &now[k + 1], |_| {
                        true
                    }))
                );
            }
        }
        // Kept back until every choice is made.
        last = Some([
            a_votes,
            exam.iter()
                .map(|&i| all[i as usize].is_kept(&b_votes[all[i as usize].stage()]) as u8 as f64)
                .collect(),
        ]);
        before = Some(now);
        n *= 2;
    }
    let [a_votes, b] = last.unwrap();
    println!("\nthe published positions, for reporting only: player {:.2}%, A {:.2}%, B {:.2}% | {:.0} s", share(&right(&all, &exam, &own)), share(&right(&all, &exam, &a_votes)), 100.0 * b.iter().sum::<f64>() / b.len() as f64, t.elapsed().as_secs_f32());
}
fn main() {
    let a: Vec<String> = env::args().collect();
    match a[1].as_str() {
        "make" => make(&a),
        "fit" => study(&a),
        _ => panic!("make or fit"),
    }
}
