//! One player out of several. Patterns that they share become one, and the votes
//! are added, so the new player says what they say together.
use super::mind::{Ask, Mind, Ready};
use super::Rules;
use crate::rng::Rng;
use std::collections::HashMap;

/// How far apart the scores of the moves of a board are, on average.
fn spread<R: Rules>(g: &R, mind: &Mind) -> f64 {
    let (ready, mut moves) = (Ready::new(g, mind), vec![]);
    let (mut sum, mut count) = (0.0, 0.0);
    for game in 0..200 {
        let (mut rng, mut s) = (Rng::of(1, 61, game), g.start());
        while g.outcome(&s).is_none() {
            g.moves(&s, &mut moves);
            if moves.len() > 1 {
                let v = ready.scores(g, &s, &moves, usize::MAX);
                let n = v.len() as f64;
                let mean = v.iter().sum::<f64>() / n;
                sum += (v.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / n).sqrt();
                count += 1.0;
            }
            s = g.play(&s, moves[rng.below(moves.len())]);
        }
    }
    sum / count
}
/// All players weigh the same, whatever the size of their votes. The patterns of
/// the first keep their places, so the new one follows from it. None if they
/// have not found the same shapes and rules, since a question means another
/// thing then.
pub fn join<R: Rules>(g: &R, all: &[Mind]) -> Option<Mind> {
    let first = all.first()?;
    let size = spread(g, first);
    let mut out = Mind {
        patterns: vec![],
        ..first.clone()
    };
    let mut have: HashMap<(Option<u32>, Ask), u32> = HashMap::new();
    for mind in all {
        if (&mind.shapes, &mind.steady, &mind.ideas) != (&first.shapes, &first.steady, &first.ideas)
        {
            return None;
        }
        let part = size / spread(g, mind) / all.len() as f64;
        let mut to = vec![];
        for p in &mind.patterns {
            let parent = p.parent.map(|q| to[q as usize]);
            let next = out.patterns.len() as u32;
            let id = *have.entry((parent, p.ask)).or_insert(next);
            if id == next {
                let mut new = *p;
                (new.parent, new.weight) = (parent, 0.0);
                out.patterns.push(new);
            }
            out.patterns[id as usize].weight += part * p.weight;
            to.push(id);
        }
    }
    Some(out)
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::super::mind::{Pattern, CONTENT};
    use super::*;

    fn some(seed: u64) -> Mind {
        let mut rng = Rng::new(seed);
        let mut mind = Mind::default();
        for i in 0..60 {
            let ask = Ask {
                layer: CONTENT,
                dy: rng.below(3) as i8 - 1,
                dx: rng.below(3) as i8 - 1,
                mask: 1 + rng.below(14) as u32,
            };
            let parent =
                (i > 5 && rng.below(2) == 0).then(|| rng.below(mind.patterns.len()) as u32);
            if mind
                .patterns
                .iter()
                .all(|p| (p.parent, p.ask) != (parent, ask))
            {
                let weight = rng.unit() - 0.5;
                mind.patterns.push(Pattern {
                    parent,
                    ask,
                    weight,
                    born: 1,
                });
            }
        }
        mind
    }
    #[test]
    fn together_they_say_the_sum() {
        let g = &Othello;
        let (a, b) = (some(1), some(2));
        let both = join(g, &[a.clone(), b.clone()]).unwrap();
        assert!(both.patterns.len() < a.patterns.len() + b.patterns.len());
        let same = |(x, y): (&Pattern, &Pattern)| (x.parent, x.ask) == (y.parent, y.ask);
        assert!(a.patterns.iter().zip(&both.patterns).all(same));
        let part = spread(g, &a) / spread(g, &b);
        let (x, y, z) = (Ready::new(g, &a), Ready::new(g, &b), Ready::new(g, &both));
        let (mut s, mut moves, mut rng) = (g.start(), vec![], Rng::new(3));
        while g.outcome(&s).is_none() {
            g.moves(&s, &mut moves);
            let of = |r: &Ready| r.scores(g, &s, &moves, 8);
            for ((x, y), z) in of(&x).iter().zip(of(&y)).zip(of(&z)) {
                assert!(((x + part * y) / 2.0 - z).abs() < 1e-9);
            }
            s = g.play(&s, moves[rng.below(moves.len())]);
        }
    }
}
