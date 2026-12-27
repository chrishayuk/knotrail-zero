//! A search and a history of models as Knotrail graphs.
use crate::args::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::gate::Verdict;
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::rng::Rng;

pub fn print_of(dump: &knotrail_zero::dump::SearchDump) -> u64 {
    let mut h = Rng(dump.rng ^ dump.sims);
    let mut add = |v: u64| {
        h.0 ^= v;
        h.draw();
    };
    for n in &dump.nodes {
        add(n.mine);
        add(n.theirs);
        add(n.path);
        add(n.n as u64);
        for e in &n.edges {
            add(e.mv as u64);
            add(e.n as u64);
            add(e.w.to_bits());
            add(e.q0.to_bits());
            add(e.prior.to_bits());
        }
    }
    h.draw()
}
/// A search that is stored in Knotrail, and taken up again by another process.
pub fn search(args: &[String], mode: &str) {
    use knotrail_zero::knot::{load_search, save_search};
    let game = game_of(args);
    let sims: u32 = arg(args, "sims", 20_000);
    let file: String = arg(args, "file", "work/search.knotrail".to_string());
    let path = std::path::Path::new(&file);
    let model_path: String = arg(args, "model", String::new());
    let model = if model_path.is_empty() {
        None
    } else {
        Some(load(&model_path).compile(&game))
    };
    let leaf = match &model {
        Some(m) => Leaf::Lookahead(m),
        None => Leaf::Rollout,
    };
    let cfg = Config::new(sims);
    let start = std::time::Instant::now();
    let mut s = match mode {
        "resume" => {
            let dump = load_search(path, "search").expect("a stored search");
            println!(
                "loaded: {} simulations, {} positions, {:.2} s",
                dump.sims,
                dump.nodes.len(),
                start.elapsed().as_secs_f64()
            );
            Search::restore(game, leaf, cfg, &dump)
        }
        _ => Search::new(
            game,
            game.start(),
            leaf,
            cfg,
            Rng::new(arg(args, "seed", 1)),
        ),
    };
    let before = s.sims;
    let at = std::time::Instant::now();
    s.run();
    println!(
        "searched: {} more simulations in {:.2} s",
        s.sims - before,
        at.elapsed().as_secs_f64()
    );
    let dump = s.dump();
    if mode != "whole" {
        let at = std::time::Instant::now();
        let commit = save_search(path, "search", &dump).expect("saved");
        println!(
            "saved: commit {} in {:.2} s, file {} bytes",
            &knotrail_zero::knot::hex(&commit)[..12],
            at.elapsed().as_secs_f64(),
            std::fs::metadata(&file).map(|m| m.len()).unwrap_or(0)
        );
        let back = load_search(path, "search").expect("read back");
        println!("read back equal: {}", back == dump);
    }
    println!(
        "simulations {} positions {} best move {:?} fingerprint {:016x}",
        dump.sims,
        dump.nodes.len(),
        s.best(),
        print_of(&dump)
    );
}
/// Look into the repository of a learning loop: its history, what was
/// rejected, and whether Knotrail's own run of the graph equals the compiled
/// player. Removing a term is tried on a copy, so the loop's file stays as
/// it is.
pub fn examine(args: &[String]) {
    use knotrail_zero::knot::{hex, Evaluator, Run};
    let file: String = arg(args, "file", String::new());
    let copy = std::env::temp_dir().join(format!("knotrail-zero-examine-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&copy);
    std::fs::create_dir_all(&copy).unwrap();
    let path = copy.join("copy.knotrail");
    let mut e = {
        let whole = Evaluator::open(std::path::Path::new(&file)).expect("a repository");
        drop(whole.repository.backup(&path).expect("a copy"));
        for (g, part, commit) in whole.refused(Verdict::Rejected).expect("branches") {
            let mind = whole.mind(commit).expect("a mind");
            println!(
                "rejected in generation {g}, part {part}: {}, {} terms, policy {} terms",
                &hex(&commit)[..12],
                mind.model.terms.len(),
                mind.policy.terms.len()
            );
        }
        Evaluator::open(&path).expect("the copy opened")
    };
    let game = e.game;
    let mind = e.mind(e.tip).expect("a mind");
    let back = mind.model;
    let (nodes, uses) = e.counts(e.tip).expect("counts");
    println!(
        "graph at the tip: {nodes} occurrences, {uses} uses; file {} bytes",
        std::fs::metadata(path).map(|m| m.len()).unwrap_or(0)
    );
    for r in e.history().expect("history") {
        println!("  {} {}", &hex(&r.commit)[..12], r.why);
    }
    // The graph, run by Knotrail, against the compiled evaluator.
    let compiled = back.compile(&game);
    let order = mind.policy.compile(&game);
    let (mut scores, mut equal) = (0u64, 0u64);
    let mut run = Run::new(&e, e.tip).expect("a session");
    let mut rng = Rng::new(31);
    let (mut same, mut positions) = (0u64, 0u64);
    let (mut t_graph, mut t_plain) = (0.0, 0.0);
    for _ in 0..arg(args, "games", 40) {
        let mut s = game.start();
        while game.outcome(&s).is_none() {
            let a = cpu();
            let v = run.raw(&e, &s).expect("a value");
            let b = cpu();
            let p = std::hint::black_box(compiled.raw(std::hint::black_box(&s)));
            let c = cpu();
            t_graph += b - a;
            t_plain += c - b;
            same += (v.to_bits() == p.to_bits()) as u64;
            positions += 1;
            let moves = game.moves(&s);
            if order.terms() > 0 {
                let given = run.moves(&e, &s).expect("scores");
                for (score, &m) in given.iter().zip(moves.as_slice()) {
                    scores += 1;
                    equal +=
                        (score.to_bits() == order.raw(&s, game.landing(&s, m)).to_bits()) as u64;
                }
            }
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    if order.terms() > 0 {
        println!("scores of moves by the policy, run by Knotrail: {equal} of {scores} equal the compiled policy bit for bit");
    }
    println!("run by Knotrail over {positions} positions of random games: {same} equal the compiled evaluator bit for bit");
    println!(
        "operations per position: examined {:.1}, ran {:.1}, of {nodes} occurrences",
        run.total.examined as f64 / positions as f64,
        run.total.ran as f64 / positions as f64
    );
    println!(
        "time per position: Knotrail session {:.1} us, compiled {:.2} us",
        1e6 * t_graph / positions as f64,
        1e6 * t_plain / positions as f64
    );
    // Remove the heaviest discovery, look, and put it back.
    if !back.terms.is_empty() {
        let k = (0..back.terms.len())
            .max_by(|a, b| {
                back.terms[*a]
                    .weight
                    .abs()
                    .total_cmp(&back.terms[*b].weight.abs())
            })
            .unwrap();
        let cut = e.ablate(k).expect("ablated");
        let without = e.model(e.tip).expect("a model");
        println!(
            "removed term {k} ({}): commit {}, {} terms",
            back.terms[k].template.picture(),
            &hex(&cut)[..12],
            without.terms.len()
        );
        let restored = e.revert(cut, "restore the removed term").expect("reverted");
        println!(
            "restored: commit {}, equal to the model before: {}",
            &hex(&restored)[..12],
            e.model(e.tip).expect("a model") == back
        );
    }
    let _ = std::fs::remove_dir_all(&copy);
}
