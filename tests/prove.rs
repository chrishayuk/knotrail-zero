//! A value that the search calls proved must be the true value.

use knotrail_zero::game::TTT;
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::rng::Rng;
use knotrail_zero::solve::solve_all;

#[test]
fn every_proved_value_of_tic_tac_toe_is_the_true_value() {
    let all = solve_all(&TTT);
    let mut roots = 0;
    let mut below = 0;
    for share in [true, false] {
        for (i, (s, v)) in all.iter().enumerate() {
            if TTT.outcome(s).is_some() || i % 3 != 0 {
                continue;
            }
            let cfg = Config {
                prove: true,
                share,
                ..Config::new(60)
            };
            let mut search = Search::new(TTT, *s, Leaf::Rollout, cfg, Rng::new(i as u64));
            search.run();
            if let Some(p) = search.root_proved() {
                assert_eq!(p, *v as f64, "root {s:?}");
                roots += 1;
            }
            for (t, p) in search.proved() {
                assert_eq!(p, all[&t] as f64, "below {s:?}: {t:?}");
                below += 1;
            }
        }
    }
    assert!(
        roots > 500 && below > 5000,
        "too few proved to mean anything: {roots} roots, {below} below"
    );
}
