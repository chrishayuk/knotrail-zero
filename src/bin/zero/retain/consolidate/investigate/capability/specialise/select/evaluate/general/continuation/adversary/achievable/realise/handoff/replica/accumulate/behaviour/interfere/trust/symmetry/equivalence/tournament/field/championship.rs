//! Fresh games only. No fitting, checkpoint selection or solver in match play.
use super::*;

const SETS: [(u64, u64); 3] = [(3, 101), (1, 102), (2, 103)];
const SIX: usize = 384;
fn model(role: &str, index: usize) -> Mind {
    let (policy, value) = SETS[index];
    let mut m = crate::args::load_mind(&format!("results/tournament/players/ema-6-{value}.model"));
    if role != "champion" {
        m.policy = Policy::from_text(
            &fs::read_to_string(format!(
                "results/retention/models/{policy}-confirmed.policy"
            ))
            .unwrap(),
        )
        .unwrap();
    }
    if role == "direct" {
        m.model = Default::default()
    }
    reflected(&mut m);
    m
}
fn player(role: &str, index: usize, sims: u32) -> Engine {
    let m = model(role, index);
    if role == "direct" {
        Engine::Classic(Player::Direct(Arc::new(m.policy.compile(&C4))), false)
    } else {
        assert!(matches!(role, "guided" | "champion"));
        Engine::Classic(m.player(&C4, sims), false)
    }
}
fn panel() -> Vec<Vec<u8>> {
    let mut seen = HashSet::new();
    knotrail_zero::arena::shuffled_openings(&C4, 6, 245000)
        .into_iter()
        .filter(|line| {
            let x = start(line);
            x != reflect(x) && seen.insert(canonical(x))
        })
        .take(SIX)
        .collect()
}
fn export(d: &Dirs) {
    for role in ["direct", "guided", "champion"] {
        let m = model(role, 0);
        let file = format!("{}/{role}.model", d.out);
        fs::write(&file, m.to_text()).unwrap();
        assert_eq!(m, crate::args::load_mind(&file));
    }
    let mut f = log(d, "openings", "line");
    let xs = panel();
    assert_eq!(xs.len(), SIX);
    for x in xs {
        writeln!(
            f,
            "{}",
            x.iter().map(|m| char::from(b'1' + m)).collect::<String>()
        )
        .unwrap();
    }
}
fn match_row(
    f: &mut impl Write,
    e: &Engine,
    id: &str,
    xs: &[Vec<u8>],
    threads: usize,
    key: u64,
    budget: u32,
) {
    let o = Player::rollout(budget);
    let result = contest(e, xs, threads, key, None, |x, r| o.choose(&C4, &x, r));
    write(f, id, e, &format!("{budget}-{key}"), &result)
}
pub(in super::super) fn run(d: &Dirs, threads: usize, stage: &str) {
    if stage == "misses" {
        return misses(d);
    }
    if stage == "export" {
        return export(d);
    }
    let mut f = log(d, stage, HEADER);
    let xs = panel();
    match stage {
        "ten" => {
            let all = knotrail_zero::arena::shuffled_openings(&C4, 4, 245001);
            assert_eq!(all.len(), 2401);
            let guided = player("guided", 0, 100);
            for key in 245002..=245004 {
                match_row(&mut f, &guided, "guided-0", &all, threads, key, 1000)
            }
        }
        "replicas" => {
            for i in 0..SETS.len() {
                for role in ["direct", "guided", "champion"] {
                    let e = player(role, i, 100);
                    for budget in [100, 1000] {
                        match_row(
                            &mut f,
                            &e,
                            &format!("{role}-{i}"),
                            &xs,
                            threads,
                            245005,
                            budget,
                        )
                    }
                }
            }
        }
        "scaling" => {
            for sims in [100, 300, 1000, 10000] {
                match_row(
                    &mut f,
                    &player("guided", 0, sims),
                    &format!("guided-{sims}"),
                    &xs,
                    threads,
                    245006,
                    1000,
                );
            }
        }
        "clock" => {
            let plain = Engine::Classic(Player::rollout(100), false);
            for micros in [250, 1000, 3000] {
                for role in ["guided", "champion", "control"] {
                    let e = if role == "control" {
                        engine(
                            &Dirs {
                                work: d.work.clone(),
                                out: "results/tournament".into(),
                            },
                            "ema-6-101",
                        )
                    } else {
                        player(role, 0, 100)
                    };
                    let dt = micros as f64 * 1e-6;
                    let result = contest(&e, &xs, threads, 245007, Some(dt), |x, r| {
                        plain.act(x, NONE, r, Some(cpu() + dt)).0
                    });
                    write(&mut f, role, &e, &micros.to_string(), &result)
                }
            }
        }
        _ => panic!("unknown championship stage"),
    }
}

