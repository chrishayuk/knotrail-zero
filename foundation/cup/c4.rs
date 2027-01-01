use std::io::{self, BufRead};
use zero_iii::{parse, Engine, Role};
fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut t) },
        0
    );
    1e6 * t.tv_sec as f64 + t.tv_nsec as f64 / 1e3
}
use knotrail_zero::{
    game::C4,
    mcts::{Config, Leaf, Search},
    rng::Rng,
};
fn main() {
    let mut engines = [Role::Direct, Role::Guided, Role::Champion].map(Engine::new);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut q = line.split_whitespace();
        let role: usize = q.next().unwrap().parse().unwrap();
        let n: u32 = q.next().unwrap().parse().unwrap();
        let us: f64 = q.next().unwrap().parse().unwrap();
        let seed = q.next().unwrap().parse().unwrap();
        let s = parse(q.next().unwrap_or("")).unwrap();
        let limit = if us > 0. { u32::MAX } else { n };
        let t = cpu();
        let (a, count) = if role == 3 {
            let mut u = Search::new(C4, s, Leaf::Rollout, Config::new(limit), Rng::new(seed));
            if us > 0. {
                loop {
                    u.simulate();
                    if u.sims >= 2 && cpu() - t >= us {
                        break;
                    }
                }
            } else {
                u.run()
            }
            (u.best().0, u.sims)
        } else {
            let d = engines[role].decide(s, limit, || us > 0. && cpu() - t >= us);
            (d.action, d.sims)
        };
        println!("{a} {count} {}", cpu() - t);
    }
}
