//! Separate lab adapter for the neural comparison. One process per Rust player.
use knotrail_zero::{
    arena::Player,
    cycle::Cycle,
    game::C4,
    mcts::{Config, Noise, Search},
    mind::Mind,
    rng::Rng,
    setup::Setup,
};
use std::{
    env, fs,
    io::{self, BufRead},
    path::Path,
    sync::Arc,
};
fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut t) },
        0
    );
    t.tv_sec as f64 + t.tv_nsec as f64 * 1e-9
}
fn train(dir: &Path, seed: u64, generations: Option<u64>) {
    fs::create_dir(dir).unwrap();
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
    let mut c = Cycle::open(&dir.join("history.knotrail"), s).unwrap();
    let start = cpu();
    println!("generation games cpu_seconds peak_rss value_terms policy_terms");
    loop {
        let step = c.step().unwrap();
        if !step.ends {
            continue;
        }
        let g = step.generation;
        fs::write(dir.join(format!("{g}.model")), c.mind.to_text()).unwrap();
        let mut usage: libc::rusage = unsafe { std::mem::zeroed() };
        assert_eq!(unsafe { libc::getrusage(libc::RUSAGE_SELF, &mut usage) }, 0);
        println!(
            "{g} {} {} {} {} {}",
            g * 32,
            cpu() - start,
            usage.ru_maxrss,
            c.mind.model.terms.len(),
            c.mind.policy.terms.len()
        );
        // The extended learning curves need checkpoints through generation 30.
        if generations.map_or_else(
            || g >= 30 && cpu() - start > 60.,
            |limit| u64::from(g) >= limit,
        ) {
            break;
        }
    }
}
fn main() {
    let args = env::args().collect::<Vec<_>>();
    if args[1] == "train" {
        return train(Path::new(&args[2]), 246001, None);
    }
    if args[1] == "fixed" {
        return train(
            Path::new(&args[2]),
            args[3].parse().unwrap(),
            Some(args[4].parse().unwrap()),
        );
    }
    let sims = args[2].parse::<u32>().unwrap();
    let micros = args[3].parse::<u32>().unwrap();
    let p = if args[1] == "plain" {
        Player::rollout(sims)
    } else {
        let m = Mind::from_text(&fs::read_to_string(&args[1]).unwrap()).unwrap();
        if sims == 0 {
            assert!(!m.policy.terms.is_empty());
            Player::Direct(Arc::new(m.policy.compile(&C4)))
        } else {
            m.player(&C4, sims)
        }
    };
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (key, line) = line.split_once(' ').unwrap();
        let mut r = Rng::new(key.parse().unwrap());
        let mut x = C4.start();
        for c in line.bytes() {
            let a = c - b'0';
            assert!(C4.outcome(&x).is_none() && C4.moves(&x).as_slice().contains(&a));
            x = C4.play(&x, a)
        }
        if let Some(z) = C4.outcome(&x) {
            println!("end {z}");
            continue;
        }
        let start = cpu();
        let a = if micros > 0 {
            let Player::Mcts {
                kind,
                model,
                policy,
                ..
            } = &p
            else {
                panic!()
            };
            let mut t = Search::new(
                C4,
                x,
                kind.leaf(model.as_deref(), policy.as_deref()),
                Config::new(u32::MAX),
                Rng(r.draw()),
            );
            let end = start + micros as f64 / 1e6;
            t.simulate();
            t.simulate();
            while cpu() < end {
                t.simulate()
            }
            t.best().0
        } else {
            p.choose(&C4, &x, &mut r)
        };
        println!("{a} {}", (cpu() - start) * 1e6)
    }
}
