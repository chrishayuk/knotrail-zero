//! Compare the future return of two uses of one memory slot. The only
//! feedback for the ranker comes from playing games to termination.
use super::*;
use knotrail_zero::{
    arena::Player,
    policy::{cell_of, fits, softmax},
};
use std::collections::HashSet;
const DIM: usize = 10;
type Features = [f64; DIM];
const COLS: &str =
    "support gap uncertainty mismatch consequence outcome surprise remaining ply overlap";
const HORIZON: usize = 4;
const PAIRS: usize = 64;
const ROOTS: usize = 128;
const WINDOWS: [usize; 3] = [8, 11, 15];

struct ConfigDir {
    work: String,
    out: String,
    threads: usize,
}
impl ConfigDir {
    fn new(args: &[String]) -> Self {
        let c = Self {
            work: arg(args, "work", "work/future".into()),
            out: arg(args, "out", "results/future".into()),
            threads: arg(args, "threads", 8),
        };
        for path in [&c.work, &c.out] {
            fs::create_dir_all(path).unwrap()
        }
        c
    }
    fn book(&self, name: &str, p: &Policy) -> Evaluator {
        let file = format!("{}/{name}.knotrail", self.work);
        assert!(
            !Path::new(&file).exists(),
            "choose a fresh --work directory"
        );
        let mut e = Evaluator::create(Path::new(&file), &C4).unwrap();
        publish(&mut e, p, 0);
        e
    }
}
#[derive(Clone)]
struct Event {
    l: Lesson,
    action: u8,
    q: f64,
    gap: f64,
    outcome: f64,
    remaining: usize,
}
// Exact action sequence and outcome for both sides. No solver or tactical tests.
fn game(p: &CompiledPolicy, key: u64) -> Vec<Event> {
    episode(p, key, usize::MAX).0
}
fn episode(p: &CompiledPolicy, key: u64, limit: usize) -> (Vec<Event>, bool) {
    let mut r = Rng::new(key);
    let mut s = starts(&C4, Kind::Random, &[], 1, r.draw())[0];
    let mut path = Vec::new();
    while C4.outcome(&s).is_none() && path.len() < limit {
        let mut tree = Search::new(C4, s, Leaf::Prior(p), Config::new(SIMS), Rng(r.draw()));
        tree.run();
        let mv = tree.moves();
        let total: u32 = mv.iter().map(|m| m.1).sum();
        assert!(total > 0);
        let mut pick = r.below(total as usize) as u32;
        let chosen = mv
            .iter()
            .position(|m| {
                if pick < m.1 {
                    true
                } else {
                    pick -= m.1;
                    false
                }
            })
            .unwrap();
        let (action, _, q) = mv[chosen];
        let (best, top) = tree.best();
        let runner = mv
            .iter()
            .filter(|m| m.0 != best && m.1 > 0)
            .map(|m| m.2)
            .max_by(f64::total_cmp)
            .unwrap_or(top);
        let share = mv.iter().map(|m| m.1 as f64 / total as f64).collect();
        path.push(Event {
            l: Lesson { s, share },
            action,
            q,
            gap: top - runner,
            outcome: 0.,
            remaining: 0,
        });
        s = C4.play(&s, action);
    }
    let Some(mut z) = C4.outcome(&s) else {
        return (path, false);
    };
    for (i, item) in path.iter_mut().rev().enumerate() {
        z = -z;
        item.outcome = z;
        item.remaining = i + 1;
    }
    (path, true)
}
fn shuffle<T>(ls: &mut [T], key: u64) {
    let mut r = Rng::new(key);
    for i in (1..ls.len()).rev() {
        ls.swap(i, r.below(i + 1))
    }
}
// Fraction of teacher-preferred move activations shared with a reference
// sample. Templates that also activate for every competing move are ignored.
fn signature(p: &Policy, l: &Lesson) -> Vec<bool> {
    let mv = C4.moves(&l.s);
    let target = first(&l.share);
    let coords: Vec<_> = mv
        .as_slice()
        .iter()
        .map(|&m| cell_of(&C4, C4.landing(&l.s, m)))
        .collect();
    p.terms
        .iter()
        .map(|t| {
            let yes = |(x, y)| fits(&C4, &t.template, &l.s, x, y);
            yes(coords[target]) && coords.iter().any(|&xy| !yes(xy))
        })
        .collect()
}
fn frequency(p: &Policy, ls: &[Lesson]) -> Vec<f64> {
    let mut f = vec![0.; p.terms.len()];
    for l in ls {
        for (a, hit) in f.iter_mut().zip(signature(p, l)) {
            *a += f64::from(hit) / ls.len() as f64
        }
    }
    f
}
fn features(e: &Event, p: &Policy, compiled: &CompiledPolicy, f: &[f64]) -> Features {
    let l = &e.l;
    let mut prob: Vec<_> = C4
        .moves(&l.s)
        .as_slice()
        .iter()
        .map(|&m| compiled.raw(&l.s, C4.landing(&l.s, m)))
        .collect();
    softmax(&mut prob);
    let i = first(&l.share);
    let other = l
        .share
        .iter()
        .enumerate()
        .filter(|(j, _)| *j != i)
        .map(|(_, x)| *x)
        .fold(0., f64::max);
    let mismatch = prob
        .iter()
        .zip(&l.share)
        .map(|(x, y)| (x - y).abs())
        .sum::<f64>()
        / 2.;
    let sig = signature(p, l);
    let mut overlap = 0.;
    let mut count = 0;
    for (yes, x) in sig.into_iter().zip(f) {
        if yes {
            overlap += x;
            count += 1
        }
    }
    [
        l.share[i],
        l.share[i] - other,
        1. - prob[first(&prob)],
        mismatch,
        e.gap,
        e.outcome,
        (e.q - e.outcome).abs(),
        e.remaining as f64 / 42.,
        C4.ply(&l.s) as f64 / 42.,
        overlap / count.max(1) as f64,
    ]
}
fn fields(x: &Features) -> String {
    x.iter()
        .map(|v| v.to_string())
        .collect::<Vec<_>>()
        .join(" ")
}
fn collect(p: &CompiledPolicy, key: u64, n: usize, seen: &mut HashSet<State>) -> Vec<Event> {
    let mut pool = vec![];
    let mut r = Rng::new(key);
    while pool.len() < n {
        for item in game(p, r.draw()) {
            if item.l.share.len() > 1 && seen.insert(canonical(item.l.s)) {
                pool.push(item)
            }
        }
    }
    shuffle(&mut pool, r.draw());
    pool.truncate(n);
    pool
}
fn probes(key: u64, seen: &mut HashSet<State>, n: usize) -> Vec<State> {
    starts(&C4, Kind::Random, &[], n * 4, key)
        .into_iter()
        .filter(|&s| seen.insert(canonical(s)))
        .take(n)
        .collect()
}
// Twice the score, two games per root. Both policies are deterministic.
fn points(p: &Player, opponent: &Player, roots: &[State]) -> usize {
    let mut total = 0;
    let mut rng = Rng::new(0);
    for &root in roots {
        for mut mine in [true, false] {
            let mut s = root;
            while C4.outcome(&s).is_none() {
                let who = if mine { p } else { opponent };
                s = C4.play(&s, who.choose(&C4, &s, &mut rng));
                mine = !mine;
            }
            let z = C4.outcome(&s).unwrap();
            total += (1. + if mine { z } else { -z }) as usize;
        }
    }
    total
}
struct Tape {
    batches: Vec<Vec<Lesson>>,
    keys: Vec<u64>,
    roots: Vec<State>,
}
fn continue_with(parent: &Policy, tape: &Tape, item: &Lesson) -> Policy {
    continue_group(parent, tape, std::slice::from_ref(item))
}
fn continue_group(parent: &Policy, tape: &Tape, items: &[Lesson]) -> Policy {
    let mut policy = parent.clone();
    let cfg = Cfg {
        passes: 2,
        rate: 0.012,
        ..Cfg::new(1)
    };
    for (i, ls) in tape.batches.iter().enumerate() {
        let mut ls = ls.clone();
        if i < 2 {
            ls.extend_from_slice(items)
        }
        assert_eq!(ls.len(), 64);
        fit(&C4, &mut policy, &ls, &cfg, tape.keys[i]);
    }
    policy
}
fn window(dir: &ConfigDir, seed: u64, g: usize) {
    let name = format!("pairs-{seed}-{g}");
    let p = source(seed, g);
    let mut book = dir.book(&name, &p);
    let base = hex(&book.tip);
    let mut log=assess::writer(&dir.out,&name,&format!("pair repeat side mine theirs action {} points2 own_support alternative_support parent private",COLS));
    let mut audit = assess::writer(&dir.work, &name, "mine theirs");
    let cp = p.compile(&C4);
    let opp = direct(&p);
    let mut rng = Rng::of(981_107, seed, g as u64);
    let mut seen = HashSet::new();
    let candidates = collect(&cp, rng.draw(), PAIRS * 2, &mut seen);
    let reference = collect(&cp, rng.draw(), 64, &mut seen);
    let freq = frequency(&p, &reference.into_iter().map(|x| x.l).collect::<Vec<_>>());
    let xs: Vec<_> = candidates
        .iter()
        .map(|x| features(x, &p, &cp, &freq))
        .collect();
    let mut cross = assess::writer(
        &dir.out,
        &format!("cross-{seed}-{g}"),
        "pair repeat side other_points2",
    );
    let mut tapes = vec![];
    for _ in 0..2 {
        let mut tape = Tape {
            batches: vec![],
            keys: vec![],
            roots: vec![],
        };
        for i in 0..HORIZON {
            let events = collect(&cp, rng.draw(), if i < 2 { 63 } else { 64 }, &mut seen);
            tape.batches.push(events.into_iter().map(|x| x.l).collect());
            tape.keys.push(rng.draw());
        }
        tape.roots = probes(rng.draw(), &mut seen, ROOTS);
        assert_eq!(tape.roots.len(), ROOTS);
        tapes.push(tape);
    }
    for (rep, tape) in tapes.iter().enumerate() {
        let fitted = par::map(&candidates, dir.threads, |_, x| {
            continue_with(&p, tape, &x.l)
        });
        let checked: Vec<_> = fitted.into_iter().map(|q| trial(&mut book, q)).collect();
        let scores = par::map(&checked, dir.threads, |i, (q, _)| {
            let player = direct(q);
            let cp = q.compile(&C4);
            (
                points(&player, &opp, &tape.roots),
                points(&player, &opp, &tapes[rep ^ 1].roots),
                response(&cp, &candidates[i].l).0,
                response(&cp, &candidates[i ^ 1].l).0,
            )
        });
        for (i, item) in candidates.iter().enumerate() {
            let (score, swapped, local, other) = scores[i];
            writeln!(cross, "{} {rep} {} {swapped}", i / 2, i % 2).unwrap();
            writeln!(
                log,
                "{} {rep} {} {} {} {} {} {score} {local} {other} {base} {}",
                i / 2,
                i % 2,
                item.l.s.mine,
                item.l.s.theirs,
                item.action,
                fields(&xs[i]),
                checked[i].1
            )
            .unwrap();
        }
        assert_eq!(base, hex(&book.tip));
    }
    let mut all: Vec<_> = seen.into_iter().collect();
    all.sort();
    for s in all {
        writeln!(audit, "{} {}", s.mine, s.theirs).unwrap()
    }
    println!("{name} complete");
}
pub fn pairs(args: &[String]) {
    let dir = ConfigDir::new(args);
    for seed in 1..=3 {
        for g in WINDOWS {
            window(&dir, seed, g)
        }
    }
}
mod rank;
pub fn ranking(args: &[String]) {
    rank::train(&ConfigDir::new(args));
}

