//! Matched self-play, fast revisions, and a separately published player.
use super::{arg, direct, fs, BufWriter, Write, C4};
use knotrail_zero::{
    arena::{cpu, play_match, Player},
    game::State,
    knot::{hex, Evaluator},
    learn,
    mind::Mind,
    model::Term,
    par,
    rng::Rng,
    teach::{self, Lesson},
};
use std::{collections::VecDeque, path::Path};
pub mod investigate;
mod play;
mod qualify;
mod repair;
use play::Event;
const ARMS: [&str; 10] = ["C2", "C3", "C4", "C5", "C6", "S3", "S4", "S5", "S6", "S7"];
struct Dirs {
    work: String,
    out: String,
}

fn fit(m: &mut Mind, batch: &[Event], growth: Option<u32>, key: u64) {
    let policy = teach::Cfg {
        passes: 2,
        rate: 0.012,
        grow: 2,
        beam: 8,
        cells: 4,
        ..teach::Cfg::new(1)
    };
    let value = learn::Cfg {
        passes: 2,
        rate: 0.006,
        grow: 1,
        beam: 8,
        cells: 4,
        ..learn::Cfg::new(1)
    };
    let ls: Vec<_> = batch.iter().map(|e| e.lesson.clone()).collect();
    let data: Vec<_> = batch.iter().map(|e| (e.lesson.s, e.value)).collect();
    if let Some(born) = growth {
        teach::grow_fixed(&C4, &mut m.policy, &ls, &policy, born, key);
        if let Some(c) = learn::induce(&C4, &m.model, &data, &value)
            .into_iter()
            .find(|c| !m.model.terms.iter().any(|t| t.template == c.template))
        {
            m.model.terms.push(Term {
                born,
                weight: 0.,
                template: c.template,
            })
        }
    } else {
        teach::fit(&C4, &mut m.policy, &ls, &policy, key);
    }
    learn::fit(&C4, &mut m.model, &data, &value, key);
}
fn cap(ts: &mut Vec<Term>, n: usize) {
    while ts.len() > n {
        let i = ts
            .iter()
            .enumerate()
            .min_by(|a, b| a.1.weight.abs().total_cmp(&b.1.weight.abs()))
            .unwrap()
            .0;
        ts.remove(i);
    }
}
fn agreement(m: &Mind, batch: &[Event]) -> i32 {
    let a = direct(&m.policy);
    batch
        .iter()
        .filter(|e| {
            let s = e.lesson.s;
            let mv = C4.moves(&s).as_slice()[teach::first(&e.lesson.share)];
            a.choose(&C4, &s, &mut Rng::new(0)) == mv
        })
        .count() as i32
}
fn duration(arm: &str, g: u32, drop: i32, waiting: usize) -> usize {
    if g.is_multiple_of(5) {
        return waiting;
    }
    match arm {
        "S4" => 0,
        "S5" if drop <= 0 => 0,
        "S7" => waiting.min(if drop > 0 { 2 } else { 0 }),
        _ => waiting,
    }
}
fn save(dir: &str, g: u32, label: &str, m: &Mind) {
    let path = format!("{dir}/{g}-{label}.model");
    fs::write(&path, m.to_text()).unwrap();
    assert_eq!(&crate::args::load_mind(&path), m);
}
fn start(seed: u64) -> Mind {
    crate::study::pilot("work/experiments", seed, 1)
        .generations()
        .unwrap()[&15]
        .clone()
}
fn train(d: &Dirs, seed: u64, arm: &str, end: u32) {
    train_with(d, seed, arm, end, None)
}
fn train_with(
    Dirs { work, out }: &Dirs,
    seed: u64,
    arm: &str,
    end: u32,
    mut mentor: Option<&mut investigate::capability::specialise::Mentor>,
) {
    let tag = format!("{arm}-{seed}-{end}");
    let dir = format!("{work}/{tag}");
    fs::create_dir(&dir).expect("choose a fresh run directory");
    let mut book = Evaluator::create(Path::new(&format!("{dir}/history.knotrail")), &C4).unwrap();
    let mut boards = BufWriter::new(fs::File::create(format!("{dir}/boards")).unwrap());
    let mut log = BufWriter::new(fs::File::create(format!("{out}/{tag}.txt")).unwrap());
    writeln!(log,"step drop replay_batches branches fast_policy fast_value slow_policy slow_value bytes cpu_s trial published").unwrap();
    let recording = arm == "R" || mentor.is_some();
    let mut fast = if recording && seed > 3 {
        investigate::initial(seed)
    } else {
        start(seed)
    };
    let mut slow = fast.clone();
    save(&dir, 0, "slow", &slow);
    book.install_mind(&slow, "start").unwrap();
    let (p, v) = (fast.policy.terms.len(), fast.model.terms.len());
    let mut pool = VecDeque::<Event>::new();
    let mut past = VecDeque::from([fast.clone()]);
    let mut pending = vec![];
    let mut replay = VecDeque::new();
    let sleep = recording || arm.starts_with('S');
    if let Some(m) = mentor.as_mut() {
        m.start(&slow.policy);
    }
    let begin = cpu();
    for g in 1..=end {
        let mut r = Rng::of(seed, 1_100_001, u64::from(g));
        let old = &past[r.below(past.len())];
        let (main, _) = match mentor.as_ref().filter(|m| m.ready()) {
            Some(m) => m.collect(&fast, r.draw(), 96),
            None => play::collect(arm, &fast, &slow, old, r.draw(), 96, None),
        };
        let history = if pool.is_empty() {
            &main[..]
        } else {
            pool.make_contiguous()
        };
        let mut sample = || {
            (0..32)
                .map(|_| history[r.below(history.len())].clone())
                .collect::<Vec<_>>()
        };
        let mut wake = sample();
        let mut rest = sample();
        let before = agreement(&fast, &rest);
        wake.extend_from_slice(&main);
        let auxiliary_key = r.draw();
        let key = r.draw();
        let sleep_key = r.draw();
        let growth = g
            .is_multiple_of(10)
            .then_some(g + if recording && seed > 3 { 100 } else { 15 });
        fit(&mut fast, &wake, growth, key);
        cap(&mut fast.policy.terms, p + 24);
        cap(&mut fast.model.terms, v + 12);
        let drop = before - agreement(&fast, &rest);
        let (aux, branches) = match mentor.as_ref().filter(|m| m.ready()) {
            Some(m) => m.collect(&fast, auxiliary_key, 32),
            None => play::collect(
                arm,
                &fast,
                &slow,
                old,
                auxiliary_key,
                32,
                (arm == "S6").then_some(history),
            ),
        };
        for e in main.iter().chain(&aux) {
            if let Some(m) = mentor.as_mut() {
                m.observe(e.lesson.s);
            }
            writeln!(boards, "{} {}", e.lesson.s.mine, e.lesson.s.theirs).unwrap();
        }
        pool.extend(main);
        while pool.len() > 8 * 96 {
            pool.pop_front();
        }
        rest.extend(aux);
        if recording && mentor.is_none() {
            investigate::record(&dir, g, &fast, &rest, sleep_key)
        }
        if sleep {
            replay.push_back((rest, sleep_key));
        } else {
            fit(&mut fast, &rest, None, sleep_key)
        }
        pending.push(fast.clone());
        let checkpoint = g.is_multiple_of(25);
        if checkpoint {
            save(&dir, g, "fast", &fast);
            save(&dir, g, "pre", &slow);
            past.push_back(fast.clone());
            if past.len() > 4 {
                past.pop_front();
            }
        }
        let n = duration(if recording { "S4" } else { arm }, g, drop, replay.len());
        let mut trial = String::from("-");
        if !sleep || n > 0 {
            let mut candidate = slow.clone();
            for revision in pending.drain(..) {
                candidate.consolidate(&revision, 0.01)
            }
            if checkpoint {
                save(&dir, g, "merge", &candidate)
            }
            for (batch, k) in replay.drain(..n) {
                fit(&mut candidate, &batch, None, k)
            }
            let tip = book.tip;
            let pin = book.trial_mind(&candidate).unwrap();
            assert_eq!(book.tip, tip);
            assert_eq!(book.mind(pin).unwrap(), candidate);
            trial = hex(&pin);
            let id = book
                .install_mind(&candidate, &format!("{tag} at {g}"))
                .unwrap();
            slow = book.mind(id).unwrap();
            assert_eq!(slow, candidate);
        }
        if checkpoint {
            if let Some(m) = mentor.as_mut() {
                m.update(g, &slow.policy);
            }
            assert!(pending.is_empty() && replay.is_empty());
            save(&dir, g, "slow", &slow);
            if !recording && end > 100 && g <= 100 {
                for label in ["pre", "merge", "fast", "slow"] {
                    let suffix = format!("{g}-{label}.model");
                    assert_eq!(
                        fs::read(format!("{dir}/{suffix}")).unwrap(),
                        fs::read(format!("{work}/{arm}-{seed}-100/{suffix}")).unwrap()
                    );
                }
            }
        }
        writeln!(
            log,
            "{g} {drop} {n} {branches} {} {} {} {} {} {:.5} {trial} {}",
            fast.policy.terms.len(),
            fast.model.terms.len(),
            slow.policy.terms.len(),
            slow.model.terms.len(),
            book.bytes,
            cpu() - begin,
            hex(&book.tip)
        )
        .unwrap();
        if checkpoint {
            log.flush().unwrap();
            println!("{tag} g{g} {:.2}s", cpu() - begin)
        }
    }
}
pub fn run(args: &[String]) {
    let dirs = Dirs {
        work: arg(args, "work", "work/consolidate".into()),
        out: arg(args, "out", "results/consolidate".into()),
    };
    fs::create_dir_all(&dirs.work).unwrap();
    fs::create_dir_all(&dirs.out).unwrap();
    let threads = arg(args, "threads", 8);

    for (flag, run) in [
        ("--screen", screen as fn(&Dirs, usize)),
        ("--matches", qualify::matches),
        ("--guided", qualify::guided),
        ("--repair", repair::run),
        ("--transfer", qualify::transfer),
        ("--repeat", qualify::repeat),
        ("--proofs", qualify::proofs),
    ] {
        if args.iter().any(|x| x == flag) {
            return run(&dirs, threads);
        }
    }
    let end = arg(args, "end", 100);
    let arms = arg(args, "arms", ARMS.join(","));
    let jobs: Vec<_> = arms
        .split(',')
        .flat_map(|a| {
            assert!(ARMS.contains(&a));
            (1..=3).map(move |seed| (seed, a))
        })
        .collect();
    par::map(&jobs, threads, |_, &(seed, arm)| {
        train(&dirs, seed, arm, end)
    });
}

