//! Select one entire historical player before search. Training signals are
//! paired outcomes after a single search decision by each player.
use super::*;
use knotrail_zero::{arena::shuffled_openings, model::Compiled};
struct Expert {
    policy: CompiledPolicy,
    value: Compiled,
    search: Player,
}
impl Expert {
    fn new(m: &Mind) -> Self {
        Self {
            policy: m.policy.compile(&C4),
            value: m.model.compile(&C4),
            search: m.player(&C4, 300),
        }
    }
    fn describe(&self, s: State) -> (f64, f64, usize) {
        let mut prob: Vec<_> = C4
            .moves(&s)
            .as_slice()
            .iter()
            .map(|&m| self.policy.raw(&s, C4.landing(&s, m)))
            .collect();
        softmax(&mut prob);
        let i = first(&prob);
        (self.value.value(&s), prob[i], i)
    }
}
fn inputs(a: &Expert, b: &Expert, s: State) -> Features {
    let (v, x, i) = a.describe(s);
    let (u, y, j) = b.describe(s);
    [
        1.,
        v,
        u,
        x,
        y,
        (u - v).abs(),
        (y - x).abs(),
        f64::from(i != j),
        C4.ply(&s) as f64 / 42.,
        C4.moves(&s).n as f64 / 7.,
    ]
}
fn finish(s: State, m: u8, p: &Player) -> f64 {
    let mut after = C4.play(&s, m);
    let mut sign = -1.;
    let mut r = Rng::new(0);
    while C4.outcome(&after).is_none() {
        after = C4.play(&after, p.choose(&C4, &after, &mut r));
        sign = -sign;
    }
    sign * C4.outcome(&after).unwrap()
}
const TRAIN: usize = 4096;
const CHECK: usize = 2048;
const GAMES: usize = 500;
pub fn select(args: &[String]) {
    let dir = ConfigDir::new(args);
    let mut log = assess::writer(
        &dir.out,
        "selection",
        "seed arm wins draws losses early_moves total_moves",
    );
    let mut models=assess::writer(&dir.out,"selectors","seed bias old_value new_value old_confidence new_confidence value_gap confidence_gap disagree ply legal");
    for seed in 1..=3 {
        let load = |name: &str| {
            crate::args::load_mind(&format!("results/context/models/{seed}-{name}.model"))
        };
        let a = Expert::new(&load("early"));
        let b = Expert::new(&load("late"));
        let average = load("average");
        let opponent = average.player(&C4, 300);
        let rollout = direct(&average.policy);
        let mut seen = HashSet::new();
        let probes = probes(984_200 + seed, &mut seen, TRAIN + CHECK);
        assert_eq!(probes.len(), TRAIN + CHECK);
        let rows = par::map(&probes, dir.threads, |i, &s| {
            let mut rng = Rng::of(984_204, seed, i as u64);
            let left = a.search.choose(&C4, &s, &mut rng.clone());
            let right = b.search.choose(&C4, &s, &mut rng);
            let x = inputs(&a, &b, s);
            let y = finish(s, left, &rollout) - finish(s, right, &rollout);
            (x, y, left, right)
        });
        let training: Vec<_> = rows[..TRAIN]
            .iter()
            .filter(|r| r.2 != r.3)
            .map(|r| (r.0, r.1))
            .collect();
        let w = rank::ridge(&training);
        writeln!(models, "{seed} {}", fields(&w)).unwrap();
        let mut probes_log = assess::writer(
            &dir.out,
            &format!("select-{seed}"),
            "sample mine theirs early_move late_move predicted_difference observed_difference",
        );
        for (i, (x, y, l, r)) in rows.iter().enumerate() {
            let s = probes[i];
            writeln!(
                probes_log,
                "{i} {} {} {l} {r} {} {y}",
                s.mine,
                s.theirs,
                rank::dot(x, &w)
            )
            .unwrap()
        }
        let openings = shuffled_openings(&C4, 4, 984_205);
        for arm in ["Early", "Late", "Select"] {
            let scores = par::map(&openings[..GAMES / 2], dir.threads, |i, line| {
                let mut counts = [0usize; 5];
                for j in 0..2 {
                    let mut s = line.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
                    let mut mine = j == 0;
                    let mut rng = Rng::of(984_205, 2, (2 * i + j) as u64);
                    while C4.outcome(&s).is_none() {
                        let p = if mine {
                            let use_old = match arm {
                                "Early" => true,
                                "Late" => false,
                                _ => rank::dot(&inputs(&a, &b, s), &w) > 0.,
                            };
                            counts[3] += use_old as usize;
                            counts[4] += 1;
                            if use_old {
                                &a.search
                            } else {
                                &b.search
                            }
                        } else {
                            &opponent
                        };
                        s = C4.play(&s, p.choose(&C4, &s, &mut rng));
                        mine = !mine;
                    }
                    let result = C4.outcome(&s).unwrap() * if mine { 1. } else { -1. };
                    counts[(1. - result) as usize] += 1;
                }
                counts
            });
            let mut totals = [0usize; 5];
            for row in scores {
                for (n, v) in totals.iter_mut().zip(row) {
                    *n += v
                }
            }
            let [wins, draws, losses, old, total] = totals;
            writeln!(log, "{seed} {arm} {wins} {draws} {losses} {old} {total}").unwrap();
            log.flush().unwrap()
        }
        println!("selector {seed} complete");
    }
}