mod stream;
pub use stream::streams;
mod test;
pub use test::evaluate;
mod selector;
pub use selector::select;

pub use test::confirm;
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn action_chain_and_terminal_signs_are_preserved() {
        let p = Policy::default().compile(&C4);
        let key = (0..100).find(|k| game(&p, *k).len() >= 5).unwrap();
        let path = game(&p, key);
        for pair in path.windows(2) {
            assert_eq!(C4.play(&pair[0].l.s, pair[0].action), pair[1].l.s);
            assert_eq!(pair[0].outcome, -pair[1].outcome);
            assert_eq!(pair[0].remaining, pair[1].remaining + 1);
        }
        let last = path.last().unwrap();
        assert_eq!(
            C4.outcome(&C4.play(&last.l.s, last.action)),
            Some(-last.outcome)
        );
        let (cut, complete) = episode(&p, key, 4);
        assert!(!complete);
        assert_eq!(cut.len(), 4);
        assert!(cut
            .iter()
            .zip(path)
            .all(|(a, b)| a.action == b.action && a.l.s == b.l.s && a.remaining == 0));
    }
    #[test]
    fn identical_slot_and_tape_give_identical_policies() {
        let p = Policy::from_text("move-term 0.35 1 -1,0,4\nmove-term 0.2 2 0,-1,2\n").unwrap();
        let mut seen = HashSet::new();
        let ls = collect(&p.compile(&C4), 234, 128, &mut seen);
        let tape = Tape {
            batches: (0..4)
                .map(|i| {
                    ls[..if i < 2 { 63 } else { 64 }]
                        .iter()
                        .map(|e| e.l.clone())
                        .collect()
                })
                .collect(),
            keys: vec![0, 1, 2, 3],
            roots: vec![],
        };
        let a = continue_with(&p, &tape, &ls[64].l);
        assert_ne!(a, p);
        assert_eq!(a, continue_with(&p, &tape, &ls[64].l));
        assert_eq!(points(&direct(&a), &direct(&a), &[ls[110].l.s]), 2);
    }
}
mod consequences;
pub use consequences::{force, reacquire};

mod whole;
pub use whole::whole;

pub mod strategy;
