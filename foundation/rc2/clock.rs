thread_local! {
 static MODE:Cell<u8>=const{Cell::new(0)};
 static USES:Cell<u64>=const{Cell::new(0)};
}
fn late(s: State) -> bool {
    (s.mine | s.theirs).count_ones() >= 48
}
fn proposal(s: State) -> u8 {
    USES.set(USES.get() + 1);
    let e = 64 - (s.mine | s.theirs).count_ones();
    let terms = RC.iter().find(|p| e <= p.0).map_or(&[][..], |p| p.1);
    pick(s, terms)
}
fn decide(s: State, role: u8, seed: u64, ply: u64, us: f64, count: u64) -> (u8, u64, u64) {
    MODE.set(role);
    USES.set(0);
    let start = cpu();
    let prior = match role {
        1 => proposal(s),
        2 if late(s) => proposal(s),
        5 | 6 => {
            let a = proposal(s);
            if role == 6 || !late(s) || a == direct(s.mine, s.theirs, 1) {
                return (a, 0, USES.get());
            }
            a
        }
        _ => direct(s.mine, s.theirs, 0),
    };
    PICK.set(prior);
    VALUE.set(false);
    let mut u = mcts::Search::new(
        ENV,
        s,
        mcts::Leaf::Rollout,
        mcts::Config::new(u32::MAX),
        Rng::of(677403, seed, ply),
    );
    loop {
        u.simulate();
        if count > 0 {
            if u.sims >= count {
                break;
            }
        } else if u.sims >= 2 && cpu() - start >= us {
            break;
        }
    }
    (u.best().0, u.sims, USES.get())
}
fn main() {
    MODEL.with(|_| {});
    for line in std::io::stdin().lines() {
        let row: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let s = State {
            mine: row[0],
            theirs: row[1],
        };
        let t = cpu();
        let (m, n, k) = decide(s, row[2] as u8, row[3], row[4], row[5] as f64, row[6]);
        let used = cpu() - t;
        println!("{} {} {} {:.3}", m, n, k, used);
    }
}
