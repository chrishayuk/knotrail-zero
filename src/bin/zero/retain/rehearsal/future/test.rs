//! External checks run only after the histories have been frozen.
use super::*;
use stream::{Method, METHODS, STEPS};
pub(super) fn seen(dir: &ConfigDir) -> HashSet<State> {
    let mut seen = HashSet::new();
    for seed in 1..=3 {
        for g in 0..15 {
            assess::roots(&mut seen, &format!("work/retention/{seed}/{g}.lessons"), 1);
        }
        for name in WINDOWS
            .map(|g| format!("pairs-{seed}-{g}"))
            .into_iter()
            .chain(METHODS.map(|m| format!("stream-{seed}-{m:?}")))
        {
            let path = format!("{}/{name}.txt", dir.work);
            for line in fs::read_to_string(path).unwrap().lines().skip(1) {
                let (x, y) = line.split_once(' ').unwrap();
                seen.insert(canonical(State {
                    mine: x.parse().unwrap(),
                    theirs: y.parse().unwrap(),
                }));
            }
        }
    }
    for (path, skip) in [
        ("results/rehearsal/answers.txt", 1),
        ("results/retention/answers.txt", 4),
        ("results/context/questions.txt", 0),
    ] {
        for l in fs::read_to_string(path).unwrap().lines().skip(1) {
            let mut fields = l.split_whitespace().skip(skip);
            seen.insert(canonical(State {
                mine: fields.next().unwrap().parse().unwrap(),
                theirs: fields.next().unwrap().parse().unwrap(),
            }));
        }
    }
    seen
}
// Measure adaptation to a fixed dose of additional examples on disposable copies.
pub(super) fn adapt(
    dir: &ConfigDir,
    seed: u64,
    cases: &[(String, Policy)],
    seen: &mut HashSet<State>,
) {
    let mut out = (!cases.is_empty()).then(|| {
        assess::writer(
            &dir.out,
            &format!("adapt-{seed}"),
            "repeat method step points2",
        )
    });
    let start = source(seed, 15);
    let cp = start.compile(&C4);
    let opponent = direct(&start);
    for rep in 0..4 {
        let mut rng = Rng::of(seed, 982_103, rep);
        let ls = collect(&cp, rng.draw(), 256, seen)
            .into_iter()
            .map(|e| e.l)
            .collect::<Vec<_>>();
        let roots = probes(rng.draw(), seen, 512);
        assert_eq!(roots.len(), 512);
        let keys: [u64; 4] = std::array::from_fn(|_| rng.draw());
        let rows = par::map(cases, dir.threads, |_, (_, p)| {
            let mut q = p.clone();
            let mut values = vec![points(&direct(&q), &opponent, &roots)];
            for (i, batch) in ls.as_chunks::<64>().0.iter().enumerate() {
                fit(
                    &C4,
                    &mut q,
                    batch,
                    &Cfg {
                        passes: 2,
                        rate: 0.012,
                        ..Cfg::new(1)
                    },
                    keys[i],
                );
                values.push(points(&direct(&q), &opponent, &roots));
            }
            values
        });
        for ((arm, _), values) in cases.iter().zip(rows) {
            for (i, v) in values.iter().enumerate() {
                writeln!(out.as_mut().unwrap(), "{rep} {arm} {i} {v}").unwrap()
            }
        }
    }
}
pub fn evaluate(args: &[String]) {
    let dir = ConfigDir::new(args);
    let mut seen = seen(&dir);
    let mut cases = vec![];
    for seed in 1..=3 {
        let p = source(seed, 15);
        let base = cases.len();
        let mut frozen = vec![("Start".to_owned(), p.clone())];
        cases.push((seed, "Start".into(), 0, direct(&p), base));
        for m in METHODS {
            let name = format!("stream-{seed}-{m:?}");
            let e = Evaluator::open(Path::new(&format!("{}/{name}.knotrail", dir.work))).unwrap();
            let log = fs::read_to_string(format!("{}/{name}.txt", dir.out)).unwrap();
            let lines: Vec<_> = log.lines().skip(1).collect();
            assert_eq!(lines.len(), STEPS);
            let history = e.history().unwrap();
            for g in (25..=STEPS).step_by(25) {
                let id = lines[g - 1].split_whitespace().last().unwrap();
                let pin = history
                    .iter()
                    .find(|r| hex(&r.commit) == id)
                    .unwrap()
                    .commit;
                let q = e.mind(pin).unwrap().policy;
                assert_eq!(
                    q.to_text(),
                    fs::read_to_string(format!("{}/{name}-{g}.policy", dir.out)).unwrap()
                );
                assert_eq!(q.terms.len(), p.terms.len());
                for (t, u) in q.terms.iter().zip(&p.terms) {
                    assert_eq!((&t.template, t.born), (&u.template, u.born))
                }
                cases.push((seed, format!("{m:?}"), g, direct(&q), base));
                if m == Method::Uniform {
                    let mut avg = q.clone();
                    for (t, a) in avg.terms.iter_mut().zip(&p.terms) {
                        t.weight = 0.5 * t.weight + 0.5 * a.weight;
                    }
                    cases.push((seed, "Average".into(), g, direct(&avg), base));
                    if g == STEPS {
                        frozen.push(("Average".into(), avg))
                    }
                }
                if g == STEPS {
                    frozen.push((format!("{m:?}"), q));
                }
            }
        }
        adapt(&dir, seed, &frozen, &mut seen);
        println!("seed {seed} verified and adaptation complete");
    }
    println!("excluded {} distinct roots", seen.len());
    let (exam, tasks) = crate::retain::population::population(dir.threads, &mut seen, 982_104);
    assess::measure(
        &dir.out,
        dir.threads,
        assess::Battery { exam, tasks },
        &cases,
        982_106,
    );
}
pub fn confirm(args: &[String]) {
    use knotrail_zero::arena::play_match;
    let dir = ConfigDir::new(args);
    let mut f = assess::writer(&dir.out, "confirm", "seed method stream wins draws losses");
    for seed in 1..=3 {
        let p = source(seed, 15);
        let q = crate::args::load_policy(&format!("{}/stream-{seed}-Uniform-100.policy", dir.out));
        let mut a = q.clone();
        assert_eq!(p.terms.len(), a.terms.len());
        for (t, b) in a.terms.iter_mut().zip(&p.terms) {
            assert_eq!(t.template, b.template);
            t.weight = (t.weight + b.weight) * 0.5
        }
        fs::write(format!("{}/average-{seed}.policy", dir.out), a.to_text()).unwrap();
        for (name, pol) in [("Start", p), ("Uniform", q), ("Average", a)] {
            let player = direct(&pol);
            for stream in 984_210..984_213 {
                let sc = play_match(
                    &C4,
                    &player,
                    &Player::rollout(100),
                    2401,
                    4,
                    stream,
                    dir.threads,
                );
                writeln!(
                    f,
                    "{seed} {name} {stream} {} {} {}",
                    sc.wins, sc.draws, sc.losses
                )
                .unwrap();
                f.flush().unwrap()
            }
        }
    }
}
