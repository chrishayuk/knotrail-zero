use super::*;
use knotrail_zero::{arena::play_match, cycle::Cycle, setup::Setup};

fn blend(x: &mut Policy, y: &Policy, alpha: impl Fn(usize) -> f64) {
    assert_eq!(x.terms.len(), y.terms.len());
    for (i, (a, b)) in x.terms.iter_mut().zip(&y.terms).enumerate() {
        assert_eq!(a.template, b.template);
        let k = alpha(i);
        a.weight = (1. - k) * a.weight + k * b.weight;
    }
}
fn policy(dir: &ConfigDir, seed: u64, cases: &mut Vec<assess::Case>) {
    let name = format!("stream-{seed}-Uniform");
    let e = Evaluator::open(Path::new(&format!("work/future/{name}.knotrail"))).unwrap();
    let history = e.history().unwrap();
    let p = source(seed, 15);
    let mut slow = vec![p.clone(); 6];
    let mut last = p.clone();
    let mut travel = vec![0.; p.terms.len()];
    let base = cases.len();
    cases.push((seed, "Start".into(), 0, direct(&p), base));
    let lines = fs::read_to_string(format!("results/future/{name}.txt")).unwrap();
    assert_eq!(lines.lines().count(), 101);
    let names = ["EMA01", "EMA05", "EMA20", "Mean", "PerTerm", "Anchored"];
    for (j, line) in lines.lines().skip(1).enumerate() {
        let g = j + 1;
        let id = line.split_whitespace().last().unwrap();
        let r = history.iter().find(|r| hex(&r.commit) == id).unwrap();
        let fast = e.mind(r.commit).unwrap().policy;
        for (i, d) in travel.iter_mut().enumerate() {
            *d += (fast.terms[i].weight - last.terms[i].weight).abs()
        }
        for (k, a) in [0.01, 0.05, 0.2, 1. / (g + 1) as f64].iter().enumerate() {
            blend(&mut slow[k], &fast, |_| *a)
        }
        blend(&mut slow[4], &fast, |i| {
            let net = (fast.terms[i].weight - p.terms[i].weight).abs();
            0.005 + 0.045 * net / travel[i].max(1e-12)
        });
        slow[5] = p.clone();
        let mean = slow[3].clone();
        blend(&mut slow[5], &mean, |_| 0.5);
        last = fast;
        if g % 25 == 0 {
            let mut avg = p.clone();
            blend(&mut avg, &last, |_| 0.5);
            if g == 100 {
                assert_eq!(
                    avg.to_text(),
                    fs::read_to_string(format!("results/future/average-{seed}.policy")).unwrap()
                )
            }
            for (label, q) in [("Fast", &last), ("Average", &avg)]
                .into_iter()
                .chain(names.into_iter().zip(&slow))
            {
                if g == 100 {
                    fs::write(format!("{}/{seed}-{label}.policy", dir.out), q.to_text()).unwrap();
                }
                cases.push((seed, label.to_owned(), g, direct(q), base));
            }
        }
    }
}
fn joint(dir: &ConfigDir, battery: &assess::Battery) {
    let mut log=assess::writer(&dir.out,"joint","window seed step method value_terms policy_terms direct_w d l guided_w d l direct_solved guided_solved direct_double guided_double direct_force guided_force");
    for (folder, window) in [("long", 6), ("control", 3)] {
        for seed in 101..=103 {
            let cases = joint_players(dir, folder, window, seed);
            let players: Vec<_> = cases
                .iter()
                .flat_map(|(_, _, m)| [direct(&m.policy), m.player(&C4, 100)])
                .collect();
            let direct_players: Vec<_> = players.iter().step_by(2).cloned().collect();
            let direct_bits = battery.solutions(&direct_players, dir.threads);
            let force: Vec<_> = battery
                .tasks
                .iter()
                .enumerate()
                .filter(|(_, t)| t.level == knotrail_zero::tactics::Level::Force)
                .collect();
            let doubles: Vec<_> = battery
                .tasks
                .iter()
                .filter(|t| t.level == knotrail_zero::tactics::Level::Double)
                .cloned()
                .collect();
            let mut ledger = assess::writer(
                &dir.out,
                &format!("joint-{window}-{seed}"),
                "step method direct_force guided_force",
            );
            for (i, (g, name, m)) in cases.iter().enumerate() {
                let d = &players[i * 2];
                let guided = &players[i * 2 + 1];
                let mut totals = [0; 3];
                let mut bits = String::new();
                for (j, row) in direct_bits.iter().enumerate() {
                    match battery.kind(j) {
                        0 => totals[0] += row[i] as usize,
                        3 => totals[1] += row[i] as usize,
                        6 => {
                            totals[2] += row[i] as usize;
                            bits.push(if row[i] { '1' } else { '0' })
                        }
                        _ => {}
                    }
                }
                let matches = |p: &Player| {
                    play_match(&C4, p, &Player::rollout(100), 150, 4, 991_023, dir.threads)
                };
                let ds = matches(d);
                let gs = matches(guided);
                let solved = knotrail_zero::exam::answers(&C4, guided, &battery.exam, dir.threads);
                let tasks = |t: &[_]| {
                    knotrail_zero::tactics::right_moves(
                        &C4,
                        guided,
                        t,
                        crate::direct::LIMIT,
                        dir.threads,
                    )
                };
                let gd = tasks(&doubles);
                let gf = par::map(&force, dir.threads, |_, &(idx, t)| {
                    let mut rng = Rng::of(991_025, 0, idx as u64);
                    knotrail_zero::tactics::trace_force(
                        &C4,
                        &t.s,
                        32 * crate::direct::LIMIT,
                        idx,
                        |s| guided.choose(&C4, s, &mut rng),
                    )
                    .expect("unresolved")
                });
                let n = |v: &[bool]| v.iter().filter(|b| **b).count();
                let [a, b, c] = totals;
                writeln!(
                    log,
                    "{window} {seed} {g} {name} {} {} {} {} {} {} {} {} {a} {} {b} {} {c} {}",
                    m.model.terms.len(),
                    m.policy.terms.len(),
                    ds.wins,
                    ds.draws,
                    ds.losses,
                    gs.wins,
                    gs.draws,
                    gs.losses,
                    n(&solved),
                    n(&gd),
                    n(&gf)
                )
                .unwrap();
                writeln!(
                    ledger,
                    "{g} {name} {bits} {}",
                    gf.iter()
                        .map(|&b| if b { '1' } else { '0' })
                        .collect::<String>()
                )
                .unwrap();
                log.flush().unwrap();
            }
            println!("joint {window} {seed} done");
        }
    }
}
pub fn consolidate(args: &[String]) {
    let dir = dirs(args);
    let battery = battery(dir.threads, HashSet::new(), 991_020);
    if args.iter().any(|s| s == "--joint") {
        joint(&dir, &battery);
        return;
    }
    let mut cases = vec![];
    for seed in 1..=3 {
        policy(&dir, seed, &mut cases)
    }
    assess::measure(&dir.out, dir.threads, battery, &cases, 991_022);
}
// Follow-up after selection. Compare frozen endpoints on another position
// population and three further streams of opponent randomness.
pub fn confirm(args: &[String]) {
    let dir = dirs(args);
    let out = format!("{}/confirm", dir.out);
    fs::create_dir_all(&out).unwrap();
    let mut seen = HashSet::new();
    for line in fs::read_to_string(format!("{}/answers.txt", dir.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let mut r = line.split_whitespace().skip(1);
        seen.insert(canonical(State {
            mine: r.next().unwrap().parse().unwrap(),
            theirs: r.next().unwrap().parse().unwrap(),
        }));
    }
    let suite = battery(dir.threads, seen, 993_020);
    let mut cases = vec![];
    for seed in 1..=3 {
        let idx = cases.len();
        cases.push((seed, "Start".into(), 0, direct(&source(seed, 15)), idx));
        for name in ["Fast", "Average", "EMA01"] {
            let p = crate::args::load_policy(&format!("{}/{seed}-{name}.policy", dir.out));
            cases.push((seed, name.to_owned(), 100, direct(&p), idx))
        }
    }
    assess::measure(&out, dir.threads, suite, &cases, 993_022);
    let mut f = assess::writer(&out, "repeat", "seed method stream wins draws losses");
    for (seed, name, _, p, _) in cases {
        for key in [993_023, 993_024] {
            let sc = play_match(&C4, &p, &Player::rollout(100), 2401, 4, key, dir.threads);
            writeln!(
                f,
                "{seed} {name} {key} {} {} {}",
                sc.wins, sc.draws, sc.losses
            )
            .unwrap()
        }
    }
}

pub(super) fn joint_players(
    dir: &ConfigDir,
    folder: &str,
    window: u32,
    seed: u64,
) -> Vec<(u32, &'static str, Mind)> {
    let mut s = Setup::usual(C4, seed, dir.threads).with_policy();
    s.games = 100;
    s.sims = 100;
    s.pairs = 25;
    s.value.rounds = 1;
    s.policy.as_mut().unwrap().rounds = 1;
    s.variant.starts = Some((Kind::Mixed, 0.5));
    s.variant.window = window;
    let book = Evaluator::open(Path::new(&format!(
        "work/retention/{folder}-{seed}/learning.knotrail"
    )))
    .unwrap();
    let c = Cycle::with(book, s).unwrap();
    assert_eq!(c.at.generation, 100);
    let all = c.generations().unwrap();
    let mut slow = all[&25].clone();
    let mut cases = vec![(25, "Fast", slow.clone())];
    for g in 26..=100 {
        slow.consolidate(&all[&g], 0.02);
        if g % 25 == 0 {
            let mut avg = all[&25].clone();
            avg.consolidate(&all[&g], 0.5);
            cases.push((g, "Fast", all[&g].clone()));
            cases.push((g, "Average", avg));
            cases.push((g, "EMA02", slow.clone()));
        }
    }
    cases
}
