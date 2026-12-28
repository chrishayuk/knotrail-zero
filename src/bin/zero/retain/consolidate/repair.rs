//! A separate intervention on historical self-play, with no examination input.
use super::*;
use crate::{args::load_mind, teachers::canonical};
use knotrail_zero::{
    mcts::{Config, Leaf, Search},
    strategy::{verify, verify_with_limit},
};
use std::collections::HashSet;

pub(super) fn pick(p: &Player, s: State) -> u8 {
    p.choose(&C4, &s, &mut Rng::new(0))
}
fn fork(old: &Player, mut s: State, line: &str) -> State {
    for (i, digit) in line.bytes().enumerate() {
        let m = digit - b'1';
        if i % 2 == 0 && pick(old, s) != m {
            return s;
        }
        s = C4.play(&s, m);
    }
    unreachable!("a refutation of the current player must diverge from a proven win")
}
pub(super) fn rehearsal(m: &Mind, roots: &[State], seed: u64) -> Mind {
    let mut r = Rng::of(seed, 1_100_050, 0);
    let mut candidate = m.clone();
    let (model, policy) = (m.model.compile(&C4), m.policy.compile(&C4));
    for _ in 0..5 {
        let batch: Vec<_> = (0..64)
            .map(|_| {
                let s = roots[r.below(roots.len())];
                let mut search = Search::new(
                    C4,
                    s,
                    Leaf::Ordered(&model, &policy),
                    Config::new(64),
                    Rng(r.draw()),
                );
                search.run();
                let mv = search.moves();
                let total: u32 = mv.iter().map(|x| x.1).sum();
                assert!(total > 0);
                let share = mv
                    .iter()
                    .map(|x| f64::from(x.1) / f64::from(total))
                    .collect();
                let (action, value) = search.best();
                Event {
                    lesson: Lesson { s, share },
                    value,
                    action,
                    lost: false,
                }
            })
            .collect();
        fit(&mut candidate, &batch, None, r.draw());
    }
    candidate
}
pub(super) fn run(Dirs { work, out }: &Dirs, threads: usize) {
    let mut cases = fs::File::create(format!("{out}/defences.txt")).unwrap();
    writeln!(cases, "seed mine theirs before witness split").unwrap();
    let mut log = fs::File::create(format!("{out}/repair.txt")).unwrap();
    writeln!(log,"seed method train_fail train_fixed other_fail other_fixed other_kept other_lost wins draws losses private").unwrap();
    for seed in 1..=3 {
        let dir = format!("{work}/S4-{seed}-100");
        let m = load_mind(&format!("{dir}/100-slow.model"));
        let old = direct(&start(seed).policy);
        let current = direct(&m.policy);
        let mut book = Evaluator::open(Path::new(&format!("{dir}/history.knotrail"))).unwrap();
        let tip = book.tip;
        assert_eq!(book.mind(tip).unwrap(), m);
        let mut seen = HashSet::new();
        let mut train = vec![];
        let mut losses = vec![];
        let mut divergent = vec![];
        let mut other = vec![];
        let mut k = 0;
        for row in fs::read_to_string(format!("{dir}/boards")).unwrap().lines() {
            let (a, b) = row.split_once(' ').unwrap();
            let s = State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            };
            if !seen.insert(canonical(s)) {
                continue;
            }
            let (out, n, _) = verify_with_limit(s, |_, t| pick(&old, t), 1024);
            if out != 'W' || n < 2 {
                continue;
            }
            let (before, _, line) = verify(s, |_, t| pick(&current, t));
            assert_ne!(before, '?');
            let split = k % 2;
            k += 1;
            writeln!(
                cases,
                "{seed} {} {} {before} {line} {split}",
                s.mine, s.theirs
            )
            .unwrap();
            if split == 0 {
                train.push(s);
                if before == 'F' {
                    losses.push(s);
                    divergent.push(fork(&old, s, &line));
                }
            } else {
                other.push((s, before))
            }
        }
        let all: HashSet<_> = train
            .iter()
            .chain(&divergent)
            .copied()
            .map(canonical)
            .collect();
        other.retain(|&(s, _)| !all.contains(&canonical(s)));
        for (name, roots) in [
            ("uniform", &train),
            ("refuted", &losses),
            ("divergence", &divergent),
        ] {
            let next = rehearsal(&m, roots, seed);
            let pin = book.trial_mind(&next).unwrap();
            assert_eq!(book.tip, tip);
            let private = book.mind(pin).unwrap();
            assert_eq!(private, next);
            save(&dir, 100, name, &private);
            let p = direct(&private.policy);
            let won = |s| {
                let result = verify(s, |_, t| pick(&p, t)).0;
                assert_ne!(result, '?');
                result == 'W'
            };
            let fixed = losses.iter().filter(|&&s| won(s)).count();
            let mut stats = [0; 4];
            for &(s, before) in &other {
                let i = if before == 'F' { 0 } else { 2 };
                stats[i] += 1;
                if won(s) == (before == 'F') {
                    stats[i + 1] += 1
                }
            }
            let score = play_match(&C4, &p, &Player::rollout(100), 2401, 4, 1_100_051, threads);
            let [a, b, c, d] = stats;
            writeln!(
                log,
                "{seed} {name} {} {fixed} {a} {b} {c} {d} {} {} {} {}",
                losses.len(),
                score.wins,
                score.draws,
                score.losses,
                hex(&pin)
            )
            .unwrap();
        }
        let s = play_match(
            &C4,
            &current,
            &Player::rollout(100),
            2401,
            4,
            1_100_051,
            threads,
        );
        let a = other.iter().filter(|x| x.1 == 'F').count();
        writeln!(
            log,
            "{seed} unchanged {} 0 {a} 0 {} 0 {} {} {} -",
            losses.len(),
            other.len() - a,
            s.wins,
            s.draws,
            s.losses
        )
        .unwrap();
    }
}
