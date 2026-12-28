//! Bounded rehearsal in a policy-only loop. Each arm generates its own
//! experience. The held-out search examples are not fitted or retrieved.
mod memory;
use super::*;
use crate::teachers::canonical;
use knotrail_zero::{
    arena::cpu,
    game::State,
    knot::{hex, Evaluator},
    mcts::{Config, Leaf, Search},
    mind::Mind,
    par,
    policy::CompiledPolicy,
    rng::Rng,
    starts::{starts, Kind},
    teach::{first, fit, Cfg, Lesson},
};
use memory::{Archive, CAP, REPLAY};
use std::{path::Path, time::Instant};

const STEPS: usize = 120;
const TRIAL: usize = 24;
const TRAIN: usize = 256;
const HOLD: usize = 64;
const ANCHOR: usize = 256;
const SIMS: u32 = 100;
const RESULT: &str = "results/rehearsal";
const WORK: &str = "work/rehearsal";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Arm {
    Cached,
    Recent,
    Uniform,
    Loss,
    Index,
    Learned,
    Both,
}
impl Arm {
    const ALL: [Self; 6] = [
        Self::Uniform,
        Self::Loss,
        Self::Index,
        Self::Learned,
        Self::Both,
        Self::Recent,
    ];
    fn directed(self) -> bool {
        matches!(self, Self::Index | Self::Both)
    }
    fn learned(self) -> bool {
        matches!(self, Self::Learned | Self::Both)
    }
}

