//! Fresh self-play families for assessment only. No targets enter growth.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    par,
    rng::Rng,
};

fn main() {
    let teacher = Mind::from_text(include_str!("../results/championship/guided.model")).unwrap();
    let p = teacher.policy.compile(&C4);
    let v = teacher.model.compile(&C4);
    let starts = std::fs::read_to_string("results/structure/families.txt").unwrap();
    let jobs: Vec<_> = starts
        .lines()
        .enumerate()
        .flat_map(|(i, s)| ["random", "rollout", "guided"].map(|family| (i, s, family)))
        .collect();
    for game in par::map(&jobs, 6, |_, &(i, s, family)| {
        let mut rng = Rng::of(302012, 1, i as u64);
        let mut line = s.to_string();
        let mut state = line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let mut record = String::new();
        while C4.outcome(&state).is_none() {
            let mut t = Search::new(
                C4,
                state,
                Leaf::Ordered(&v, &p),
                Config::new(512),
                Rng::new(0),
            );
            t.run();
            let best = t.best().0;
            let actual = match family {
                "random" => {
                    let m = C4.moves(&state);
                    m.m[rng.below(m.n as usize)]
                }
                "rollout" => {
                    let mut r = Search::new(
                        C4,
                        state,
                        Leaf::Rollout,
                        Config::new(16),
                        Rng::new(rng.draw()),
                    );
                    r.run();
                    r.best().0
                }
                _ => best,
            };
            record.push_str(&format!("{family} {i} {line} {best} {actual}\n"));
            state = C4.play(&state, actual);
            line.push(char::from(b'0' + actual));
        }
        record
    }) {
        print!("{game}");
    }
}
