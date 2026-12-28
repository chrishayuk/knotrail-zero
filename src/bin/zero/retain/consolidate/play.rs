//! Generate search experience from rules and previous minds alone.
use super::*;
use knotrail_zero::{
    mcts::{Config, Leaf, Search},
    starts::{starts, Kind},
};

#[derive(Clone)]
pub(super) struct Event {
    pub lesson: Lesson,
    pub value: f64,
    pub lost: bool,
    pub action: u8,
}

// Branch where the current side lost in a completed episode. Never supply
// a desired action, value or answer from the old game to the new search.
fn alternative(pool: &[Event], r: &mut Rng) -> Option<State> {
    if pool.is_empty() {
        return None;
    }
    let offset = r.below(pool.len());
    for e in pool
        .iter()
        .cycle()
        .skip(offset)
        .take(pool.len())
        .filter(|e| e.lost)
    {
        let s = e.lesson.s;
        let mut choices = vec![];
        for &m in C4.moves(&s).as_slice() {
            if m != e.action {
                let t = C4.play(&s, m);
                if C4.outcome(&t).is_none() {
                    choices.push(t)
                }
            }
        }
        if !choices.is_empty() {
            return Some(choices[r.below(choices.len())]);
        }
    }
    None
}
pub(super) fn collect(
    arm: &str,
    fast: &Mind,
    slow: &Mind,
    past: &Mind,
    key: u64,
    count: usize,
    dream: Option<&[Event]>,
) -> (Vec<Event>, usize) {
    let (fm, fp) = (fast.model.compile(&C4), fast.policy.compile(&C4));
    let (sm, sp) = (slow.model.compile(&C4), slow.policy.compile(&C4));
    let (hm, hp) = (past.model.compile(&C4), past.policy.compile(&C4));
    let f = Leaf::Ordered(&fm, &fp);
    let s = Leaf::Ordered(&sm, &sp);
    let h = Leaf::Ordered(&hm, &hp);
    episodes(key, count, dream, |episode, turn, _| {
        let sides = match arm {
            "C3" => [s, s],
            "C4" => {
                if episode % 2 == 0 {
                    [f, s]
                } else {
                    [s, f]
                }
            }
            "C5" => [[f, h], [s, f], [h, s], [h, f], [f, s], [s, h]][(episode % 6) as usize],
            "C6" => [Leaf::Ordered(&fm, &sp); 2],
            _ => [f, f],
        };
        sides[turn % 2]
    })
}
pub(super) fn episodes<'a>(
    key: u64,
    count: usize,
    dream: Option<&[Event]>,
    prior: impl Fn(u64, usize, State) -> Leaf<'a>,
) -> (Vec<Event>, usize) {
    let mut out = Vec::with_capacity(count);
    let mut episode = 0;
    let mut branches = 0;
    while out.len() < count {
        let mut r = Rng::of(key, 73, episode);
        let mut state = match dream.and_then(|p| alternative(p, &mut Rng::of(key, 76, episode))) {
            Some(t) => {
                branches += 1;
                t
            }
            None => starts(&C4, Kind::Random, &[], 1, r.draw())[0],
        };
        let start = out.len();
        while out.len() < count && C4.outcome(&state).is_none() {
            let mut tree = Search::new(
                C4,
                state,
                prior(episode, out.len() - start, state),
                Config::new(64),
                Rng(r.draw()),
            );
            tree.run();
            let visits = tree.moves();
            let total: u32 = visits.iter().map(|x| x.1).sum();
            assert!(total > 0);
            let mut n = r.below(total as usize) as u32;
            let action = visits
                .iter()
                .find(|x| {
                    if n < x.1 {
                        true
                    } else {
                        n -= x.1;
                        false
                    }
                })
                .unwrap()
                .0;
            let share = visits
                .iter()
                .map(|x| f64::from(x.1) / f64::from(total))
                .collect();
            out.push(Event {
                lesson: Lesson { s: state, share },
                value: tree.best().1,
                lost: false,
                action,
            });
            state = C4.play(&state, action);
        }
        if let Some(mut z) = C4.outcome(&state) {
            for e in out[start..].iter_mut().rev() {
                z = -z;
                e.lost = z < 0.;
                e.value = (e.value + z) * 0.5;
            }
        }
        episode += 1;
    }
    (out, branches)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_dream_branches_from_a_loss_and_changes_the_recorded_move() {
        let s = C4.start();
        let mut event = Event {
            lesson: Lesson {
                s,
                share: vec![1. / 7.; 7],
            },
            lost: false,
            action: 0,
            value: 0.,
        };
        let mut r = Rng::new(0);
        assert_eq!(alternative(std::slice::from_ref(&event), &mut r), None);
        event.lost = true;
        let t = alternative(&[event], &mut r).unwrap();
        assert!((1..7).any(|mv| C4.play(&s, mv) == t));
    }
}