// This split is constant across all generations, including mirror images.
fn held(s: State) -> bool {
    let c = canonical(s);
    Rng::of(c.mine, 43, c.theirs).below(5) == 0
}
fn initial(seed: u64) -> (Vec<Lesson>, Vec<Lesson>) {
    let anchor = if seed == 1 { 7 } else { 5 };
    let (mut train, mut hold) = (vec![], vec![]);
    let mut seen = std::collections::HashSet::new();
    for g in (anchor - 3..anchor).rev() {
        let [a, b] = super::methods::read(seed, g);
        for (want, rows) in [(false, a), (true, b)] {
            for l in rows {
                if held(l.s) != want || !seen.insert(canonical(l.s)) {
                    continue;
                }
                if want {
                    hold.push(l)
                } else {
                    train.push(l)
                }
            }
        }
    }
    let mut rng = Rng::new(10_000 + seed);
    for rows in [&mut train, &mut hold] {
        for i in (1..rows.len()).rev() {
            rows.swap(i, rng.below(i + 1))
        }
    }
    assert!(train.len() >= CAP && hold.len() >= ANCHOR);
    train.truncate(CAP);
    hold.truncate(ANCHOR);
    (train, hold)
}
fn experience(p: &Policy, seed: u64, threads: usize) -> (Vec<Lesson>, Vec<Lesson>) {
    let compiled = p.compile(&C4);
    let groups: Vec<_> = (0..(TRAIN + HOLD) / 8).collect();
    let batches = par::map(&groups, threads, |i, _| {
        let mut rng = Rng::of(seed, 31, i as u64);
        let mut s = C4.start();
        let is_hold = i >= TRAIN / 8;
        let mut ls = vec![];
        for _ in 0..8 {
            while s == C4.start()
                || C4.outcome(&s).is_some()
                || C4.moves(&s).n < 2
                || held(s) != is_hold
            {
                s = starts(&C4, Kind::Random, &[], 1, rng.draw())[0];
            }
            let mut search = Search::new(
                C4,
                s,
                Leaf::Prior(&compiled),
                Config::new(SIMS),
                Rng(rng.draw()),
            );
            search.run();
            let moves = search.moves();
            let n: u32 = moves.iter().map(|m| m.1).sum();
            assert!(n > 0);
            ls.push(Lesson {
                s,
                share: moves.iter().map(|m| m.1 as f64 / n as f64).collect(),
            });
            let mut pick = rng.below(n as usize) as u32;
            let m = moves
                .iter()
                .find(|m| {
                    if pick < m.1 {
                        true
                    } else {
                        pick -= m.1;
                        false
                    }
                })
                .unwrap()
                .0;
            s = C4.play(&s, m);
        }
        ls
    });
    let mut train: Vec<_> = batches.into_iter().flatten().collect();
    let test = train.split_off(TRAIN);
    (train, test)
}
fn update(old: &Policy, data: &[Lesson], seed: u64, terms: usize) -> Policy {
    let mut p = old.clone();
    let cfg = Cfg {
        passes: 2,
        rate: 0.012,
        ..Cfg::new(1)
    };
    fit(&C4, &mut p, data, &cfg, seed);
    let mut ids: Vec<_> = (0..p.terms.len()).collect();
    let diff = |i: usize| (p.terms[i].weight - old.terms[i].weight).abs();
    ids.sort_by(|&a, &b| diff(b).total_cmp(&diff(a)));
    for &i in &ids[terms..] {
        p.terms[i].weight = old.terms[i].weight;
    }
    p
}
fn response(p: &CompiledPolicy, l: &Lesson) -> (f64, f64) {
    let v: Vec<_> = C4
        .moves(&l.s)
        .as_slice()
        .iter()
        .map(|&m| p.raw(&l.s, C4.landing(&l.s, m)))
        .collect();
    let target = first(&l.share);
    let runner = v
        .iter()
        .enumerate()
        .filter(|(i, _)| *i != target)
        .map(|(_, s)| *s)
        .fold(f64::NEG_INFINITY, f64::max);
    (l.share[first(&v)], v[target] - runner)
}
struct Evidence {
    recent: f64,
    history: f64,
    margins: Vec<f64>,
}
impl Evidence {
    fn of(p: &Policy, test: &[Lesson], anchor: &[Lesson]) -> Self {
        let a = p.compile(&C4);
        let recent = test.iter().map(|l| response(&a, l).0).sum::<f64>() / test.len() as f64;
        let h: Vec<_> = anchor.iter().map(|l| response(&a, l)).collect();
        Self {
            recent,
            history: h.iter().map(|x| x.0).sum::<f64>() / h.len() as f64,
            margins: h.iter().map(|x| x.1).collect(),
        }
    }
}
fn qualify(e: &[Evidence; 3], floor: f64, dual: bool) -> usize {
    let mut best = 0;
    for j in [1, 2] {
        if dual
            && (e[j].history < floor
                || e[j].history < e[0].history - 0.002
                || e[j].recent < e[0].recent - 0.002)
        {
            continue;
        }
        let score = |i: usize| e[i].recent + if dual { e[i].history } else { 0. };
        if score(j) > score(best) + 1e-10 {
            best = j
        }
    }
    best
}
fn trial(book: &mut Evaluator, p: Policy) -> (Policy, String) {
    let tip = book.tip;
    let m = Mind {
        policy: p,
        ..Mind::default()
    };
    let pin = book.trial_mind(&m).unwrap();
    let back = book.mind(pin).unwrap();
    assert_eq!(m, back);
    assert_eq!(book.tip, tip);
    (back.policy, hex(&pin))
}
fn publish(book: &mut Evaluator, p: &Policy, g: usize) {
    let m = Mind {
        policy: p.clone(),
        ..Mind::default()
    };
    book.install_mind(&m, &format!("rehearsal step {g}"))
        .unwrap();
    assert_eq!(book.mind(book.tip).unwrap(), m);
}
fn run(arm: Arm, seed: u64, threads: usize, steps: usize, work: &str, out: &str) {
    let name = format!("{seed}-{arm:?}");
    let dir = format!("{work}/{name}");
    fs::create_dir_all(&dir).unwrap();
    fs::create_dir_all(out).unwrap();
    let path = Path::new(&dir).join("history.knotrail");
    assert!(
        !path.exists(),
        "use a fresh --work directory for a new trial"
    );
    let mut book = Evaluator::create(&path, &C4).unwrap();
    let mut p = source(seed, 15);
    publish(&mut book, &p, 0);
    let (past, anchor) = initial(seed);
    let mut memory = Archive::new(arm.learned());
    let mut storage = Rng::of(seed, 71, 0);
    memory.add(past, 0, &p, &mut storage);
    let start = Evidence::of(&p, &anchor, &anchor);
    let mut previous = start.margins;
    let mut log = BufWriter::new(fs::File::create(format!("{out}/{name}.txt")).unwrap());
    writeln!(log,"# step accepted old_recent raw_recent repair_recent old_hist raw_hist repair_hist losses replay_hits random_hits total_age postings_read index_links retrieval_us step_ms bytes warned warned_failed others others_failed raw_pin repair_pin holder_pin").unwrap();
    let mut audit = BufWriter::new(fs::File::create(format!("{dir}/roots")).unwrap());
    let mut saved = false;
    for g in 1..=steps {
        let clock = Instant::now();
        let key = seed * 1_000_000 + g as u64;
        let (mut fresh, hold) = experience(&p, key, threads);
        for l in fresh.iter().chain(&hold) {
            let s = canonical(l.s);
            writeln!(audit, "{} {}", s.mine, s.theirs).unwrap();
        }
        let (raw, rpin) = trial(&mut book, update(&p, &fresh, key, TRIAL));
        let mut selected = memory.select(arm, g, &p, &raw, seed);
        let retrieved = selected.train.clone();
        fresh.append(&mut selected.train);
        assert_eq!(fresh.len(), TRAIN + REPLAY);
        let (repair, ppin) = trial(&mut book, update(&p, &fresh, key + 100_000, 2 * TRIAL));
        fresh.truncate(TRAIN);
        let e = [&p, &raw, &repair].map(|q| Evidence::of(q, &hold, &anchor));
        let win = qualify(&e, start.history - 0.01, arm != Arm::Recent);
        let mut warn = [0; 4];
        for (j, &m) in e[0].margins.iter().enumerate() {
            if m <= 0. {
                continue;
            }
            let k = if m < previous[j] - 0.01 { 0 } else { 2 };
            warn[k] += 1;
            warn[k + 1] += usize::from(e[1].margins[j] < 0.);
        }
        if !saved
            && arm == Arm::Both
            && win == 2
            && e[1].history < e[0].history
            && e[2].history >= e[0].history
        {
            let mut case =
                BufWriter::new(fs::File::create(format!("{out}/{seed}-example.txt")).unwrap());
            writeln!(case, "# step {g} retrieved_slot mine theirs visit_shares").unwrap();
            for (i, l) in selected.slots.iter().zip(retrieved) {
                writeln!(case, "{i} {} {} {:?}", l.s.mine, l.s.theirs, l.share).unwrap();
            }
            for (suffix, q) in [("before", &p), ("proposal", &raw), ("repair", &repair)] {
                fs::write(format!("{out}/{seed}-{suffix}.policy"), q.to_text()).unwrap();
            }
            saved = true;
        }
        previous = e[0].margins.clone();
        if win != 0 {
            p = if win == 1 { raw } else { repair };
            publish(&mut book, &p, g);
        }
        memory.add(fresh, g, &p, &mut storage);
        if g % 20 == 0 || g == steps {
            fs::write(format!("{out}/{name}-{g}.policy"), p.to_text()).unwrap();
        }
        writeln!(log,"{g} {win} {:.8} {:.8} {:.8} {:.8} {:.8} {:.8} {} {} {} {} {} {} {:.2} {:.3} {} {} {} {} {} {rpin} {ppin} {}",e[0].recent,e[1].recent,e[2].recent,e[0].history,e[1].history,e[2].history,selected.universe,selected.hits,selected.random,selected.age,selected.reads,memory.links(),selected.micros,clock.elapsed().as_secs_f64()*1000.,book.bytes,warn[0],warn[1],warn[2],warn[3],hex(&book.tip)).unwrap();
        if g % 10 == 0 {
            log.flush().unwrap();
            println!("{name} {g} {}", book.bytes);
        }
    }
    writeln!(log, "# admission predictor {:?}", memory.learned()).unwrap();
}
pub fn train(args: &[String]) {
    let threads = arg(args, "threads", 2);
    let seed = arg(args, "seed", 3u64);
    let steps = arg(args, "steps", STEPS);
    let work = arg(args, "work", WORK.to_string());
    let out = arg(args, "out", RESULT.to_string());
    let name = arg(args, "arm", "all".to_string());
    assert!((1..=3).contains(&seed) && steps > 0);
    let mut done = false;
    for arm in Arm::ALL.into_iter().chain([Arm::Cached]) {
        if (name == "all" && arm != Arm::Cached) || name == format!("{arm:?}") {
            run(arm, seed, threads, steps, &work, &out);
            done = true;
        }
    }
    assert!(done, "unknown arm");
}
pub(crate) mod assess;
pub use assess::evaluate;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retention_can_veto_a_recent_win_and_admit_the_repair() {
        let item = |recent, history| Evidence {
            recent,
            history,
            margins: vec![],
        };
        let e = [item(0.5, 0.7), item(0.55, 0.68), item(0.52, 0.71)];
        assert_eq!(qualify(&e, 0.69, false), 1);
        assert_eq!(qualify(&e, 0.69, true), 2);
        assert_eq!(qualify(&e, 0.72, true), 0);
    }
    #[test]
    fn self_play_is_reproducible_and_the_split_is_disjoint() {
        let p = Policy::default();
        let (a, b) = experience(&p, 52, 1);
        let (c, d) = experience(&p, 52, 3);
        assert_eq!((a.len(), b.len()), (TRAIN, HOLD));
        assert!(a.iter().all(|l| !held(l.s)));
        assert!(b.iter().all(|l| held(l.s)));
        for (l, r) in a.iter().chain(&b).zip(c.iter().chain(&d)) {
            assert_eq!((l.s, &l.share), (r.s, &r.share));
        }
    }
}
pub mod future;
