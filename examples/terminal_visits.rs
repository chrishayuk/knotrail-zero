//! Replay a recorded simulation count offline, keeping the timed search unchanged.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    rng::Rng,
};
use std::io::{self, BufRead};

fn main() {
    let m = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = m.policy.compile(&C4);
    let v = m.model.compile(&C4);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (n, seq) = line.split_once(' ').unwrap();
        let x = seq.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let cfg = Config::new(u32::MAX);
        assert!(!cfg.prove);
        let mut tree = Search::new(C4, x, Leaf::Ordered(&v, &p), cfg, Rng::new(0));
        for _ in 0..n.parse::<u64>().unwrap() {
            tree.simulate();
        }
        // A node is created only when reached. Every nonterminal node expands
        // once, and terminal nodes never receive outgoing edges.
        let dump = tree.dump();
        let mut hits = 0u64;
        let mut terminals = 0;
        for node in &dump.nodes {
            assert!(node.n > 0);
            if node.edges.is_empty() {
                hits += u64::from(node.n);
                terminals += 1;
            }
        }
        assert_eq!(hits + tree.nodes() as u64 - terminals, tree.sims);
        println!("{} {hits} {terminals} {}", tree.best().0, tree.evals);
    }
}
