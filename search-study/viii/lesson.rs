// Only frozen rollouts generate targets. Learner choices determine the next state.
fn main() {
    use std::io::{self, BufRead};
    let args: Vec<_> = std::env::args().collect();
    let panel = Panel::load(&args[1]);
    assert_eq!(panel.outputs.len(), 2);
    for line in io::stdin().lock().lines() {
        let v: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        for branch in 0..2 {
            let mut s = State {
                mine: v[0],
                theirs: v[1],
            };
            for j in 0..10 {
                if ENV.outcome(&s).is_some() {
                    break;
                }
                if ENV.moves(&s).as_slice() == [64] {
                    s = ENV.play(&s, 64)
                }
                let chosen = panel.choices(s)[branch];
                let mut tree = mcts::Search::new(
                    ENV,
                    s,
                    mcts::Leaf::Rollout,
                    mcts::Config::new(64),
                    Rng::of(813301, v[2], j),
                );
                tree.run();
                let mut visits = tree.moves();
                visits.sort_by_key(|row| row.0);
                assert!(visits.iter().map(|row| row.0).eq(ENV
                    .moves(&s)
                    .as_slice()
                    .iter()
                    .copied()));
                print!("{branch} {j} {chosen} {} {}", s.mine, s.theirs);
                for (m, n, _) in visits {
                    print!(" {m} {n}")
                }
                println!();
                s = ENV.play(&s, chosen);
            }
        }
        println!("end");
    }
}
