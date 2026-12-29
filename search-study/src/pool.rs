//! Matched pool experiment. The clock includes the selection model.
use super::*;
type Forest = Vec<Vec<[f64; 5]>>;
fn load() -> Forest {
    let source = fs::read_to_string("search-study/iii/records/think/clock.model").unwrap();
    let mut lines = source.lines();
    let mut trees = vec![];
    while let Some(size) = lines.next() {
        trees.push(
            (0..size.parse::<usize>().unwrap())
                .map(|_| {
                    let mut fields = lines.next().unwrap().split_whitespace();
                    std::array::from_fn(|_| fields.next().unwrap().parse().unwrap())
                })
                .collect(),
        );
    }
    assert_eq!(trees.len(), 32);
    trees
}
fn predict(model: &Forest, x: &[f64; 18]) -> f64 {
    model
        .iter()
        .map(|tree| {
            let mut node = 0;
            loop {
                let [feature, threshold, left, right, pred] = tree[node];
                if feature < 0. {
                    break pred;
                }
                let value = x[feature as usize] as f32 as f64;
                node = if value <= threshold {
                    left as usize
                } else {
                    right as usize
                }
            }
        })
        .sum::<f64>()
        / model.len() as f64
}
pub(super) fn experiment() {
    MODE.set(2);
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let forest = load();
    let input: Vec<_> = io::stdin().lock().lines().map(Result::unwrap).collect();
    assert_eq!(input.len(), 2048);
    let mut direct = Engine::new(Role::Direct);
    for (b, block) in input.chunks(32).enumerate() {
        let states: Vec<_> = block.iter().map(|x| parse(x).unwrap()).collect();
        for rot in 0..4 {
            let method = (rot + b) % 4;
            let start = cpu();
            let mut rng = Rng::of(421060, b as u64, 0);
            let mut queue = Vec::new();
            let mut jobs = Vec::new();
            for (i, &s) in states.iter().enumerate() {
                let z = direct.decide(s, 0, || false);
                let mut t = tree::Search::new(
                    C4,
                    s,
                    tree::Leaf::Ordered(&v, &p),
                    tree::Config::new(1000),
                    Rng::new(0),
                );
                let (x, first, unstable) = prefix(&mut t, &z, block[i].len());
                let score = match method {
                    0 | 1 => 0.,
                    2 => unstable as u8 as f64,
                    _ => predict(&forest, &x),
                };
                queue.push((score, rng.draw(), i));
                jobs.push((t, z, first, false));
            }
            queue.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
            let prefix_us = cpu() - start;
            let limit = if method == 0 { 32 } else { 4 };
            for (j, &(_, _, i)) in queue.iter().take(limit).enumerate() {
                let (t, _, _, extend) = &mut jobs[i];
                *extend = true;
                let end = start + prefix_us + (96000. - prefix_us) * (j + 1) as f64 / limit as f64;
                while cpu() < end {
                    for _ in 0..4 {
                        t.simulate()
                    }
                }
            }
            let actions: Vec<_> = jobs
                .into_iter()
                .map(|(t, z, a, ext)| (a, pick(&rank(&t, &z.scores), z.action), ext, t.sims))
                .collect();
            let elapsed = cpu() - start;
            for (i, (a, chosen, ext, n)) in actions.into_iter().enumerate() {
                let s = states[i];
                let value: i32 = (0..6)
                    .map(|rep| {
                        let seed = if rep == 0 {
                            0
                        } else {
                            Rng::of(420011, s.mine ^ s.theirs, rep).draw()
                        };
                        outcome(s, chosen, seed, &mut direct)
                    })
                    .sum();
                println!(
                    "{b} {method} {:.2} {} {a} {chosen} {} {n} {value}",
                    elapsed, block[i], ext as u8
                );
            }
        }
    }
}
