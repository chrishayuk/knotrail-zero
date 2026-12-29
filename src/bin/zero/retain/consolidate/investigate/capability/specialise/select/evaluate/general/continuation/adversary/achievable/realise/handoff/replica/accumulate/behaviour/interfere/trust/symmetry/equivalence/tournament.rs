//! Frozen tournament. No training or solver access in the Zero player.
use super::*;
mod examination;
mod field;
mod opponent;
use knotrail_zero::{
    cycle::Cycle, knot::Evaluator, mind::Mind, setup::Setup, starts::Kind as Starts,
};
fn export(d: &Dirs, threads: usize) {
    for (folder, window) in [("long", 6), ("control", 3)] {
        for seed in 101..=103 {
            let mut s = Setup::usual(C4, seed, threads).with_policy();
            s.games = 100;
            s.sims = 100;
            s.pairs = 25;
            s.value.rounds = 1;
            s.policy.as_mut().unwrap().rounds = 1;
            s.variant.starts = Some((Starts::Mixed, 0.5));
            s.variant.window = window;
            let file = format!("{}/{folder}-{seed}.sqlite", d.work);
            let book = Evaluator::open(std::path::Path::new(&file)).unwrap();
            let c = Cycle::with(book, s).unwrap();
            assert_eq!(c.at.generation, 100);
            let all = c.generations().unwrap();
            let mut slow = all[&25].clone();
            for g in 26..=100 {
                slow.consolidate(&all[&g], 0.02)
            }
            let result = format!("{}/players/ema-{window}-{seed}.model", d.out);
            fs::write(&result, slow.to_text()).unwrap();
            assert_eq!(slow, crate::args::load_mind(&result));
            println!(
                "{window} {seed} {} {}",
                slow.model.terms.len(),
                slow.policy.terms.len()
            );
        }
    }
}
pub(super) fn run(d: &Dirs, threads: usize, stage: &str, _args: &[String]) {
    match stage {
        s if s.starts_with("champ-") => field::championship::run(d, threads, &s[6..]),
        "screen" | "ladder" => field::play(d, threads, stage == "screen"),
        "league" => field::league(d, threads),
        "confirm" | "remaining" => field::confirm(d, threads, stage),
        "rivals" => examination::rivals(d, threads),
        "solve" => examination::solve(d, threads),
        "export" => export(d, threads),
        _ => panic!("unknown tournament stage"),
    }
}
