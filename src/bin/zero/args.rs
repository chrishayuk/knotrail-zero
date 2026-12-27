//! Command line arguments and the files they name.
use knotrail_zero::game::{Game, TTT};
use knotrail_zero::knot::BRANCH;
use knotrail_zero::mind::Mind;
use knotrail_zero::model::Model;
use knotrail_zero::policy::Policy;

pub fn arg<T: std::str::FromStr>(args: &[String], name: &str, default: T) -> T {
    let key = format!("--{name}");
    args.iter()
        .position(|a| *a == key)
        .and_then(|i| args.get(i + 1))
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}
pub fn load_mind(path: &str) -> Mind {
    Mind::from_text(&std::fs::read_to_string(path).expect("a model file")).expect("a model")
}
/// The evaluation of a file, without its policy.
pub fn load(path: &str) -> Model {
    load_mind(path).model
}
pub fn load_policy(path: &str) -> Policy {
    load_mind(path).policy
}
/// The mind of --model, with the policy of --policy if that is given.
pub fn mind_of(args: &[String]) -> Mind {
    let mut mind = load_mind(&arg(args, "model", String::new()));
    let policy: String = arg(args, "policy", String::new());
    if !policy.is_empty() {
        mind.policy = load_policy(&policy);
    }
    mind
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
/// The line of history to work on: main, if --line does not name another.
pub fn line_of(args: &[String]) -> String {
    arg(args, "line", BRANCH.to_string())
}
