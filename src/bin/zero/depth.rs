//! Compare the move vocabulary at a fixed checkpoint, outside qualification.
//! Each trial starts afresh from a stored policy and the games it would play.
use crate::args::{arg, opening_of};
use crate::direct::Tests;
use crate::learning::cycle_of;
use crate::regression::FIXED_SEED;
use knotrail_zero::arena::{play_match, Player};
use knotrail_zero::cycle::lessons;
use knotrail_zero::game::C4;
use knotrail_zero::teach::{compose::trial, judge, Cfg};
use std::path::Path;
use std::sync::Arc;

pub fn depth(args: &[String]) {
    let file: String = arg(args, "file", String::new());
    assert!(
        Path::new(&file).is_file(),
        "give --file of a finished loop and its setup"
    );
    let mut cycle = cycle_of(args);
    let s = cycle.setup.clone();
    assert_eq!(s.game, C4);
    let steps: String = arg(args, "generations", "10,15".into());
    let save: String = arg(args, "save", String::new());
    if !save.is_empty() {
        std::fs::create_dir_all(&save).expect("output directory");
    }
    let all = cycle.generations().expect("generations");
    let cfg = Cfg {
        grow: arg(args, "links", 32),
        ..s.policy.expect("use --policy")
    };
    let tests = Tests::new(args);
    for g in steps
        .split(',')
        .map(|v| v.parse::<u32>().expect("generation"))
    {
        let policy = &all.get(&g).expect("finished generation").policy;
        assert!(!policy.terms.is_empty(), "no policy at generation {g}");
        let samples = cycle.experience(g).expect("self-play");
        let train = lessons(&C4, samples, false);
        let hold = lessons(&C4, samples, true);
        let seed = s.seed_at(g) * 1000 + g as u64;
        let t = trial(&C4, policy, &train, &cfg, g + 1, seed);
        let name = format!("{} {g}", s.seed);
        println!(
            "# {name} lessons {} held-out {} terms {} additions {}",
            train.len(),
            hold.len(),
            policy.terms.len(),
            t.composed.links.len()
        );
        let direct = |p: &knotrail_zero::policy::Policy| Player::Direct(Arc::new(p.compile(&C4)));
        for (label, p) in [
            ("stored", policy),
            ("refit", &t.refit),
            ("flat", &t.flat),
            ("removed", &t.composed.base),
        ] {
            let loss = judge(&C4, p, &hold, s.threads).0;
            println!("# {name} {label} held-out KL {loss:.6}");
            tests.row(&format!("{name} {label}"), &direct(p));
        }
        let loss = t.composed.loss(&C4, &hold, s.threads);
        println!("# {name} composed held-out KL {loss:.6}");
        if !save.is_empty() {
            let path = Path::new(&save).join(format!("seed-{}-gen-{g}.composition", s.seed));
            std::fs::write(path, t.composed.to_text()).expect("save the learned links");
        }
        let composed = Player::Composed(Arc::new(t.composed));
        tests.row(&format!("{name} composed"), &composed);
        for (label, p) in [("flat", &t.flat), ("refit", &t.refit)] {
            let score = play_match(
                &C4,
                &composed,
                &direct(p),
                tests.pairs,
                opening_of(&C4),
                FIXED_SEED,
                tests.threads,
            );
            println!(
                "# {name} composed vs {label} W/D/L {}/{}/{} points {:.4}",
                score.wins,
                score.draws,
                score.losses,
                score.points()
            );
        }
    }
}
