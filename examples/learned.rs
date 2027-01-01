//! Zero without search and without advice. What it is given: the rules, and what stands on each square.
//! learned learn OUT TREES DEPTH RATE SHARE SEED THREADS LESSONS...   lessons come from examples/vote_lessons.rs
//! learned play FILE          one line in, BUDGET MOVES; one line out, MOVE 0 CPU_US 1 SCORE
//! learned telemetry FILE LESSONS BOARDS   where its choice differs from its own search, and which patterns pushed for it
//! learned ask FILE TEACHER BOARDS SIMS SEED THREADS KEPT any|stage|targeted   lessons from its own games, chosen three ways
//! learned exam PANEL FILE... how often it keeps the value of a solved position
//!
//! A move is judged by the board that it leaves. A condition asks about one square: is my stone there, theirs, is it
//! next to be filled, is it empty, or would I, or they, complete one of the three lines there that Zero discovered?
//! A square is named by its place on the board, and by its place seen from the move. A path of conditions is a
//! pattern, and has a vote. The votes add up, and the move with the highest total is played. There is no check for
//! a win or a block: it has to learn both. Training is gradient boosting towards the moves that its search chose.
use knotrail_zero::{arena::cpu, game::{State, C4}, rng::Rng};
use std::{env, fs, io::BufRead, sync::atomic::{AtomicUsize, Ordering::Relaxed}};

#[allow(dead_code)]
#[path = "vote_lessons.rs"]
mod vote_lessons;
const KINDS: usize = 6;
const NAMES: [&str; KINDS] = ["mine", "theirs", "next", "empty", "my-four", "their-four"];
const PLACES: usize = 42 + 13 * 11;
const MOVE: usize = PLACES * KINDS; // the column and the row of the move, and whether I moved first
const ALL: usize = MOVE + 7 + 6 + 1;
const WORDS: usize = ALL.div_ceil(64);
type Facts = [u64; WORDS];
const BOARD: u64 = 0x7f7f7f7f7f7f;

