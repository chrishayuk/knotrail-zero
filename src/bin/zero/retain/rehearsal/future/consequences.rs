//! External interventions only. Which turns account for a lost win?
use super::*;
use crate::direct::LIMIT;
use knotrail_zero::tactics::trace_force;
pub fn force(args: &[String]) {
    let dir = ConfigDir::new(args);
    let table = fs::read_to_string(format!("{}/scores.txt", dir.out)).unwrap();
    let columns: Vec<_> = table
        .lines()
        .skip(1)
        .map(|line| line.split_whitespace().collect::<Vec<_>>())
        .collect();
    let ledger = fs::read_to_string(format!("{}/answers.txt", dir.out)).unwrap();
    let questions: Vec<_> = ledger
        .lines()
        .skip(1 + 742)
        .enumerate()
        .filter_map(|(i, line)| {
            let mut fields = line.split_whitespace();
            if fields.next() != Some("6") {
                return None;
            }
            let s = State {
                mine: fields.next().unwrap().parse().unwrap(),
                theirs: fields.next().unwrap().parse().unwrap(),
            };
            Some((i, s, fields.next().unwrap().as_bytes()))
        })
        .collect();
    assert_eq!(questions.len(), 300);
    let mut f = assess::writer(
        &dir.out,
        "turns",
        "seed arm index mine theirs start final start_first final_first decisions",
    );
    for seed in 1..=3 {
        let a = direct(&source(seed, 15));
        let base = columns
            .iter()
            .position(|r| r[0] == seed.to_string() && r[1] == "Start")
            .unwrap();
        for (j, r) in columns.iter().enumerate() {
            if r[0] != seed.to_string() || r[2] != "100" {
                continue;
            }
            let name = r[1];
            let file = if name == "Average" {
                format!("average-{seed}")
            } else {
                format!("stream-{seed}-{name}-100")
            };
            let b = direct(&crate::args::load_policy(&format!(
                "{}/{file}.policy",
                dir.out
            )));
            let trials = par::map(&questions, dir.threads, |_, &(i, s, bits)| {
                let won = |first: &Player, later: &Player| {
                    let mut decisions = 0;
                    let ok = trace_force(&C4, &s, LIMIT, i, |t| {
                        decisions += 1;
                        let p = if *t == s { first } else { later };
                        p.choose(&C4, t, &mut Rng::new(0))
                    })
                    .expect("unresolved defence") as u8;
                    (ok, decisions)
                };
                let start = bits[base] - b'0';
                let end = bits[j] - b'0';
                let start_first =
                    if a.choose(&C4, &s, &mut Rng::new(0)) == b.choose(&C4, &s, &mut Rng::new(0)) {
                        end
                    } else {
                        won(&a, &b).0
                    };
                let final_first = won(&b, &a).0;
                // Check the defence stream and frozen models against the original outcomes.
                assert_eq!(won(&a, &a).0, start);
                let (check, n) = won(&b, &b);
                assert_eq!(check, end);
                format!(
                    "{seed} {name} {i} {} {} {start} {end} {start_first} {final_first} {n}",
                    s.mine, s.theirs
                )
            });
            for row in trials {
                writeln!(f, "{row}").unwrap()
            }
            f.flush().unwrap();
        }
        println!("forced continuations checked for {seed}");
    }
}

// Cost to recover agreement with a historical search. No solved tasks.
pub fn reacquire(args: &[String]) {
    let dir = ConfigDir::new(args);
    let mut f = assess::writer(
        &dir.out,
        "reacquire",
        "seed index mine theirs support replay_mask control_mask replay_points2 control_points2",
    );
    for seed in 1..=3 {
        let a = source(seed, 15);
        let b = crate::args::load_policy(&format!("{}/stream-{seed}-Uniform-100.policy", dir.out));
        let mut rng = Rng::of(984_230, seed, 0);
        let mut seen = HashSet::new();
        let old = a.compile(&C4);
        let new = b.compile(&C4);
        let lost = collect(&old, rng.draw(), 4096, &mut seen)
            .into_iter()
            .filter(|e| {
                let threshold = e.l.share[first(&e.l.share)];
                threshold > 0.5
                    && response(&old, &e.l).0 == threshold
                    && response(&new, &e.l).0 < threshold
            })
            .take(64)
            .collect::<Vec<_>>();
        assert_eq!(lost.len(), 64);
        let opp = direct(&a);
        let mut batches: Vec<Vec<Lesson>> = vec![];
        let mut keys = vec![];
        for _ in 0..8 {
            batches.push(
                collect(&new, rng.draw(), 64, &mut seen)
                    .into_iter()
                    .map(|e| e.l)
                    .collect(),
            );
            keys.push(rng.draw());
        }
        let roots = probes(rng.draw(), &mut seen, ROOTS);
        assert_eq!(roots.len(), ROOTS);
        let rows = par::map(&lost, dir.threads, |i, e| {
            let mut row = format!(
                "{seed} {i} {} {} {}",
                e.l.s.mine,
                e.l.s.theirs,
                e.l.share[first(&e.l.share)]
            );
            let mut final_scores = vec![];
            for replay in [true, false] {
                let mut q = b.clone();
                let mut mask = String::new();
                for (j, batch) in batches.iter().enumerate() {
                    let mut data = batch.clone();
                    if replay {
                        data[63] = e.l.clone()
                    }
                    fit(
                        &C4,
                        &mut q,
                        &data,
                        &Cfg {
                            passes: 2,
                            rate: 0.012,
                            ..Cfg::new(1)
                        },
                        keys[j],
                    );
                    mask.push(if response(&q.compile(&C4), &e.l).0 > 0.5 {
                        '1'
                    } else {
                        '0'
                    });
                }
                row.push(' ');
                row.push_str(&mask);
                final_scores.push(points(&direct(&q), &opp, &roots));
            }
            format!("{row} {} {}", final_scores[0], final_scores[1])
        });
        for row in rows {
            writeln!(f, "{row}").unwrap()
        }
    }
}
