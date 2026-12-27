//! Command line arguments and the files they name.
use knotrail_zero::game::{Game, TTT};
use knotrail_zero::model::Model;

pub fn arg<T: std::str::FromStr>(args: &[String], name: &str, default: T) -> T {
    let key = format!("--{name}");
    args.iter()
        .position(|a| *a == key)
        .and_then(|i| args.get(i + 1))
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}
pub fn load(path: &str) -> Model {
    Model::from_text(&std::fs::read_to_string(path).expect("a model file")).expect("a model")
}
/// Random moves at the start of a game in a match, so that no two are alike.
pub fn opening_of(game: &Game) -> usize {
    if *game == TTT {
        2
    } else {
        4
    }
}
pub fn game_of(args: &[String]) -> Game {
    Game::by_name(&arg(args, "game", "tic-tac-toe".to_string())).expect("a game")
}
