//! Interpret an acquired conditional program as an admissible set.
//! Separate research process. No successor observation in a Direct decision.
use knotrail_zero::{
    game::{State, C4},
    mind::Mind,
};
use std::io::{self, BufRead};
#[allow(dead_code)]
#[path = "relations/branch.rs"]
mod branch;
#[allow(dead_code)]
#[path = "relations/fit.rs"]
mod fit;
#[allow(dead_code)]
#[path = "relations/miner.rs"]
mod miner;
#[allow(dead_code)]
#[path = "relations/observe.rs"]
mod observe;
#[allow(dead_code)]
#[path = "relations/player.rs"]
mod player;
#[allow(dead_code)]
#[path = "relations/rules.rs"]
mod rules;

fn board(line: &str) -> State {
    line.bytes()
        .fold(State::default(), |s, x| C4.play(&s, x - b'0'))
}

fn restrict(base: [f64; 7], permitted: Option<[f32; 7]>, mode: &str) -> [f32; 7] {
    let mut best = None;
    for c in 0..7 {
        if !base[c].is_finite() {
            continue;
        }
        if mode != "plain" && permitted.is_some_and(|m| !m[c].is_finite()) {
            continue;
        }
        let score = if mode == "return" && permitted.is_some() {
            0.0
        } else {
            base[c]
        };
        if best.is_none_or(|(_, old)| score > old) {
            best = Some((c, score));
        }
    }
    let selected = best.unwrap().0;
    std::array::from_fn(|i| f32::from(i == selected))
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let mode = &args[5];
    assert!(matches!(mode.as_str(), "plain" | "filter" | "return"));
    let mut student = (args[2] != "direct").then(|| player::Player::open(&args[2]));
    let prior = student.is_none().then(|| {
        Mind::from_text(include_str!("../results/championship/direct.model"))
            .unwrap()
            .policy
            .compile(&C4)
    });
    let patterns: Vec<_> = args[3]
        .split('/')
        .map(|v| u64::from_str_radix(v, 16).unwrap())
        .collect();
    let layout = observe::Layout::new("spread", &patterns);
    let program = rules::Rules::load(&args[4]);
    let mut view = layout.view();
    let decide = |s: &State| {
        let scores = match student.as_mut() {
            Some(policy) => policy.predict(s, "share").map(f64::from),
            None => {
                let mut y = [f64::NEG_INFINITY; 7];
                for &c in C4.moves(s).as_slice() {
                    y[c as usize] = prior.as_ref().unwrap().raw(s, C4.landing(s, c));
                }
                y
            }
        };
        let permitted = if mode == "plain" {
            None
        } else {
            program.run(&layout, s, &mut view)
        };
        restrict(scores, permitted, mode)
    };
    if args[1] == "verify" {
        let select = std::cell::RefCell::new(decide);
        for line in io::stdin().lock().lines() {
            let line = line.unwrap();
            let (status, n, path) = knotrail_zero::strategy::verify(board(&line), |_, s| {
                player::choose(select.borrow_mut()(&s))
            });
            println!("{line} {status} {n} {path}");
        }
    } else {
        player::serve(&args[1], decide)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_acceptance_sets_retain_eligible_best_and_mask_ineligible_scores() {
        let base = [1., 2., 5., 5., 3., 0., 4.];
        for mask in 1..128 {
            let ok = std::array::from_fn(|i| {
                if mask & (1 << i) > 0 {
                    1.
                } else {
                    f32::NEG_INFINITY
                }
            });
            let c = player::choose(restrict(base, Some(ok), "filter")) as usize;
            assert!(ok[c].is_finite());
            for j in 0..7 {
                if ok[j].is_finite() {
                    assert!(base[c] > base[j] || (base[c] == base[j] && c <= j));
                }
            }
            if mask & 4 != 0 {
                assert_eq!(c, 2);
            }
            assert_eq!(player::choose(restrict(base, None, "filter")), 2);
        }
    }
}
