//! Check a model in Knotrail against the compiled evaluator.
//!
//!     knot_check MODEL GAME [GAMES] [SEED]
//!
//! MODEL is a file in the format of Model::to_text and GAME is tic-tac-toe or
//! connect-four. The model is installed in a new repository in a temporary
//! directory, random games are replayed through a compute session and through
//! the compiled evaluator, and the figures are printed as lines of key: value.
use knotrail_zero::game::Game;
use knotrail_zero::knot::{Evaluator, Run};
use knotrail_zero::model::Model;
use knotrail_zero::rng::Rng;
use std::time::Instant;

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        return Err("usage: knot_check MODEL GAME [GAMES] [SEED]".into());
    }
    let text = std::fs::read_to_string(&args[1]).map_err(|e| format!("{}: {e}", args[1]))?;
    let model = Model::from_text(&text).ok_or("the model file does not parse")?;
    let game = Game::by_name(&args[2]).ok_or("the game is tic-tac-toe or connect-four")?;
    let games: usize = args
        .get(3)
        .map_or(Ok(200), |a| a.parse())
        .map_err(|_| "GAMES is a number")?;
    let seed: u64 = args
        .get(4)
        .map_or(Ok(1), |a| a.parse())
        .map_err(|_| "SEED is a number")?;

    let mut rng = Rng::new(seed);
    let mut positions = vec![];
    for _ in 0..games {
        let mut s = game.start();
        loop {
            positions.push(s);
            if game.outcome(&s).is_some() {
                break;
            }
            let moves = game.moves(&s);
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }

    let dir = std::env::temp_dir().join(format!("knot-check-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let file = dir.join("eval.knot");
    let started = Instant::now();
    let mut e = Evaluator::create(&file, &game)?;
    let tip = e.install(&model, "knot_check")?;
    let install = started.elapsed();
    let stored = e.model(tip)?;
    let read_back = stored.to_text() == model.to_text();
    let (occurrences, uses) = e.counts(tip)?;

    let compiled = model.compile(&game);
    let started = Instant::now();
    let mut sum = 0.0;
    let rounds = 100;
    for _ in 0..rounds {
        for s in &positions {
            sum += compiled.raw(s);
        }
    }
    let compiled_time = started.elapsed().as_secs_f64() / rounds as f64;
    std::hint::black_box(sum);

    let mut run = Run::new(&e, tip)?;
    let mut outputs = Vec::with_capacity(positions.len());
    let (mut first, mut most) = (None, 0);
    let started = Instant::now();
    for s in &positions {
        outputs.push(run.raw(&e, s)?);
        first.get_or_insert(run.last);
        most = most.max(run.last.ran);
    }
    let session_time = started.elapsed().as_secs_f64();

    // The same with provenance kept, on the first positions.
    let some = positions.len().min(500);
    let mut tracing = Run::tracing(&e, tip)?;
    let started = Instant::now();
    let mut unequal = 0;
    for (s, out) in positions[..some].iter().zip(&outputs) {
        unequal += (tracing.raw(&e, s)?.to_bits() != out.to_bits()) as usize;
    }
    let tracing_time = started.elapsed().as_secs_f64();

    for (s, out) in positions.iter().zip(&outputs) {
        let want = model.raw(&game, s).to_bits();
        if out.to_bits() != want || compiled.raw(s).to_bits() != want {
            unequal += 1;
        }
    }
    let mut size = 0;
    for entry in std::fs::read_dir(&dir).map_err(|e| e.to_string())? {
        size += entry
            .and_then(|f| f.metadata())
            .map_err(|e| e.to_string())?
            .len();
    }
    let main = std::fs::metadata(&file).map_err(|e| e.to_string())?.len();
    let n = positions.len() as f64;
    let first = first.unwrap_or_default();
    println!("game: {}", game.name);
    println!("terms: {}", model.terms.len());
    println!("placement tests: {}", compiled.tests());
    println!("games: {games}");
    println!("positions checked: {}", positions.len());
    println!(
        "bit for bit equal: {}",
        if unequal == 0 {
            "yes".to_string()
        } else {
            format!("no, {unequal} differ")
        }
    );
    println!(
        "model read back equal: {}",
        if read_back { "yes" } else { "no" }
    );
    println!("operations in the graph: {occurrences}");
    println!("uses in the graph: {uses}");
    println!("examined first position: {}", first.examined);
    println!("ran first position: {}", first.ran);
    println!(
        "mean examined per position: {:.1}",
        run.total.examined as f64 / n
    );
    println!("mean ran per position: {:.1}", run.total.ran as f64 / n);
    println!("most ran in one position: {most}");
    println!("install milliseconds: {:.1}", install.as_secs_f64() * 1e3);
    println!(
        "session microseconds per position: {:.1}",
        session_time * 1e6 / n
    );
    println!(
        "compiled microseconds per position: {:.4}",
        compiled_time * 1e6 / n
    );
    println!("with provenance, positions: {some}");
    println!(
        "with provenance, mean examined per position: {:.1}",
        tracing.total.examined as f64 / some as f64
    );
    println!(
        "with provenance, mean ran per position: {:.1}",
        tracing.total.ran as f64 / some as f64
    );
    println!(
        "with provenance, session microseconds per position: {:.1}",
        tracing_time * 1e6 / some as f64
    );
    println!("segment bytes published: {}", e.bytes);
    println!("repository file bytes: {main}");
    println!("repository bytes with log: {size}");
    drop(run);
    drop(tracing);
    drop(e);
    let _ = std::fs::remove_dir_all(&dir);
    if unequal > 0 || !read_back {
        return Err("the graph does not compute the model".into());
    }
    Ok(())
}
