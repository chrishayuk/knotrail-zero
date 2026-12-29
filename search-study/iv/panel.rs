//! Only match scoring and probes. No annotations from them enter the learner.
use super::*;
fn read(path: String) -> CompiledPolicy {
    Policy::from_text(&fs::read_to_string(path).unwrap())
        .unwrap()
        .compile(&ENV)
}
fn choose(p: &CompiledPolicy, s: State, mut r: Rng) -> u8 {
    let t = probes::tied(p, s);
    t[r.below(t.len())]
}
fn games(policies: &[CompiledPolicy], test: bool) {
    let older = ["s256/421023", "s1024/421023", "s1024/421082"]
        .map(|id| read(format!("search-study/iii/records/transfer/{id}.policy")));
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let (id, prefix) = row.split_once(' ').unwrap();
        let key = id.parse::<u64>().unwrap();
        let mut start = ENV.start();
        for i in (0..prefix.len()).step_by(2) {
            let a = u8::from_str_radix(&prefix[i..i + 2], 16).unwrap();
            assert!(ENV.moves(&start).as_slice().contains(&a));
            start = ENV.play(&start, a);
        }
        assert_eq!(ENV.ply(&start), 16);
        for opponent in if test { 4..5 } else { 0..4 } {
            for seat in 0..2 {
                for (id, p) in policies.iter().enumerate() {
                    let mut s = start;
                    let mut line = prefix.to_owned();
                    let mut t = 0;
                    while ENV.outcome(&s).is_none() {
                        let r = Rng::of(671800 + opponent as u64, key * 2 + seat, t);
                        let a = if seat == t % 2 {
                            choose(p, s, r)
                        } else if opponent < 3 {
                            choose(&older[opponent], s, r)
                        } else {
                            let mut search = mcts::Search::new(
                                ENV,
                                s,
                                mcts::Leaf::Rollout,
                                mcts::Config::new(if test { 30 } else { 10 }),
                                r,
                            );
                            search.run();
                            search.best().0
                        };
                        line += &format!("{a:02x}");
                        s = ENV.play(&s, a);
                        t += 1;
                    }
                    let z = ENV.outcome(&s).unwrap() as i32;
                    let pts = 1 + if seat == t % 2 { z } else { -z };
                    println!("{key},{opponent},{seat},{id},{pts},{line}");
                }
            }
        }
    }
}
fn probe(policies: &[CompiledPolicy]) {
    for id in 0..512 {
        let mut r = Rng::of(671700, 0, id);
        let mut s = ENV.start();
        let mut line = String::new();
        while ENV.outcome(&s).is_none() {
            let ms = ENV.moves(&s);
            if ms.n >= 2 {
                print!("{id} {} {} {}", ENV.ply(&s), s.mine, s.theirs);
                for p in policies {
                    let top = probes::tied(p, s)
                        .into_iter()
                        .fold(0u64, |v, i| v | (1u64 << i));
                    print!(" {top}");
                }
                println!();
            }
            let a = ms.m[r.below(ms.n as usize)];
            line += &format!("{a:02x}");
            s = ENV.play(&s, a);
        }
        println!("path {id} {line}");
    }
}
pub fn run() {
    let mut args = std::env::args().skip(1);
    let mode = args.next().unwrap();
    let seed = args.next().unwrap();
    let mut all = vec![Policy::default().compile(&ENV)];
    for g in 1..=4 {
        for i in 1..=3 {
            all.push(read(format!(
                "search-study/iv/results/{seed}/{g}-{i}.policy"
            )));
        }
    }
    match mode.as_str() {
        "probe" => probe(&all),
        "validate" => games(&all, false),
        "test" => games(&all, true),
        _ => panic!(),
    }
}
