//! How much can the player do with no simulations at all?
use crate::args::{arg, opening_of};
use crate::generations::finished;
use crate::regression::FIXED_SEED;
use knotrail_zero::arena::{play_match, Player};
use knotrail_zero::exam::{answers, questions, Question, SOLVER_NODES};
use knotrail_zero::game::C4;
use knotrail_zero::tactics::{right_moves, tasks, Level, Set, Task};
use knotrail_zero::teach::compose::Composition;
use std::sync::Arc;

pub const LIMIT: u64 = 1_000_000;

pub struct Tests {
    pub threads: usize,
    pub pairs: usize,
    other: Player,
    pub solved: Vec<Question>,
    pub open: Vec<Task>,
}

impl Tests {
    pub fn new(args: &[String]) -> Self {
        let tests = Self::suite(args);
        let sims = arg(args, "opponent", 30u32);
        let each = arg(args, "each", 300usize);
        println!("# No search. Opponent uses {sims} playouts. {} solved positions. {each} open tasks per level.",tests.solved.len());
        println!("# run generation player points wins draws losses kept win block double prevent prepare force");
        tests
    }
    pub fn suite(args: &[String]) -> Self {
        let threads = arg(args, "threads", 8);
        let pairs = arg(args, "match-pairs", 500);
        let sims = arg(args, "opponent", 30);
        let each = arg(args, "each", 300);
        assert!(pairs > 0 && sims > 0 && each > 0);
        let (mut solved, _) = questions(&C4, arg(args, "positions", 2000), SOLVER_NODES, threads);
        solved.retain(|q| q.is_open());
        assert!(!solved.is_empty());
        let open = tasks(&C4, Set::Open, each, LIMIT, threads);
        for level in Level::ALL {
            assert_eq!(open.iter().filter(|t| t.level == level).count(), each);
        }
        Self {
            threads,
            pairs,
            other: Player::rollout(sims),
            solved,
            open,
        }
    }

    pub fn row(&self, name: &str, player: &Player) {
        let score = play_match(
            &C4,
            player,
            &self.other,
            self.pairs,
            opening_of(&C4),
            FIXED_SEED,
            self.threads,
        );
        let kept = answers(&C4, player, &self.solved, self.threads)
            .into_iter()
            .filter(|&b| b)
            .count();
        let right = right_moves(&C4, player, &self.open, LIMIT, self.threads);
        let counts = Level::ALL.map(|l| {
            self.open
                .iter()
                .zip(&right)
                .filter(|(t, b)| t.level == l && **b)
                .count()
                .to_string()
        });
        println!(
            "{name} {:.4} {} {} {} {kept} {}",
            score.points(),
            score.wins,
            score.draws,
            score.losses,
            counts.join(" ")
        );
    }
}

pub fn direct(args: &[String]) {
    let files: String = arg(args, "files", String::new());
    assert!(!files.is_empty(), "give --files A.knotrail,B.knotrail");
    let tests = Tests::new(args);
    tests.row("control 0 random", &Player::Random);
    for file in files.split(',') {
        if file.ends_with(".policy") {
            let p = crate::args::load_policy(file);
            assert!(!p.terms.is_empty(), "no learned policy");
            tests.row(
                &format!("{file} - policy"),
                &Player::Direct(Arc::new(p.compile(&C4))),
            );
            continue;
        }
        if file.ends_with(".composition") {
            let text = std::fs::read_to_string(file).expect("saved composition");
            let model = Composition::from_text(&text).expect("move terms and links");
            tests.row(
                &format!("{file} - removed"),
                &Player::Direct(Arc::new(model.base.compile(&C4))),
            );
            tests.row(
                &format!("{file} - composed"),
                &Player::Composed(Arc::new(model)),
            );
            continue;
        }
        let all = finished(file).unwrap_or_else(|e| panic!("{file}: {e}"));
        for (g, mind) in all {
            if !mind.policy.terms.is_empty() {
                tests.row(
                    &format!("{file} {g} policy"),
                    &Player::Direct(Arc::new(mind.policy.compile(&C4))),
                );
            }
            if !mind.model.terms.is_empty() {
                tests.row(
                    &format!("{file} {g} value"),
                    &Player::Greedy(Arc::new(mind.model.compile(&C4))),
                );
            }
        }
    }
}

/// The same openings and random streams at every conventional search budget.
pub fn ladder(args: &[String]) {
    let files: String = arg(args, "files", String::new());
    let generation = arg(args, "generation", 15);
    let pairs = arg(args, "match-pairs", 500);
    let threads = arg(args, "threads", 8);
    let seed = arg(args, "match-seed", FIXED_SEED);
    let budgets: String = arg(args, "budgets", "30,50,100,300,1000".into());
    let budgets: Vec<u32> = budgets
        .split(',')
        .map(|v| v.parse().expect("simulation budget"))
        .collect();
    assert!(pairs > 0 && budgets.iter().all(|&b| b > 0));
    println!("# Direct policy. Fixed four-ply openings, both colours.");
    println!("# run generation simulations points wins draws losses direct_us search_us");
    for file in files.split(',') {
        let (p, checkpoint) = if file.ends_with(".policy") {
            (crate::args::load_policy(file), "-".to_owned())
        } else {
            let mut all = finished(file).unwrap_or_else(|e| panic!("{file}: {e}"));
            (
                all.remove(&generation).expect("finished generation").policy,
                generation.to_string(),
            )
        };
        assert!(!p.terms.is_empty(), "no learned policy");
        let direct = Player::Direct(Arc::new(p.compile(&C4)));
        for &sims in &budgets {
            let score = play_match(
                &C4,
                &direct,
                &Player::rollout(sims),
                pairs,
                opening_of(&C4),
                seed,
                threads,
            );
            println!(
                "{file} {checkpoint} {sims} {:.4} {} {} {} {:.3} {:.3}",
                score.points(),
                score.wins,
                score.draws,
                score.losses,
                score.ms_per_move(0) * 1000.,
                score.ms_per_move(1) * 1000.
            );
        }
    }
}
