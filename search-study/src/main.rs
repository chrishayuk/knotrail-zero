use game::{State, C4};
use knotrail_zero::{dump, game, mind::Mind, model, policy, rng};
use std::{
    cell::{Cell, RefCell},
    io::{self, BufRead},
};
use zero_iii::{parse, Engine, Role};
#[allow(dead_code)]
mod tree {
    include!(concat!(env!("OUT_DIR"), "/study.rs"));
}
thread_local! {
 static MODE:Cell<u8>=const{Cell::new(0)};
 static DIRECT:RefCell<Engine>=RefCell::new(Engine::new(Role::Direct));
 static WEIGHTS:RefCell<Vec<f64>>=const{RefCell::new(Vec::new())};
}
fn scores(s: &State) -> [f32; 7] {
    DIRECT.with_borrow_mut(|e| e.scores(s, true))
}
fn prior(s: &State, d: usize, chance: &[f64]) -> Option<[f64; 7]> {
    let m = MODE.get();
    if m == 1
        || (d > 0
            && !matches!(m, 3 | 6)
            && !(m == 4 && d <= 2)
            && !(m == 7 && chance.iter().all(|&p| p < 0.5)))
    {
        return None;
    }
    let z = scores(s);
    let mut p = [f64::NEG_INFINITY; 7];
    for &a in C4.moves(s).as_slice() {
        p[a as usize] = 4. * z[a as usize] as f64;
    }
    policy::softmax(&mut p);
    Some(p)
}
fn features(s: &State, v: f64) -> [f64; 10] {
    let z = scores(s);
    let mut top = f64::NEG_INFINITY;
    let mut next = top;
    let mut n = 0.;
    for &a in C4.moves(s).as_slice() {
        let x = z[a as usize] as f64;
        if x.is_finite() {
            n += 1.;
        }
        if x > top {
            next = top;
            top = x;
        } else if x > next {
            next = x;
        }
    }
    let phase = (s.mine | s.theirs).count_ones() as f64 / 42.;
    let gap = (top - next).tanh();
    [
        1.,
        v,
        phase,
        top.tanh(),
        gap,
        n / 7.,
        v * phase,
        phase * gap,
        v * gap,
        v * v * v,
    ]
}
fn evaluate(s: &State, v: f64) -> f64 {
    if !matches!(MODE.get(), 5 | 6) {
        return v;
    }
    let f = features(s, v);
    WEIGHTS.with_borrow(|w| {
        w.iter()
            .zip(f)
            .map(|(a, b)| a * b)
            .sum::<f64>()
            .clamp(-1., 1.)
    })
}
fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut t) },
        0
    );
    t.tv_sec as f64 * 1e6 + t.tv_nsec as f64 / 1e3
}
mod ablate;
mod autonomy;
mod relations;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args[1] == "ablate" {
        return ablate::run(&args[2]);
    }
    if args[1] == "relations" {
        return relations::run(&args[2..]);
    }
    if args[1] == "iii" {
        return autonomy::run(&args[2..]);
    }
    let m: u8 = args[1].parse().unwrap();
    MODE.set(m);
    if matches!(m, 5 | 6) {
        let w: Vec<f64> = std::fs::read_to_string("search-study/data/value.txt")
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        assert_eq!(w.len(), 10);
        WEIGHTS.set(w);
    }
    let mind = Mind::from_text(include_str!("../../results/championship/guided.model")).unwrap();
    let (v, p) = (mind.model.compile(&C4), mind.policy.compile(&C4));
    let mut direct = Engine::new(Role::Direct);
    let mut rng = rng::Rng::new(31720);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (budget, seq) = line.split_once(' ').unwrap_or(("0", &line));
        let mut s = parse(seq).unwrap();
        if m == 0 {
            let mut rows = Vec::new();
            while C4.outcome(&s).is_none() {
                rows.push(features(&s, v.value(&s)));
                let moves = C4.moves(&s);
                let a = if rng.below(8) == 0 {
                    moves.as_slice()[rng.below(moves.as_slice().len())]
                } else {
                    direct.decide(s, 0, || false).action
                };
                s = C4.play(&s, a);
            }
            let mut y = C4.outcome(&s).unwrap();
            for f in rows.iter().rev() {
                y = -y;
                for a in f {
                    print!("{a} ");
                }
                println!("{y}");
            }
            continue;
        }
        let us: f64 = budget.parse().unwrap();
        let start = cpu();
        let z = direct.decide(s, 0, || false);
        let mut t = tree::Search::new(
            C4,
            s,
            tree::Leaf::Ordered(&v, &p),
            tree::Config::new(1000),
            rng::Rng::new(0),
        );
        let pick = |t: &tree::Search| {
            if m == 1 {
                return t.best().0;
            }
            let mut best = (z.action, 0, f64::NEG_INFINITY);
            for (a, n, q) in t.moves() {
                if z.scores[a as usize].is_finite()
                    && n > 0
                    && (n > best.1 || n == best.1 && q > best.2)
                {
                    best = (a, n, q);
                }
            }
            best.0
        };
        if line.contains(' ') {
            loop {
                t.simulate();
                if cpu() - start >= us {
                    break;
                }
            }
            let action = pick(&t);
            let simulations = t.sims;
            drop(t);
            println!("{} {} {}", action, simulations, cpu() - start);
        } else {
            print!("{}", z.action);
            for count in [1, 10, 30, 100, 1000] {
                while t.sims < count {
                    t.simulate();
                }
                print!("{}", pick(&t));
            }
            println!();
        }
    }
}

#[cfg(test)]
mod tests;
