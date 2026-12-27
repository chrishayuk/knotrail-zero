//! A model installed in Knotrail, and the positions that are asked.
use crate::least::Least;
use knotrail_zero::game::{Game, State, C4};
use knotrail_zero::knot::Evaluator;
use knotrail_zero::model::{Compiled, Model};
use knotrail_zero::rng::Rng;
use std::path::PathBuf;

/// The positions of random games, and whether each begins a game.
pub fn games(game: &Game, n: usize) -> Vec<(State, bool)> {
    let mut rng = Rng::new(31);
    let mut out = vec![];
    for _ in 0..n {
        let mut s = game.start();
        let mut first = true;
        while game.outcome(&s).is_none() {
            out.push((s, first));
            first = false;
            let moves = game.moves(&s);
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    out
}
/// The same board seen by the first player whoever is to move, so that a move
/// changes one cell.
pub fn fixed(game: &Game, s: &State) -> State {
    match game.ply(s) % 2 {
        0 => *s,
        _ => State {
            mine: s.theirs,
            theirs: s.mine,
        },
    }
}
pub struct Setup {
    pub game: Game,
    pub e: Evaluator,
    pub compiled: Compiled,
    pub least: Least,
    pub dir: PathBuf,
}
pub fn setup(path: &str) -> Setup {
    let game = C4;
    let model =
        Model::from_text(&std::fs::read_to_string(path).expect("a model")).expect("a model");
    let dir = std::env::temp_dir().join(format!("zero-perf-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let mut e = Evaluator::create(&dir.join("e.knot"), &game).unwrap();
    e.install(&model, "perf").unwrap();
    let (nodes, uses) = e.counts(e.tip).unwrap();
    println!("graph: {nodes} occurrences, {uses} uses");
    Setup {
        game,
        compiled: model.compile(&game),
        least: Least::new(&game, &model),
        e,
        dir,
    }
}