fn misses(d: &Dirs) {
    use knotrail_zero::{mcts::Leaf, model::Model, solve::Solver};
    let m = model("guided", 0);
    let policy = m.policy.compile(&C4);
    let value = m.model.compile(&C4);
    let empty = Policy::default().compile(&C4);
    let flat = Model::default().compile(&C4);
    let tests = fs::read_to_string("results/tournament/endgames.txt").unwrap();
    let before = fs::read_to_string("results/tournament/accuracy.txt").unwrap();
    let actual = before
        .lines()
        .find(|s| s.starts_with("joint-mirror "))
        .unwrap()
        .split_whitespace()
        .last()
        .unwrap();
    let p = bank(3);
    let mut moves = log(d, "options", "case column exact prior q0 visits q100");
    let mut f=log(d,"misses","case line correct proposals direct chosen uniform neutral s300 s1000 s10000 first_after_100 stable_through_10000");
    let mut all = log(d, "accuracy", "case exact_mask s100 s300 s1000 s10000");
    let mut count = 0;
    for (i, row) in tests.lines().skip(1).enumerate() {
        let parts = row.split_whitespace().collect::<Vec<_>>();
        let line = parts[0];
        let mask = parts[2].parse::<u8>().unwrap();
        let x = start(&line.bytes().map(|c| c - b'1').collect::<Vec<_>>());
        let key = || Rng(Rng::of(244004, 1, 2 * i as u64).draw());
        let mut t = Tree::new(
            C4,
            x,
            Leaf::Ordered(&value, &policy),
            SearchConfig::new(10000),
            key(),
        );
        t.simulate();
        let q0 = t.moves();
        for _ in 1..100 {
            t.simulate()
        }
        let chosen = t.best().0;
        assert_eq!(chosen + b'1', actual.as_bytes()[i]);
        let right = |a: u8| mask & (1 << a) != 0;
        if !right(chosen) {
            count += 1;
            let probe = |leaf| {
                let mut r = Tree::new(C4, x, leaf, SearchConfig::new(100), key());
                r.run();
                r.best().0 + 1
            };
            let mut solver = Solver::new(C4, u64::MAX);
            let mut probs = q0
                .iter()
                .map(|q| policy.raw(&x, C4.landing(&x, q.0)))
                .collect::<Vec<_>>();
            knotrail_zero::policy::softmax(&mut probs);
            for (((a, _, initial), (b, n, z)), prior) in q0.into_iter().zip(t.moves()).zip(probs) {
                assert_eq!(a, b);
                let child = C4.play(&x, a);
                let truth = -solver.solve(&child).unwrap();
                assert_eq!(truth, -opponent::exact(child));
                assert_eq!(right(a), truth == parts[1].parse::<i8>().unwrap());
                writeln!(
                    moves,
                    "{} {} {truth} {prior:.8} {initial:.8} {n} {z:.8}",
                    i + 1,
                    a + 1
                )
                .unwrap()
            }
            let cols = |xs: Vec<u8>| {
                xs.into_iter()
                    .map(|a| char::from(b'1' + a))
                    .collect::<String>()
            };
            let good = cols((0..7).filter(|&a| right(a)).collect());
            let proposals = cols(diagnose::pooled(&p, x).to_vec());
            let direct = player("direct", 0, 0)
                .act(x, NONE, &mut Rng::new(1), None)
                .0;
            write!(
                f,
                "{} {line} {good} {proposals} {} {} {} {}",
                i + 1,
                direct + 1,
                chosen + 1,
                probe(Leaf::Ordered(&value, &empty)),
                probe(Leaf::Ordered(&flat, &policy))
            )
            .unwrap();
        }
        write!(all, "{} {mask} {}", i + 1, chosen + 1).unwrap();
        let mut first = 0;
        let mut last_wrong = 100;
        for n in 101..=10000 {
            t.simulate();
            if !right(chosen) {
                if right(t.best().0) {
                    if first == 0 {
                        first = n
                    }
                } else {
                    last_wrong = n
                }
            }
            if matches!(n, 300 | 1000 | 10000) {
                write!(all, " {}", t.best().0 + 1).unwrap();
                if !right(chosen) {
                    write!(f, " {}", t.best().0 + 1).unwrap()
                }
            }
        }
        writeln!(all).unwrap();
        if !right(chosen) {
            let stable = if last_wrong == 10000 {
                0
            } else {
                last_wrong + 1
            };
            writeln!(f, " {first} {stable}").unwrap()
        }
    }
    assert_eq!(count, 5);
}