/// Squares where a player completes a discovered line: across, up, and diagonal with its mirror image.
fn fours(b: u64) -> u64 {
    let mut out = 0;
    for d in [1, 7, 8, 9] {
        for gap in 0..4i32 {
            let mut v = !0u64;
            for k in 0..4i32 {
                let by = (k - gap) * d;
                if by > 0 { v &= b >> by } else if by < 0 { v &= b << -by }
            }
            out |= v;
        }
    }
    out & BOARD
}
fn facts(s: &State, mv: u8, flip: bool) -> Facts {
    let m = C4.landing(s, mv);
    let (mine, full) = (s.mine | m, s.mine | s.theirs | m);
    let empty = BOARD & !full;
    let next = (full << 8 | 0x7f) & empty;
    let kinds = [mine, s.theirs, next, empty, fours(mine) & empty | fours(s.mine) & m, fours(s.theirs) & (empty | m)];
    let at = m.trailing_zeros() as i32;
    let (mx, my) = (if flip { 6 - at % 8 } else { at % 8 }, at / 8);
    let mut out = [0; WORDS];
    let mut set = |i: usize| out[i / 64] |= 1 << (i % 64);
    for (k, v) in kinds.into_iter().enumerate() {
        let mut v = v;
        while v != 0 {
            let i = v.trailing_zeros() as i32;
            v &= v - 1;
            let (x, y) = (if flip { 6 - i % 8 } else { i % 8 }, i / 8);
            set((y * 7 + x) as usize * KINDS + k);
            set((42 + (y - my + 5) * 13 + x - mx + 6) as usize * KINDS + k);
        }
    }
    set(MOVE + mx as usize);
    set(MOVE + 7 + my as usize);
    if C4.ply(s) % 2 == 0 { set(MOVE + 13) }
    out
}
fn has(f: &Facts, i: usize) -> bool { f[i / 64] >> (i % 64) & 1 == 1 }
fn name(i: usize) -> String {
    if i >= MOVE + 13 { return "first".into() }
    if i >= MOVE + 7 { return format!("row={}", i - MOVE - 6) }
    if i >= MOVE { return format!("column={}", i - MOVE + 1) }
    let (p, k) = (i / KINDS, i % KINDS);
    if p < 42 { format!("{}{}={}", (b'a' + (p % 7) as u8) as char, p / 7 + 1, NAMES[k]) }
    else { format!("{:+},{:+}={}", (p - 42) as i32 % 13 - 6, (p - 42) as i32 / 13 - 5, NAMES[k]) }
}
/// Yes goes to `yes`, no to the next node. A leaf has no question.
#[derive(Clone, Copy)]
struct Node { ask: usize, yes: usize, vote: f32 }
type Tree = Vec<Node>;
fn vote(t: &Tree, f: &Facts) -> f32 {
    let mut i = 0;
    while t[i].ask < ALL { i = if has(f, t[i].ask) { t[i].yes } else { i + 1 } }
    t[i].vote
}
fn write(path: &str, all: &[Tree]) {
    let mut out = String::new();
    for t in all {
        let row: Vec<_> = t.iter().map(|n| if n.ask < ALL { format!("{}?{}", name(n.ask), n.yes) } else { format!("{:.5}", n.vote) }).collect();
        out += &(row.join(" ") + "\n");
    }
    fs::write(path, out).unwrap();
}
fn read(path: &str) -> Vec<Tree> {
    let names: std::collections::HashMap<_, _> = (0..ALL).map(|i| (name(i), i)).collect();
    fs::read_to_string(path).unwrap().lines().map(|l| l.split(' ').map(|w| match w.split_once('?') {
        Some((a, y)) => Node { ask: names[a], yes: y.parse().unwrap(), vote: 0. },
        None => Node { ask: ALL, yes: 0, vote: w.parse().unwrap() },
    }).collect()).collect()
}
/// The board and its mirror image are both asked, so that a game and its reflection are played alike.
fn choose(p: &[Tree], s: &State) -> (u8, f32) {
    let mut best = (0, f32::NEG_INFINITY);
    for m in [3, 2, 4, 1, 5, 0, 6] {
        if !C4.moves(s).as_slice().contains(&m) { continue }
        let (a, b) = (facts(s, m, false), facts(s, m, true));
        let v = p.iter().map(|t| vote(t, &a) + vote(t, &b)).sum();
        if v > best.1 { best = (m, v) }
    }
    best
}
fn board(line: &str) -> State { line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0')) }
fn parallel<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    let next = AtomicUsize::new(0);
    let mut all: Vec<(usize, T)> = std::thread::scope(|s| {
        let h: Vec<_> = (0..threads).map(|_| s.spawn(|| {
            let mut out = vec![];
            loop { let i = next.fetch_add(1, Relaxed); if i >= n { return out } out.push((i, f(i))) }
        })).collect();
        h.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    all.sort_by_key(|x| x.0);
    all.into_iter().map(|x| x.1).collect()
}
type Lesson = (Vec<Facts>, Vec<f32>);
fn lessons(files: &[String], seed: u64, threads: usize) -> Vec<Lesson> {
    let text: Vec<String> = files.iter().map(|f| fs::read_to_string(f).unwrap()).collect();
    let lines: Vec<&str> = text.iter().flat_map(|t| t.lines()).collect();
    parallel(threads * 8, threads, |j| {
        let mut rng = Rng::new(seed * 997 + j as u64);
        let part = lines.len() * j / (threads * 8)..lines.len() * (j + 1) / (threads * 8);
        lines[part].iter().filter_map(|l| {
            let w: Vec<_> = l.split(' ').collect();
            if w.len() != 9 { return None }
            let s = board(&w[0][1..]);
            let flip = rng.below(2) == 1;
            let moves = C4.moves(&s);
            let want: Vec<f32> = moves.as_slice().iter().map(|&m| w[2 + m as usize].parse().unwrap()).collect();
            let sum: f32 = want.iter().sum();
            (sum > 0.5).then(|| (moves.as_slice().iter().map(|&m| facts(&s, m, flip)).collect(), want.iter().map(|x| x / sum).collect()))
        }).collect::<Vec<_>>()
    }).into_iter().flatten().collect()
}
type Sums = Vec<[f32; 2]>;
/// One tree, level by level. `rows` are (facts, slope, curve, node).
fn plant(rows: &mut [(u32, f32, f32, u32)], x: &[Facts], depth: usize, rate: f32, rng: &mut Rng, threads: usize) -> Tree {
    #[derive(Clone)]
    struct Spot { ask: usize, yes: usize, no: usize, vote: f32 }
    let gain = |g: f32, h: f32| g * g / (h + 4.);
    let mut mask = [0u64; WORDS];
    for i in 0..ALL { if rng.below(100) < 60 { mask[i / 64] |= 1 << (i % 64) } }
    let mut t = vec![Spot { ask: ALL, yes: 0, no: 0, vote: 0. }];
    let mut open = vec![0usize];
    let size = rows.len().div_ceil(threads);
    for level in 0..=depth {
        if open.is_empty() { break }
        let mut slot = vec![u32::MAX; t.len()];
        for (i, &q) in open.iter().enumerate() { slot[q] = i as u32 }
        let (slot, n) = (&slot, open.len());
        let parts: Vec<(Sums, Sums)> = std::thread::scope(|s| {
            let h: Vec<_> = rows.chunks(size).map(|c| s.spawn(move || {
                let (mut sums, mut total) = (vec![[0f32; 2]; if level < depth { n * ALL } else { 0 }], vec![[0f32; 2]; n]);
                for &(r, g, h, q) in c {
                    let i = slot[q as usize];
                    if i == u32::MAX { continue }
                    let i = i as usize;
                    total[i][0] += g; total[i][1] += h;
                    if level == depth { continue }
                    let sums = &mut sums[i * ALL..(i + 1) * ALL];
                    for (w, (&v, &m)) in x[r as usize].iter().zip(&mask).enumerate() {
                        let mut v = v & m;
                        while v != 0 { let e = &mut sums[w * 64 + v.trailing_zeros() as usize]; e[0] += g; e[1] += h; v &= v - 1 }
                    }
                }
                (sums, total)
            })).collect();
            h.into_iter().map(|h| h.join().unwrap()).collect()
        });
        let best = parallel(n, threads, |i| {
            let all = parts.iter().fold([0f32; 2], |a, p| [a[0] + p.1[i][0], a[1] + p.1[i][1]]);
            let mut best = (0.3f32, ALL);
            if level < depth {
                for l in 0..ALL {
                    let y = parts.iter().fold([0f32; 2], |a, p| { let e = p.0[i * ALL + l]; [a[0] + e[0], a[1] + e[1]] });
                    let no = [all[0] - y[0], all[1] - y[1]];
                    if y[1] < 8. || no[1] < 8. { continue }
                    let v = gain(y[0], y[1]) + gain(no[0], no[1]) - gain(all[0], all[1]);
                    if v > best.0 { best = (v, l) }
                }
            }
            (best.1, rate * all[0] / (all[1] + 4.))
        });
        let mut fresh = vec![];
        for (&q, (ask, vote)) in open.iter().zip(best) {
            t[q].vote = vote;
            if ask < ALL {
                let at = t.len();
                (t[q].ask, t[q].no, t[q].yes) = (ask, at, at + 1);
                t.extend(vec![Spot { ask: ALL, yes: 0, no: 0, vote: 0. }; 2]);
                fresh.extend([at, at + 1]);
            }
        }
        let t = &t;
        std::thread::scope(|s| for c in rows.chunks_mut(size) {
            s.spawn(move || for r in c { let q = &t[r.3 as usize]; if q.ask < ALL { r.3 = if has(&x[r.0 as usize], q.ask) { q.yes } else { q.no } as u32 } });
        });
        open = fresh;
    }
    fn lay(t: &[Spot], q: usize, out: &mut Tree) {
        let i = out.len();
        out.push(Node { ask: t[q].ask, yes: 0, vote: t[q].vote });
        if t[q].ask < ALL { lay(t, t[q].no, out); out[i].yes = out.len(); lay(t, t[q].yes, out) }
    }
    let mut out = vec![];
    lay(&t, 0, &mut out);
    out
}
fn exam(p: &[Tree], panel: &str, threads: usize) -> String {
    let text = fs::read_to_string(panel).unwrap();
    let lines: Vec<_> = text.lines().collect();
    let class = |x: i32| if x == -1000 { -2 } else { x.signum() };
    let ok = parallel(lines.len(), threads, |i| {
        let w: Vec<_> = lines[i].split(' ').collect();
        let s = board(w[0]);
        let v: Vec<i32> = w[1..].iter().map(|x| class(x.parse().unwrap())).collect();
        let m = choose(p, &s).0;
        let wins = |s: &State| C4.moves(s).as_slice().iter().any(|&m| C4.has_line(s.mine | C4.landing(s, m)));
        let won = C4.has_line(s.mine | C4.landing(&s, m));
        let after = C4.play(&s, m);
        [v[m as usize] == *v.iter().max().unwrap(), wins(&s) && !won, !won && C4.outcome(&after).is_none() && wins(&after)]
    });
    let share = |k: usize| 100. * ok.iter().filter(|x| x[k]).count() as f32 / ok.len() as f32;
    format!("keeps the value {:.2}%, misses a win {:.2}%, lets them win next move {:.2}%", share(0), share(1), share(2))
}
/// The player plays itself. Zero Guided's search answers about some of its boards, and every answer costs the same.
fn ask(p: &[Tree], a: &[String]) {
    use knotrail_zero::{mcts::{Config, Leaf, Search}, mind::Mind};
    let mind = Mind::from_text(&fs::read_to_string(&a[3]).unwrap()).unwrap();
    let (value, policy) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    let (boards, sims, seed, threads, mode) = (n(4), n(5) as u32, n(6) as u64, n(7), a[9].as_str());
    assert!(["any", "stage", "targeted"].contains(&mode));
    let kept: std::collections::HashSet<_> = fs::read_to_string(&a[8]).unwrap().lines().map(|l| vote_lessons::same(&board(l))).collect();
    assert!(!kept.is_empty());
    let done = parallel(threads, threads, |j| {
        let mut rng = Rng::new(seed * 1_000_003 + j as u64);
        let (mut done, mut seen, mut out) = (0, 0u64, String::new());
        while done < boards / threads {
            let (mut s, mut line) = (C4.start(), String::new());
            let random = rng.below(16);
            while C4.outcome(&s).is_none() {
                let ply = line.len();
                if ply == 6 && vote_lessons::held_out(&s) || kept.contains(&vote_lessons::same(&s)) { break }
                let moves = C4.moves(&s);
                let own = choose(p, &s).0;
                let search = |sims, rng: &mut Rng| { let mut t = Search::new(C4, s, Leaf::Ordered(&value, &policy), Config::new(sims), Rng::new(rng.draw())); t.run(); t };
                let four = |b: u64| moves.as_slice().iter().any(|&m| C4.has_line(b | C4.landing(&s, m)));
                if ply >= random && moves.as_slice().len() > 1 {
                    seen += 1;
                    let stage = (12..30).contains(&ply) && !four(s.mine) && !four(s.theirs);
                    let take = match mode {
                        "any" => rng.below(4) == 0,
                        "stage" => stage && rng.below(4) == 0,
                        _ => stage && search(200, &mut rng).best().0 != own,
                    };
                    if take {
                        let t = search(sims, &mut rng);
                        let mut share = [0.; 7];
                        for (m, n, _) in t.moves() { share[m as usize] = n as f64 / sims as f64 }
                        let row: Vec<_> = share.iter().map(|x| format!("{x:.4}")).collect();
                        out += &format!("x{line} {} {}\n", t.best().0, row.join(" "));
                        done += 1;
                    }
                }
                let m = if ply < random || rng.below(100) < 15 { moves.as_slice()[rng.below(moves.as_slice().len())] } else { own };
                s = C4.play(&s, m);
                line.push((b'0' + m) as char);
            }
        }
        print!("{out}");
        (done, seen)
    });
    eprintln!("{mode}: {} lessons from {} boards of its own games, cpu s {:.0}", done.iter().map(|x| x.0).sum::<usize>(), done.iter().map(|x| x.1).sum::<u64>(), cpu());
}
/// The leaf that a board reaches in each tree.
fn leaf(t: &Tree, f: &Facts) -> usize {
    let mut i = 0;
    while t[i].ask < ALL { i = if has(f, t[i].ask) { t[i].yes } else { i + 1 } }
    i
}
/// The conditions on the way to a leaf.
fn path(t: &Tree, leaf: usize) -> String {
    let (mut i, mut out) = (0, vec![]);
    while i != leaf {
        if leaf >= t[i].yes { out.push(name(t[i].ask)); i = t[i].yes } else { out.push(format!("not {}", name(t[i].ask))); i += 1 }
    }
    out.join(", ")
}
/// Compares with the search of its own teacher. No solver and no opponent is asked.
fn telemetry(p: &[Tree], text: &str, boards: usize) {
    let lines: Vec<&str> = text.lines().take(boards).collect();
    let wins = |s: &State, m: u8| C4.has_line(s.mine | C4.landing(s, m));
    let rows = parallel(lines.len(), 6, |i| {
        let w: Vec<_> = lines[i].split(' ').collect();
        if w.len() != 9 { return None }
        let s = board(&w[0][1..]);
        let share: Vec<f32> = w[2..].iter().map(|x| x.parse().unwrap()).collect();
        let best: u8 = w[1].parse().unwrap();
        let m = choose(p, &s).0;
        let cost = share[best as usize] - share[m as usize];
        let threat = C4.moves(&s).as_slice().iter().any(|&x| C4.has_line(s.theirs | C4.landing(&s, x)));
        let kind = if C4.moves(&s).as_slice().iter().any(|&x| wins(&s, x)) { 0 } else if threat { 1 } else { 2 };
        Some((C4.ply(&s) as usize / 6, kind, cost, s, m, best))
    });
    let rows: Vec<_> = rows.into_iter().flatten().collect();
    println!("search effort lost by its choice, by stones and by kind (boards, clear mistakes, share of all loss)");
    let total: f32 = rows.iter().map(|r| r.2).sum();
    let mean = |v: Vec<f32>| { let n = v.len() as f32; let m = v.iter().sum::<f32>() / n; (100. * m, 196. * (v.iter().map(|x| (x - m).powi(2)).sum::<f32>() / n / n).sqrt()) };
    let quiet = |r: &&(usize, usize, f32, State, u8, u8)| r.1 == 2 && (2..5).contains(&r.0);
    println!("LOST per board {:.3?} of 100, in quiet boards at 12 to 29 stones {:.3?}", mean(rows.iter().map(|r| r.2).collect()), mean(rows.iter().filter(quiet).map(|r| r.2).collect()));
    for kind in 0..3 { for stage in 0..7 {
        let r: Vec<_> = rows.iter().filter(|r| r.0 == stage && r.1 == kind).collect();
        if r.is_empty() { continue }
        println!("{:14} {:2}+ stones {:6} boards {:5.1}% clearly wrong {:5.1}% of the loss", ["win available", "must block", "neither"][kind], stage * 6, r.len(), 100. * r.iter().filter(|r| r.2 > 0.5).count() as f32 / r.len() as f32, 100. * r.iter().map(|r| r.2).sum::<f32>() / total);
    } }
    // Blame: how much more each pattern gave to the wrong move than to the move that its search preferred.
    let (mut blame, mut right) = (std::collections::HashMap::<(usize, usize), (f32, u32)>::new(), std::collections::HashMap::<(usize, usize), f32>::new());
    for (_, _, cost, s, m, best) in &rows {
        for flip in [false, true] {
            if *cost > 0.5 {
                let (a, b) = (facts(s, *m, flip), facts(s, *best, flip));
                for (i, t) in p.iter().enumerate() {
                    let (x, y) = (leaf(t, &a), leaf(t, &b));
                    if x != y { let e = blame.entry((i, x)).or_default(); e.0 += t[x].vote; e.1 += 1; blame.entry((i, y)).or_default().0 -= t[y].vote }
                }
            } else if *cost < 0.05 {
                let f = facts(s, *m, flip);
                for (i, t) in p.iter().enumerate() { let x = leaf(t, &f); *right.entry((i, x)).or_default() += t[x].vote }
            }
        }
    }
    let mut worst: Vec<_> = blame.into_iter().collect();
    worst.sort_by(|a, b| b.1 .0.total_cmp(&a.1 .0));
    let (all, top): (f32, f32) = (worst.iter().map(|x| x.1 .0.max(0.)).sum(), worst.iter().take(100).map(|x| x.1 .0).sum());
    println!("{} patterns pushed for a wrong move; the worst 100 carry {:.1}% of the blame", worst.iter().filter(|x| x.1 .0 > 0.).count(), 100. * top / all);
    for ((i, x), (v, n)) in worst.iter().take(12) {
        println!("tree {} vote {:+.3}, blamed {v:.1} over {n} mistakes, good for {:.1} elsewhere: {}", i + 1, p[*i][*x].vote, right.get(&(*i, *x)).unwrap_or(&0.), path(&p[*i], *x));
    }
}
fn main() {
    let a: Vec<String> = env::args().collect();
    match a[1].as_str() {
        "learn" => {
            let n = |i: usize| a[i].parse::<f32>().unwrap();
            let (trees, depth, rate, share, seed, threads) = (n(3) as usize, n(4) as usize, n(5), n(6), n(7) as u64, n(8) as usize);
            let all = lessons(&a[9..], seed, threads);
            let (mut x, mut want, mut first) = (vec![], vec![], vec![0usize]);
            for (f, w) in all { x.extend(f); want.extend(w); first.push(x.len()) }
            let boards = first.len() - 1;
            let test = boards * 19 / 20;
            eprintln!("boards {boards} moves {} conditions {ALL}", x.len());
            let mut sum = vec![0f32; x.len()];
            let mut rng = Rng::new(seed);
            let mut out = vec![];
            for t in 1..=trees {
                let salt = rng.draw();
                let mut rows: Vec<_> = parallel(threads, threads, |j| {
                    let mut rows = vec![];
                    let mut rng = Rng::new(salt ^ j as u64);
                    for b in test * j / threads..test * (j + 1) / threads {
                        if rng.below(1000) as f32 >= 1000. * share { continue }
                        let (lo, hi) = (first[b], first[b + 1]);
                        let top = sum[lo..hi].iter().cloned().fold(f32::MIN, f32::max);
                        let z: f32 = sum[lo..hi].iter().map(|v| (v - top).exp()).sum();
                        for r in lo..hi { let p = (sum[r] - top).exp() / z; rows.push((r as u32, want[r] - p, (p * (1. - p)).max(1e-3), 0)) }
                    }
                    rows
                }).into_iter().flatten().collect();
                let tree = plant(&mut rows, &x, depth, rate, &mut rng, threads);
                let size = x.len().div_ceil(threads);
                std::thread::scope(|s| for (c, f) in sum.chunks_mut(size).zip(x.chunks(size)) { let tree = &tree; s.spawn(move || for (v, f) in c.iter_mut().zip(f) { *v += vote(tree, f) }); });
                out.push(tree);
                if t % trees.div_ceil(4) == 0 || t == trees {
                    let ok = (test..boards).filter(|&b| { let best = |v: &[f32]| (first[b]..first[b + 1]).max_by(|&i, &j| v[i].total_cmp(&v[j])).unwrap(); best(&sum) == best(&want) }).count();
                    write(&a[2], &out);
                    eprintln!("{} trees {t} agrees with its search on unseen boards {:.2}% · {}", a[2], 100. * ok as f32 / (boards - test) as f32, exam(&out, "work/arena/exam.txt", threads));
                }
            }
        }
        "exam" => for f in &a[3..] { println!("{f} {}", exam(&read(f), &a[2], 8)) },
        "play" => {
            let p = read(&a[2]);
            for line in std::io::stdin().lock().lines() {
                let (line, t) = (line.unwrap(), cpu());
                let (m, v) = choose(&p, &board(line.split_once(' ').map_or("", |x| x.1).trim()));
                println!("{m} 0 {:.2} 1 {:.0}", (cpu() - t) * 1e6, v * 1000.);
            }
        }
        "ask" => ask(&read(&a[2]), &a),
        "telemetry" => telemetry(&read(&a[2]), &fs::read_to_string(&a[3]).unwrap(), a[4].parse().unwrap()),
        other => panic!("unknown job {other}"),
    }
}
