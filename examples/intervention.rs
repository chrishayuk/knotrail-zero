//! Frozen championship case 100. Vary the two search inputs at root and below it independently.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    model::Model,
    policy::{softmax, Policy},
    rng::Rng,
    solve::Solver,
};

fn main() {
    let data = include_str!("../results/tournament/endgames.txt");
    let seq = data
        .lines()
        .nth(100)
        .unwrap()
        .split_whitespace()
        .next()
        .unwrap();
    let x = seq.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'1'));
    let losing = C4.play(&x, 5);
    let mut exact = Solver::new(C4, u64::MAX);
    let m = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let priors = [Policy::default().compile(&C4), m.policy.compile(&C4)];
    let values = [Model::default().compile(&C4), m.model.compile(&C4)];
    println!("rootP rootV deepP deepV budget best path column truth prior initial visits mean");
    for mask in 0..16usize {
        let [rp, rv, p, v] = [8, 4, 2, 1].map(|b| usize::from(mask & b != 0));
        let cfg = Config::new(10000);
        let mut first = Search::new(
            C4,
            x,
            Leaf::Ordered(&values[rv], &priors[rp]),
            cfg,
            Rng::new(0),
        );
        first.simulate();
        let mut start = first.dump();
        // Normally the search only installs priors on the second visit.
        let moves = &mut start.nodes[0].edges;
        let mut probs: Vec<_> = moves
            .iter()
            .map(|e| priors[rp].raw(&x, C4.landing(&x, e.mv)))
            .collect();
        softmax(&mut probs);
        for (edge, prob) in moves.iter_mut().zip(probs) {
            edge.prior = prob
        }
        let mut tree = Search::restore(C4, Leaf::Ordered(&values[v], &priors[p]), cfg, &start);
        for n in 2..=10000 {
            tree.simulate();
            if !matches!(n, 100 | 1000 | 10000) {
                continue;
            }
            let best = tree.best().0 + 1;
            if mask == 15 {
                assert_eq!(best, 6)
            }
            if n == 100 && matches!(mask, 5 | 10) {
                assert_eq!(best, 1)
            }
            let dump = tree.dump();
            for (path, s) in [("root", x), ("6", losing)] {
                let Some(node) = dump
                    .nodes
                    .iter()
                    .find(|a| (a.mine, a.theirs) == (s.mine, s.theirs))
                else {
                    continue;
                };
                for e in &node.edges {
                    let truth = -exact.solve(&C4.play(&s, e.mv)).unwrap();
                    let q = if e.n > 0 { e.w / e.n as f64 } else { e.q0 };
                    println!(
                        "{rp} {rv} {p} {v} {n} {best} {path} {} {truth} {:.8} {:.8} {} {q:.8}",
                        e.mv + 1,
                        e.prior,
                        e.q0,
                        e.n
                    );
                }
            }
        }
    }
}
