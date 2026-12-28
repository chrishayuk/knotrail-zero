//! Flat Monte Carlo at disagreements only. No oracle in this module.
use super::*;
const BUDGETS: [usize; 7] = [0, 1, 4, 8, 16, 32, 100];
fn simulate(a: &Suite, l: &Learned, start: State, decision: (u8, usize), rng: &mut Rng) -> f64 {
    let (m, owner) = decision;
    let mut players = [owner, NONE];
    let mut x = C4.play(&start, m);
    let mut side = 1;
    loop {
        if let Some(z) = C4.outcome(&x) {
            return if z == 0. { 0.5 } else { f64::from(side == 1) };
        }
        let (m, k) = if side == 1 && rng.below(5) == 0 {
            let legal = C4.moves(&x);
            (legal.m[rng.below(legal.n as usize)], NONE)
        } else {
            l.act(a, x, players[side], FULL)
        };
        players[side] = k;
        x = C4.play(&x, m);
        side ^= 1
    }
}
fn search(a: &Suite, l: &Learned, x: State, k: usize, n: usize) -> (u8, usize, bool) {
    let old = a.bank.old.select(&a.bank.dict, &C4, &x);
    let mut rows = a.bank.choices(x);
    let (m, next) = l.pick(&a.rules[4], &rows, old, k, FULL);
    if rows.len() == 1 || n == 0 {
        return (m, next, false);
    }
    let first = rows.iter().position(|c| c.m == m).unwrap();
    rows.swap(0, first);
    let actions: Vec<_> = rows
        .iter()
        .map(|c| (c.m, l.next(c, k, old, FULL)))
        .collect();
    let mut scores = [0.5; 5];
    scores[0] = 0.6;
    let mut counts = [0; 5];
    // One pseudo-observation per move mildly favours the direct choice.
    let mut rng = Rng::of(1836001 + k as u64, x.mine, x.theirs);
    for step in 0..n {
        let i = step % actions.len();
        scores[i] += simulate(a, l, x, actions[i], &mut rng);
        counts[i] += 1;
    }
    let mut best = 0;
    for i in 1..actions.len() {
        if scores[i] * f64::from(counts[best] + 1) > scores[best] * f64::from(counts[i] + 1) {
            best = i
        }
    }
    (actions[best].0, actions[best].1, true)
}
pub(super) fn curve(d: &Dirs, threads: usize) {
    let key = 1836002;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(
        d,
        "curve",
        "seed budget wins draws losses calls searched cpu_us",
    );
    for seed in ALL {
        let a = Suite::new(&previous(), seed);
        let l = Learned::load(&path(d, "middle", seed, 1000), a.bank.width());
        for n in BUDGETS {
            let data = games(&openings[..160], threads, key, |x, k| {
                search(&a, &l, x, k, n)
            });
            let sum = |j: usize| data.iter().map(|r| r.0[j]).sum::<usize>();
            let cost = data.iter().map(|r| r.1).sum::<f64>() * 1e6 / sum(3) as f64;
            writeln!(
                out,
                "{seed} {n} {} {} {} {} {} {cost:.5}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6)
            )
            .unwrap();
            out.flush().unwrap()
        }
    }
}
pub(super) fn play(d: &Dirs, args: &[String]) {
    let seed = arg(args, "seed", 101);
    let a = Suite::new(&previous(), seed);
    let l = Learned::load(&path(d, "middle", seed, 1000), a.bank.width());
    let mut x = C4.start();
    for c in arg(args, "moves", String::new()).bytes() {
        assert!((b'1'..=b'7').contains(&c) && C4.moves(&x).as_slice().contains(&(c - b'1')));
        x = C4.play(&x, c - b'1');
        assert!(C4.outcome(&x).is_none())
    }
    let k = arg(args, "memory", NONE);
    assert!(k == NONE || k < 36 && k % 6 < 5);
    let budget = arg(args, "budget", 0);
    assert!(BUDGETS.contains(&budget));
    let (m, next, used) = search(&a, &l, x, k, budget);
    println!(
        "column {} memory {next} owner {} intention {} simulations {}",
        m + 1,
        next % 6,
        plan(next),
        budget * usize::from(used)
    );
}
