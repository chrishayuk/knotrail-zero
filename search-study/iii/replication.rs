//! A separate post-fit test. Symmetry affects panel exclusion only.
use super::*;
fn key(s: State) -> (u64, u64) {
    let mut best = (s.mine, s.theirs);
    for flip in [false, true] {
        for k in 0..4 {
            let map = |mut x: usize, mut y: usize| {
                if flip {
                    x = 7 - x
                }
                for _ in 0..k {
                    (x, y) = (7 - y, x);
                }
                1u64 << (8 * y + x)
            };
            let remap = |b: u64| {
                (0..64)
                    .filter(|&i| b >> i & 1 == 1)
                    .map(|i| map(i % 8, i / 8))
                    .sum()
            };
            best = best.min((remap(s.mine), remap(s.theirs)));
        }
    }
    best
}
pub fn run() {
    assert_eq!(budget(), 1024);
    let mut excluded = HashSet::new();
    let mut players = vec![Policy::default().compile(&ENV)];
    for seed in 421081..=421083 {
        let path = format!("{}/{seed}.exposures", directory());
        if !std::path::Path::new(&path).exists() {
            fit(seed);
        }
        let text = fs::read_to_string(format!("{}/{seed}.policy", directory())).unwrap();
        players.push(Policy::from_text(&text).unwrap().compile(&ENV));
        for line in fs::read_to_string(path).unwrap().lines() {
            let (a, b) = line.split_once(' ').unwrap();
            excluded.insert(key(State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }));
        }
    }
    let mut table = String::from("pair,seat,opponent,id,score_twice,line\n");
    let mut count = 0;
    let mut random = Rng::new(421084);
    let mut rejected = 0;
    while count < 256 {
        let mut s = ENV.start();
        let mut prefix = String::new();
        for _ in 0..16 {
            let m = ENV.moves(&s);
            if m.n == 0 || m.m[0] == 64 {
                break;
            }
            let a = m.m[random.below(m.n as usize)];
            s = ENV.play(&s, a);
            prefix += &format!("{a:02x}");
        }
        if ENV.ply(&s) != 16 || ENV.outcome(&s).is_some() {
            continue;
        }
        if !excluded.insert(key(s)) {
            rejected += 1;
            continue;
        }
        for seat in [0, 1] {
            for opp in [0, 30, 100] {
                for (id, policy) in players.iter().enumerate() {
                    let mut line = prefix.clone();
                    let mut state = s;
                    let mut turn = 0;
                    loop {
                        if let Some(z) = ENV.outcome(&state) {
                            let q = 1 + if turn % 2 == seat {
                                z as i32
                            } else {
                                -(z as i32)
                            };
                            table += &format!("{count},{seat},{opp},{id},{q},{line}\n");
                            break;
                        }
                        let mut r = Rng::of(421085, 2 * count + seat, turn);
                        let a = if turn % 2 == seat {
                            let top = probes::tied(policy, state);
                            top[r.below(top.len())]
                        } else if opp == 0 {
                            let m = ENV.moves(&state);
                            m.m[r.below(m.n as usize)]
                        } else {
                            let mut t = mcts::Search::new(
                                ENV,
                                state,
                                mcts::Leaf::Rollout,
                                mcts::Config::new(opp),
                                r,
                            );
                            t.run();
                            t.best().0
                        };
                        line += &format!("{a:02x}");
                        state = ENV.play(&state, a);
                        turn += 1;
                    }
                }
            }
        }
        count += 1;
    }
    println!("rejected {rejected}");
    save("confirmation.csv", table);
}
