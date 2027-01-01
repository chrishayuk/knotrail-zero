//! Ideas: what a player has learned, made into something it can ask about. A
//! pattern asks one question more than the pattern it grew from, and each
//! question is about one cell. A chain of them that earned a large vote becomes
//! a rule here, and a later pattern can ask in one question whether the rule
//! fits near its move, or in how many places a move could go to now.
use super::mind::{exchanged, Ask, Mind};
use super::steady::Rule;
use super::Rules;
use std::collections::HashSet;

/// The questions of a pattern, from the first.
pub fn chain(mind: &Mind, i: u32) -> Rule {
    let p = &mind.patterns[i as usize];
    let mut out = p.parent.map_or(vec![], |q| chain(mind, q));
    out.push(p.ask);
    out
}
/// The same mind with so many ideas more, each followed by the same with the
/// sides exchanged. They are the patterns with the largest votes that ask two
/// to four questions, not all of them about the cell of the move. It plays as
/// before: no pattern asks about the new ideas yet.
pub fn promote<R: Rules>(g: &R, mind: &Mind, most: usize) -> Mind {
    let contents = g.contents().len();
    let key = |rule: &Rule| {
        let sorted = |flip: i8| {
            let mut all: Vec<Ask> = (rule.iter())
                .map(|a| Ask {
                    dx: a.dx * flip,
                    ..*a
                })
                .collect();
            all.sort();
            all.dedup();
            all
        };
        sorted(1).min(sorted(-1))
    };
    let twin = |rule: &Rule| {
        rule.iter()
            .map(|a| exchanged(*a, contents))
            .collect::<Rule>()
    };
    let mut by: Vec<u32> = (0..mind.patterns.len() as u32).collect();
    by.sort_by(|a, b| {
        let w = |i: &u32| mind.patterns[*i as usize].weight.abs();
        w(b).total_cmp(&w(a)).then(a.cmp(b))
    });
    let mut have: HashSet<Rule> = mind.ideas.iter().map(&key).collect();
    let mut out = mind.clone();
    for i in by {
        if out.ideas.len() >= mind.ideas.len() + 2 * most {
            break;
        }
        let rule = key(&chain(mind, i));
        let near = rule.iter().all(|a| (a.dy, a.dx) == (0, 0));
        if !(2..=4).contains(&rule.len()) || near || have.contains(&rule) {
            continue;
        }
        let other = twin(&rule);
        have.extend([rule.clone(), key(&other)]);
        out.ideas.extend([rule, other]);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::super::mind::{Eye, Pattern, Ready, View, CONTENT, IDEA, MARK};
    use super::*;
    use crate::game::C4;
    use crate::rng::Rng;

    fn some(rng: &mut Rng) -> Mind {
        let mut mind = Mind {
            shapes: vec![
                vec![(0, 0), (0, 1), (0, 2), (0, 3)],
                vec![(0, 0), (1, 1), (2, 2), (3, 3)],
            ],
            ..Default::default()
        };
        for i in 0..60u32 {
            let ask = Ask {
                layer: [CONTENT, MARK][rng.below(2)],
                dy: rng.below(5) as i8 - 2,
                dx: rng.below(5) as i8 - 2,
                mask: 1 + rng.below(6) as u32,
            };
            mind.patterns.push(Pattern {
                parent: (i > 5).then(|| rng.below(i as usize) as u32),
                ask,
                weight: rng.unit() - 0.5,
                born: 1,
            });
        }
        mind
    }
    fn boards(rng: &mut Rng) -> Vec<crate::game::State> {
        let (g, mut out, mut moves) = (&C4, vec![], vec![]);
        for _ in 0..40 {
            let mut s = g.start();
            while Rules::outcome(g, &s).is_none() {
                out.push(s);
                Rules::moves(g, &s, &mut moves);
                s = Rules::play(g, &s, moves[rng.below(moves.len())]);
            }
        }
        out
    }
    #[test]
    fn ideas_change_nothing_until_a_pattern_asks_about_them() {
        let (g, mut rng) = (&C4, Rng::of(5, 81, 0));
        let mind = some(&mut rng);
        let more = promote(g, &mind, 4);
        assert_eq!(more.ideas.len(), 8);
        assert_eq!(Mind::from_text(&more.to_text()).unwrap(), more);
        let (a, b) = (Ready::new(g, &mind), Ready::new(g, &more));
        let mut moves = vec![];
        for s in boards(&mut rng) {
            Rules::moves(g, &s, &mut moves);
            assert_eq!(
                a.scores(g, &s, &moves, usize::MAX),
                b.scores(g, &s, &moves, usize::MAX)
            );
        }
    }
    /// A mirrored board has the mirrored layers, and the same counts. And an
    /// idea fits where its questions do.
    #[test]
    fn an_idea_turns_with_the_board() {
        let (g, mut rng) = (&C4, Rng::of(6, 81, 0));
        let mind = promote(g, &some(&mut rng), 4);
        let eye = Eye::new(g, &mind);
        let (n, mut seen) = (g.cells(), 0);
        for s in boards(&mut rng) {
            let mut other = g.start();
            let mut cells = vec![0u8; n];
            g.look(&s, &mut cells);
            // The same stones in mirrored columns, in an order that can be played.
            let stones = cells.iter().filter(|c| **c != 0).count();
            let first = if stones % 2 == 0 { 1 } else { 2 };
            let mut height = [0usize; 7];
            for k in 0..stones {
                let who = if k % 2 == 0 { first } else { 3 - first };
                // Seen by the player to move at the end, so the colours are fixed.
                let col = (0..7).find(|&x| height[x] < 6 && cells[height[x] * 7 + x] == who);
                let Some(x) = col else { break };
                height[x] += 1;
                other = Rules::play(g, &other, (6 - x) as u16);
            }
            let mut back = vec![0u8; n];
            g.look(&other, &mut back);
            if (0..n).any(|c| back[c / 7 * 7 + 6 - c % 7] != cells[c]) {
                continue;
            }
            seen += 1;
            let (mut v, mut w) = (View::default(), View::default());
            eye.see(g, &s, &mut v);
            eye.see(g, &other, &mut w);
            for k in 0..mind.ideas.len() {
                let at = (IDEA as usize + 2 * k) * (n + 1);
                for c in 0..n {
                    assert_eq!(v.0[at + c], w.0[at + c / 7 * 7 + 6 - c % 7]);
                }
                assert_eq!(v.0[at + n + 1], w.0[at + n + 1]);
                let fits = |c: usize| {
                    mind.ideas[k]
                        .iter()
                        .all(|a| a.mask >> v.0[eye.index(a.layer, a.dy, a.dx, c as u16)] & 1 == 1)
                };
                for c in (0..n).filter(|&c| fits(c)) {
                    assert_eq!(v.0[at + c], 1);
                }
            }
        }
        assert!(seen > 100);
    }
    #[test]
    fn exchanged_twice_is_the_same() {
        let mut rng = Rng::of(7, 81, 0);
        for _ in 0..500 {
            let a = Ask {
                layer: rng.below(16) as u8,
                dy: 0,
                dx: 1,
                mask: rng.below(32) as u32,
            };
            assert_eq!(exchanged(exchanged(a, 3), 3), a);
        }
    }
}
