//! Post-fit only. No changes to the fitted policy or the rollout opponent.
use super::*;
fn models() -> Vec<CompiledPolicy> {
    let mut m = vec![Policy::default().compile(&ENV)];
    for sub in ["", "s256/", "s1024/"] {
        for seed in 421021..=421023 {
            let text = fs::read_to_string(format!(
                "search-study/iii/records/transfer/{sub}{seed}.policy"
            ))
            .unwrap();
            m.push(Policy::from_text(&text).unwrap().compile(&ENV))
        }
    }
    m
}
pub(super) fn tied(p: &CompiledPolicy, s: State) -> Vec<u8> {
    let moves = ENV.moves(&s);
    if moves.n == 1 {
        return vec![moves.m[0]];
    }
    let mut max = f64::NEG_INFINITY;
    let mut actions = Vec::new();
    for &a in moves.as_slice() {
        let value = p.raw(&s, ENV.landing(&s, a));
        if value > max {
            max = value;
            actions.clear()
        }
        if value == max {
            actions.push(a)
        }
    }
    actions
}
pub fn sample() {
    let all = models();
    for game in 0..256 {
        let mut s = ENV.start();
        let mut rng = Rng::of(421055, 8, game);
        while ENV.outcome(&s).is_none() {
            let m = ENV.moves(&s);
            if m.n >= 2 {
                let mut masks = [0u16; 64];
                for (i, p) in all.iter().enumerate() {
                    for a in tied(p, s) {
                        masks[a as usize] |= 1 << i;
                    }
                    for &a in m.as_slice() {
                        let b = ENV.landing(&s, a);
                        let raw = p.raw(&s, b);
                        assert!(raw.is_finite());
                    }
                }
                for &a in m.as_slice() {
                    let w = ENV.play(&s, a);
                    let replies = ENV.moves(&w);
                    let forced = replies.n == 1 && replies.m[0] == 64;
                    println!(
                        "{} {} {} {} {} {} {} {} {}",
                        game,
                        ENV.ply(&s),
                        s.mine,
                        s.theirs,
                        a,
                        masks[a as usize],
                        w.theirs.count_ones() - s.mine.count_ones() - 1,
                        if forced { 0 } else { replies.n },
                        forced as u8
                    );
                }
            }
            s = ENV.play(&s, m.m[rng.below(m.n as usize)]);
        }
    }
}
pub fn games() {
    let all = models();
    let mut rng = Rng::new(421053);
    let mut seen: HashSet<_> = starts().into_iter().map(|(s, _)| s).collect();
    let mut id = 0;
    while id < 256 {
        let mut start = ENV.start();
        let mut prefix = String::new();
        for _ in 0..8 {
            let m = ENV.moves(&start);
            if m.n == 0 {
                break;
            }
            let a = m.m[rng.below(m.n as usize)];
            prefix += &format!("{a:02x}");
            start = ENV.play(&start, a);
        }
        if ENV.ply(&start) != 8 || ENV.outcome(&start).is_some() || !seen.insert(start) {
            continue;
        }
        for opp in [0, 30] {
            for seat in [0, 1] {
                for (i, p) in all.iter().enumerate() {
                    let mut line = prefix.clone();
                    let mut s = start;
                    let mut ply = 0;
                    loop {
                        if let Some(z) = ENV.outcome(&s) {
                            let points = 1 + if ply % 2 == seat {
                                z as i32
                            } else {
                                -(z as i32)
                            };
                            println!("{id},{seat},{opp},{i},{points},{line}");
                            break;
                        }
                        let mut stream = Rng::of(421054, id * 2 + seat, ply);
                        let a = if ply % 2 == seat {
                            let top = tied(p, s);
                            top[stream.below(top.len())]
                        } else if opp == 0 {
                            let m = ENV.moves(&s);
                            m.m[stream.below(m.n as usize)]
                        } else {
                            let mut t = mcts::Search::new(
                                ENV,
                                s,
                                mcts::Leaf::Rollout,
                                mcts::Config::new(opp),
                                stream,
                            );
                            t.run();
                            t.best().0
                        };
                        line += &format!("{a:02x}");
                        s = ENV.play(&s, a);
                        ply += 1;
                    }
                }
            }
        }
        id += 1;
    }
}
