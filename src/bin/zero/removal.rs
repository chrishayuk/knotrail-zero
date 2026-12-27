//! ZERO-003: what single terms do, and what happens without them.
use crate::args::*;
use crate::learning::*;
use crate::truth::against_truth;
use knotrail_zero::arena::{play_match, Kind, Player};
use knotrail_zero::game::{State, TTT};
use knotrail_zero::learn::{self, Cfg};
use knotrail_zero::par;
use knotrail_zero::solve::solve_all;
use std::sync::Arc;

pub fn show(args: &[String]) {
    let model = load(&args[0]);
    println!("bias {:.4}, {} terms", model.bias, model.terms.len());
    let mut terms: Vec<_> = model.terms.iter().collect();
    terms.sort_by(|a, b| b.weight.abs().total_cmp(&a.weight.abs()));
    for t in terms {
        println!(
            "{:+.4}  gen {}  {:<12} {}",
            t.weight,
            t.born,
            t.template.picture(),
            t.template.show()
        );
    }
}
/// Remove one discovery at a time, measure, and put it back.
pub fn ablate(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 50);
    let sims = arg(args, "sims", 300);
    let top = arg(args, "top", 6);
    let opening = if game == TTT { 2 } else { 4 };
    let model = load(&arg(args, "model", String::new()));
    let data = held_out(&arg(args, "data", String::new()));
    let base = learn::loss(&game, &model, &data, threads);
    println!(
        "held-out positions {}, error of the whole model {base:.5}, {} terms",
        data.len(),
        model.terms.len()
    );
    let mut rows: Vec<(f64, usize)> = (0..model.terms.len())
        .map(|k| {
            let mut m = model.clone();
            m.terms.remove(k);
            (learn::loss(&game, &m, &data, threads) - base, k)
        })
        .collect();
    rows.sort_by(|a, b| b.0.total_cmp(&a.0));
    let harmful = rows.iter().filter(|r| r.0 < 0.0).count();
    println!(
        "removing one term raises the error for {} terms and lowers it for {harmful}",
        rows.len() - harmful
    );
    let whole = Arc::new(model.compile(&game));
    let all = if game == TTT {
        Some(solve_all(&game))
    } else {
        None
    };
    if let Some(all) = &all {
        let (no_search, sign, with, _) = against_truth(&game, all, &model, 50, threads);
        println!("whole model against the solution: no search {no_search:.4}, value class {sign:.4}, with 50 simulations {with:.4}");
    }
    println!("| removed | weight | generation | error rises by | points against the whole model, {sims} simulations each | no search, against the solution |");
    println!("|---|---:|---:|---:|---:|---:|");
    let picks: Vec<(f64, usize)> = rows
        .iter()
        .take(top)
        .chain(rows.iter().rev().take(2))
        .copied()
        .collect();
    for (delta, k) in picks {
        let mut m = model.clone();
        let term = m.terms.remove(k);
        let cut = Arc::new(m.compile(&game));
        let s = play_match(
            &game,
            &Player::learned(sims, Kind::Lookahead, &cut),
            &Player::learned(sims, Kind::Lookahead, &whole),
            pairs,
            opening,
            500 + k as u64,
            threads,
        );
        let truth = all
            .as_ref()
            .map(|all| format!("{:.4}", against_truth(&game, all, &m, 50, 1).0))
            .unwrap_or("-".into());
        println!(
            "| `{}` | {:+.4} | {} | {delta:+.5} | {} | {truth} |",
            term.template.picture(),
            term.weight,
            term.born,
            s.show()
        );
    }
    // Everything that one generation added.
    println!();
    println!("| removed | terms | error rises by | points against the whole model |");
    println!("|---|---:|---:|---:|");
    let mut born: Vec<u32> = model.terms.iter().map(|t| t.born).collect();
    born.sort();
    born.dedup();
    for g in born {
        let mut m = model.clone();
        m.terms.retain(|t| t.born != g);
        let cut = Arc::new(m.compile(&game));
        let s = play_match(
            &game,
            &Player::learned(sims, Kind::Lookahead, &cut),
            &Player::learned(sims, Kind::Lookahead, &whole),
            pairs,
            opening,
            900 + g as u64,
            threads,
        );
        println!(
            "| all of generation {g} | {} | {:+.5} | {} |",
            model.terms.len() - m.terms.len(),
            learn::loss(&game, &m, &data, threads) - base,
            s.show()
        );
    }
}
/// A cheaper graph in place of the learned one: remove the terms that are
/// missed least, fit again, and qualify the result against the whole model by
/// held-out error and by play.
pub fn compress(args: &[String]) {
    let game = game_of(args);
    let threads = arg(args, "threads", 8);
    let pairs = arg(args, "pairs", 100);
    let sims = arg(args, "sims", 300);
    let allow: f64 = arg(args, "allow", 0.01);
    let opening = if game == TTT { 2 } else { 4 };
    let whole = load(&arg(args, "model", String::new()));
    let data = held_out(&arg(args, "data", String::new()));
    // One half chooses and fits, the other half judges.
    let a: Vec<(State, f64)> = data.iter().step_by(2).copied().collect();
    let b: Vec<(State, f64)> = data.iter().skip(1).step_by(2).copied().collect();
    let cfg = Cfg {
        passes: 4,
        rate: 0.003,
        ..Cfg::new(threads)
    };
    let base = learn::loss(&game, &whole, &b, threads);
    println!("whole model: {} terms, {} tests per evaluation, error on the judging half {base:.5}, allowed to rise by {allow}", whole.terms.len(), whole.compile(&game).tests());
    let mut current = whole.clone();
    let mut kept = whole.clone();
    loop {
        if current.terms.len() <= 1 {
            break;
        }
        let here = learn::loss(&game, &current, &a, threads);
        let options: Vec<usize> = (0..current.terms.len()).collect();
        let costs = par::map(&options, threads, |_, &k| {
            let mut m = current.clone();
            let tests = m.terms[k].template.placements(&game).len() as f64;
            m.terms.remove(k);
            // Error added for each placement test saved.
            (learn::loss(&game, &m, &a, 1) - here) / tests
        });
        let k = (0..costs.len())
            .min_by(|x, y| costs[*x].total_cmp(&costs[*y]))
            .unwrap();
        current.terms.remove(k);
        let seed = current.terms.len() as u64;
        learn::fit(&game, &mut current, &a, &cfg, seed);
        let judged = learn::loss(&game, &current, &b, threads);
        if judged <= base * (1.0 + allow) {
            kept = current.clone();
        }
        if judged > base * (1.0 + 4.0 * allow) {
            break;
        }
    }
    let (full, small) = (
        Arc::new(whole.compile(&game)),
        Arc::new(kept.compile(&game)),
    );
    println!(
        "smaller model: {} terms, {} tests per evaluation, error on the judging half {:.5}",
        kept.terms.len(),
        small.tests(),
        learn::loss(&game, &kept, &b, threads)
    );
    let s = play_match(
        &game,
        &Player::learned(sims, Kind::Lookahead, &small),
        &Player::learned(sims, Kind::Lookahead, &full),
        pairs,
        opening,
        4141,
        threads,
    );
    println!(
        "smaller against whole, {sims} simulations each: {} | ms per move {:.3} against {:.3}",
        s.show(),
        s.ms_per_move(0),
        s.ms_per_move(1)
    );
    let r = play_match(
        &game,
        &Player::learned(sims, Kind::Lookahead, &small),
        &Player::rollout(sims * 10),
        pairs,
        opening,
        4142,
        threads,
    );
    let w = play_match(
        &game,
        &Player::learned(sims, Kind::Lookahead, &full),
        &Player::rollout(sims * 10),
        pairs,
        opening,
        4142,
        threads,
    );
    println!("against playouts with {} simulations: smaller {} at {:.3} ms, whole {} at {:.3} ms, playouts {:.3} ms", sims * 10, r.show(), r.ms_per_move(0), w.show(), w.ms_per_move(0), r.ms_per_move(1));
    let out: String = arg(args, "out", String::new());
    if !out.is_empty() {
        std::fs::write(&out, kept.to_text()).unwrap();
    }
}
