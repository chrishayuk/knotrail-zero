//! One policy-only consolidation from fresh self-play. No opponent or solver labels.
use knotrail_zero::{
    cycle::Cycle,
    game::C4,
    mcts::{Config, Leaf, Noise, Search},
    mind::Mind,
    rng::Rng,
    setup::Setup,
    teach::{self, Lesson},
};
use std::{collections::HashSet, fs, io::Write, path::Path};
fn main() {
    let dir = Path::new("work/crossover");
    let seed: u64 = std::env::args().nth(1).unwrap().parse().unwrap();
    let mut s = Setup::usual(C4, seed, 1).with_policy();
    s.games = 32;
    s.sims = 16;
    s.warm = 10;
    s.wander = 0.;
    s.variant.noise = Some(Noise {
        share: 0.25,
        alpha: 1.4,
    });
    s.variant.ungated = true;
    let mut c = Cycle::open(&dir.join(format!("refit-{seed}.knotrail")), s).unwrap();
    let base = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = base.policy.compile(&C4);
    let v = base.model.compile(&C4);
    let mut seen = HashSet::new();
    let mut all = vec![];
    let mut disputed = vec![];
    let mut short = vec![];
    let mut file = fs::File::create(dir.join(format!("teacher-{seed}.txt"))).unwrap();
    for g in (29..32).rev() {
        for ex in c.experience(g).unwrap() {
            let x = ex.s;
            if !(9..=13).contains(&C4.ply(&x)) || !seen.insert(x) {
                continue;
            }
            let mut tree =
                Search::new(C4, x, Leaf::Ordered(&v, &p), Config::new(1000), Rng::new(0));
            let lesson = |t: &Search| Lesson {
                s: x,
                share: t
                    .moves()
                    .iter()
                    .map(|(_, n, _)| *n as f64 / (t.sims - 1) as f64)
                    .collect(),
            };
            for _ in 0..100 {
                tree.simulate()
            }
            let initial = tree.best().0;
            let low = lesson(&tree);
            for _ in 100..1000 {
                tree.simulate()
            }
            let high = lesson(&tree);
            let final_move = tree.best().0;
            writeln!(file, "{} {} {initial} {final_move}", x.mine, x.theirs).unwrap();
            if initial != final_move {
                short.push(low);
                disputed.push(high.clone());
            }
            all.push(high);
        }
    }
    let mut rng = Rng::new(seed);
    for i in (1..all.len()).rev() {
        all.swap(i, rng.below(i + 1));
    }
    println!("{seed} {} {}", all.len(), disputed.len());
    assert!(!disputed.is_empty());
    all.truncate(disputed.len());
    for (name, examples) in [("targeted", disputed), ("shallow", short), ("uniform", all)] {
        let mut m = base.clone();
        teach::fit(
            &C4,
            &mut m.policy,
            &examples,
            &c.setup.policy.unwrap(),
            seed,
        );
        fs::write(dir.join(format!("{name}-{seed}.model")), m.to_text()).unwrap()
    }
}