fn screen(Dirs { work, out }: &Dirs, threads: usize) {
    let mut log = fs::File::create(format!("{out}/screen.txt")).unwrap();
    writeln!(log, "arm seed wins draws losses").unwrap();
    let mut winners = vec!["C2"];
    for group in [&ARMS[1..5], &ARMS[5..]] {
        let mut best = None;
        for &arm in group {
            let mut points = 0;
            for seed in 1..=3 {
                let m = crate::args::load_mind(&format!("{work}/{arm}-{seed}-100/100-slow.model"));
                let s = play_match(
                    &C4,
                    &direct(&m.policy),
                    &Player::rollout(100),
                    500,
                    4,
                    1_100_011,
                    threads,
                );
                writeln!(log, "{arm} {seed} {} {} {}", s.wins, s.draws, s.losses).unwrap();
                points += 2 * s.wins + s.draws;
            }
            if best.is_none_or(|(p, _)| points > p) {
                best = Some((points, arm))
            }
        }
        winners.push(best.unwrap().1)
    }
    fs::write(format!("{out}/extend.txt"), winners.join(",") + "\n").unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn one_block_spends_the_same_five_batches() {
        let schedule = |arm| {
            let mut waiting = 0;
            let mut used = vec![];
            for (i, drop) in [0, -1, 1, 0, 0].into_iter().enumerate() {
                waiting += 1;
                let n = duration(arm, i as u32 + 1, drop, waiting);
                waiting -= n;
                used.push(n);
            }
            assert_eq!(waiting, 0);
            used
        };
        assert_eq!(schedule("S3"), [1, 1, 1, 1, 1]);
        assert_eq!(schedule("S4"), [0, 0, 0, 0, 5]);
        assert_eq!(schedule("S5"), [0, 0, 3, 0, 2]);
        assert_eq!(schedule("S6"), [1, 1, 1, 1, 1]);
        assert_eq!(schedule("S7"), [0, 0, 2, 0, 3]);
    }

    #[test]
    fn a_returning_term_keeps_its_original_birth_and_decayed_influence() {
        let mut m = Mind {
            policy: knotrail_zero::policy::Policy::from_text("move-term 2.0 3 0,1,2\n").unwrap(),
            ..Mind::default()
        };
        let mut newer = m.clone();
        newer.policy.terms[0].born = 8;
        newer.model.bias = 1.;
        m.consolidate(&Mind::default(), 0.5);
        m.consolidate(&newer, 0.5);
        assert_eq!(m.policy.terms.len(), 1);
        assert_eq!(m.policy.terms[0].weight, 1.5);
        assert_eq!(m.policy.terms[0].born, 3);
        assert_eq!(m.model.bias, 0.5);
    }
}
