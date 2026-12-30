// A separate assessment adapter. No solver or benchmark positions.
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    mind::Mind,
    rng::Rng,
};
use zero_iii::{Engine, Role};
fn main() {
    let mut e = Engine::new(Role::Direct);
    let heads = ["direct", "guided", "champion"].map(|name| {
        let text = std::fs::read_to_string(format!("results/championship/{name}.model")).unwrap();
        Mind::from_text(&text).unwrap().policy.compile(&C4)
    });
    let seed = std::env::args().nth(1).unwrap().parse::<u64>().unwrap();
    for game in 0..192 {
        let mut s = C4.start();
        let mut rng = Rng::of(seed, game, 0);
        while C4.outcome(&s).is_none() {
            let t = C4.ply(&s);
            let mut u = Search::new(
                C4,
                s,
                Leaf::Rollout,
                Config::new(512),
                Rng::of(seed + 100, game, t.into()),
            );
            u.run();
            let visits = u.moves();
            let a = if t < 10 || rng.unit() < 0.05 {
                let mut draw = rng.below(511);
                visits
                    .iter()
                    .find(|v| {
                        if draw < v.1 as usize {
                            true
                        } else {
                            draw -= v.1 as usize;
                            false
                        }
                    })
                    .unwrap()
                    .0
            } else {
                u.best().0
            };
            let z = e.scores(&s, true);
            let early = e.scores(&s, false);
            let floor = z
                .iter()
                .filter(|x| x.is_finite())
                .copied()
                .reduce(f32::min)
                .unwrap()
                - 1.;
            print!("{game} {t} {a}");
            for (m, count, _) in visits {
                let i = m as usize;
                let raw = heads.each_ref().map(|p| p.raw(&s, C4.landing(&s, m)));
                let v = z[i].max(floor);
                print!(
                    " {m} {count} {v} {} {} {} {} {}",
                    raw[0],
                    i32::from(z[i].is_finite()),
                    v - early[i].max(floor),
                    raw[1],
                    raw[2]
                );
            }
            println!();
            s = C4.play(&s, a);
        }
    }
}
