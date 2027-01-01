pub fn teacher(k: usize) {
    let raw = selfplay::self_play(
        &ENV,
        Side {
            kind: arena::Kind::Rollout,
            model: None,
            policy: None,
        },
        Past::NONE,
        &[],
        &Play {
            games: 128,
            sims: 512,
            warm: 12,
            wander: 0.05,
            threads: 1,
            prove: false,
            noise: None,
        },
        676101 + k as u64,
        0,
    );
    for r in raw {
        let ms = ENV.moves(&r.s);
        print!("{} {} {} {}", r.game, ENV.ply(&r.s), r.s.mine, r.s.theirs);
        for (i, a) in ms.as_slice().iter().enumerate() {
            print!(" {a} {}", r.visits[i])
        }
        println!();
    }
}
