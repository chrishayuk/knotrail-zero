//! Shared inputs for the Connect Four studies.
use crate::args::arg;
use knotrail_zero::cycle::lessons;
use knotrail_zero::cycle::Cycle;
use knotrail_zero::game::C4;
use knotrail_zero::knot::Evaluator;
use knotrail_zero::setup::Setup;
use knotrail_zero::starts::Kind;
use knotrail_zero::teach::{compose::Composition, grow_fixed, Cfg};
use std::fs;
use std::path::Path;

pub fn pilot(root: &str, seed: u64, threads: usize) -> Cycle {
    let file = Path::new(root).join(format!("starts-{seed}-15-600/learning.knotrail"));
    assert!(file.is_file(), "missing {}", file.display());
    let mut s = Setup::usual(C4, seed, threads).with_policy();
    s.games = 600;
    s.sims = 300;
    s.variant.starts = Some((Kind::Mixed, 0.5));
    let book = Evaluator::open(&file).expect("open pilot");
    assert!(book.progress(book.tip).expect("progress").is_some());
    Cycle::with(book, s).expect("mixed pilot")
}

pub const ARMS: [(&str, Option<usize>); 7] = [
    ("flat", Some(0)),
    ("COMPOSE-001", Some(1)),
    ("COMPOSE-002", Some(2)),
    ("COMPOSE-003", Some(3)),
    ("COMPOSE-004", Some(4)),
    ("COMPOSE-005", Some(8)),
    ("COMPOSE-006", None),
];
pub const FIRST: u32 = 10;
pub const LAST: u32 = 15;
const ROUNDS: usize = 2;
const GROW: usize = 4;
const SAMPLES: usize = 4000;
pub const PER_STEP: usize = ROUNDS * GROW;

fn process_seconds() -> f64 {
    let mut now = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut now) },
        0
    );
    now.tv_sec as f64 + now.tv_nsec as f64 * 1e-9
}
pub fn output(args: &[String]) -> String {
    arg(args, "models", "work/recursive".to_owned())
}
pub fn file(out: &str, seed: u64, g: u32, arm: &str) -> String {
    format!("{out}/{seed}-{g}-{arm}.composition")
}

/// A replay study. All arms see exactly the same examples at each step.
/// No outcome of an arm is used to choose the next positions or to qualify it.
pub fn train(args: &[String]) {
    let root = arg(args, "root", "work/experiments".to_string());
    let out = output(args);
    fs::create_dir_all(&out).expect("model directory");
    let threads = arg(args, "threads", 8);
    println!("# initial policy = mixed 10. {SAMPLES} lessons, {ROUNDS} rounds of {GROW} weights per generation. Four passes per round.");
    println!("# seed generation arm weights max_depth train_cpu_s hold_positions hold_KL");
    for seed in 1..=3 {
        let mut cycle = pilot(&root, seed, threads);
        let cfg = Cfg {
            grow: GROW,
            ..cycle.setup.policy.unwrap()
        };
        let initial = Composition {
            base: cycle.generations().unwrap()[&FIRST].policy.clone(),
            links: vec![],
        };
        let base = initial.base.terms.len();
        assert!(base > 0);
        fs::write(file(&out, seed, FIRST, "start"), initial.to_text()).unwrap();
        let mut arms = vec![initial; ARMS.len()];
        for g in FIRST + 1..=LAST {
            let samples = cycle.experience(g - 1).expect("pilot games");
            let train = lessons(&C4, samples, false);
            let train = &train[..SAMPLES];
            let hold = lessons(&C4, samples, true);
            for ((name, cap), model) in ARMS.iter().zip(&mut arms) {
                let start = process_seconds();
                for r in 0..ROUNDS {
                    let rng = seed * 1000 + g as u64 * 10 + r as u64;
                    if *cap == Some(0) {
                        grow_fixed(&C4, &mut model.base, train, &cfg, g, rng);
                    } else {
                        model.grow(&C4, train, &cfg, *cap, rng);
                    }
                }
                let seconds = process_seconds() - start;
                let depths = model.depths();
                assert_eq!(depths.len(), base + PER_STEP * (g - FIRST) as usize);
                let loss = model.loss(&C4, &hold, threads);
                let text = model.to_text();
                assert_eq!(Composition::from_text(&text).as_ref(), Some(&*model));
                fs::write(file(&out, seed, g, name), text).unwrap();
                println!(
                    "{seed} {g} {name} {} {} {seconds:.5} {} {loss:.6}",
                    depths.len(),
                    depths.iter().max().unwrap(),
                    hold.len()
                );
            }
        }
    }
}
