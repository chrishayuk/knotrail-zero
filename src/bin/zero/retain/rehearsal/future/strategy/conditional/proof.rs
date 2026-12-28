use super::*;
use knotrail_zero::strategy::verify;
fn run(
    dir: &ConfigDir,
    name: &str,
    seed: u64,
    qs: &[(usize, State)],
    m: &Strategy,
    log: &mut impl Write,
) {
    let result = par::map(qs, dir.threads, |_, &(idx, s)| {
        let (status, n, line) = verify(s, |old, t| m.choose(old, t));
        format!("{seed} {name} {idx} {status} {n} {line}")
    });
    for r in result {
        writeln!(log, "{r}").unwrap()
    }
    log.flush().unwrap();
}
pub fn proof(args: &[String]) {
    let dir = dirs(args);
    let mut f = assess::writer(
        &dir.out,
        "proof",
        "seed method index outcome policy_calls defence_witness_one_based",
    );
    let mut slow = assess::writer(
        &dir.out,
        "proof-slow",
        "seed method index outcome policy_calls defence_witness_one_based",
    );
    let header = "seed method index outcome policy_calls defence_witness_one_based";
    let mut earlier = assess::writer(&dir.out, "proof-original", header);
    let mut joint = assess::writer(&dir.out, "proof-joint", header);
    for seed in 1..=3 {
        let parse = |file: &str, filter: bool| {
            let mut qs = vec![];
            for (i, line) in fs::read_to_string(file)
                .unwrap()
                .lines()
                .skip(1)
                .enumerate()
            {
                let items: Vec<_> = line.split_whitespace().collect();
                let (idx, k) = if filter {
                    if items[0] != seed.to_string() {
                        continue;
                    }
                    (items[1].parse().unwrap(), 2)
                } else {
                    if items[0] != "6" {
                        continue;
                    }
                    (i, 1)
                };
                qs.push((
                    idx,
                    State {
                        mine: items[k].parse().unwrap(),
                        theirs: items[k + 1].parse().unwrap(),
                    },
                ))
            }
            assert_eq!(qs.len(), 300);
            qs
        };
        let tasks = parse(&format!("{}/continuations.txt", dir.out), true);
        let more = parse(&format!("{}/confirm/answers.txt", dir.out), false);
        let orig = parse("results/future/answers.txt", false);
        let common = parse(&format!("{}/answers.txt", dir.out), false);
        for (folder, window) in [("long", 6), ("control", 3)] {
            for (g, name, mind) in
                super::super::slow::joint_players(&dir, folder, window, seed + 100)
            {
                let label = format!("{window}-{g}-{name}");
                let m = Strategy {
                    name: label.clone(),
                    compiled: mind.policy.compile(&C4),
                    policy: mind.policy,
                    rules: vec![],
                };
                run(&dir, &label, seed + 100, &common, &m, &mut joint);
            }
        }
        let p = crate::args::load_policy(&format!("results/future/average-{seed}.policy"));
        for label in ["Base", "Replay", "Reply", "Half", "Sequence", "Shuffled"] {
            let text = fs::read_to_string(format!("{}/rules-{seed}.txt", dir.out)).unwrap();
            let rules = text
                .lines()
                .skip(1)
                .filter_map(|row| {
                    let words: Vec<_> = row.split_whitespace().collect();
                    if words[0] != label {
                        return None;
                    }
                    let id = |s: &str| {
                        if s == "-" {
                            None
                        } else {
                            Some(s.parse().unwrap())
                        }
                    };
                    Some(Rule {
                        own: id(words[1]),
                        response: id(words[2]),
                        now: words[3].parse().unwrap(),
                        w: words[4].parse().unwrap(),
                    })
                })
                .collect::<Vec<_>>();
            assert_eq!(rules.len(), if label == "Base" { 0 } else { KEEP });
            let m = Strategy {
                name: label.into(),
                policy: p.clone(),
                compiled: p.compile(&C4),
                rules,
            };
            run(&dir, label, seed, &tasks, &m, &mut f);
        }
        for label in ["Start", "Fast", "Average", "EMA01"] {
            let policy = if label == "Start" {
                source(seed, 15)
            } else {
                crate::args::load_policy(&format!("{}/{seed}-{label}.policy", dir.out))
            };
            let m = Strategy {
                name: label.into(),
                compiled: policy.compile(&C4),
                policy,
                rules: vec![],
            };
            run(&dir, label, seed, &orig, &m, &mut earlier);
            run(&dir, label, seed, &more, &m, &mut slow)
        }
        let start = direct(&source(seed, 15));
        let fast = direct(&crate::args::load_policy(&format!(
            "{}/{seed}-Fast.policy",
            dir.out
        )));
        for (label, opening, later) in [("StartFirst", &start, &fast), ("FastFirst", &fast, &start)]
        {
            let pairs = par::map(&orig, dir.threads, |_, &(idx, s)| {
                let (status, n, line) = verify(s, |prev, t| {
                    let player = if prev.is_none() { opening } else { later };
                    player.choose(&C4, &t, &mut Rng::new(0))
                });
                format!("{seed} {label} {idx} {status} {n} {line}")
            });
            for row in pairs {
                writeln!(earlier, "{row}").unwrap()
            }
        }
        println!("checked all replies for seed {seed}");
    }
}
