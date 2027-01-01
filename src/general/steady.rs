//! What never changes again. A rule is a list of questions around a piece, and
//! a piece that it fits keeps its owner to the end of the game. The evidence is
//! games only: which pieces did change hands later. A question can be about what
//! earlier rules say of the cells nearby, so the rules run until nothing is
//! added. In a game where no piece ever changes there is nothing to learn.
use super::mind::{Ask, CONTENT, STEADY};
use super::{Cell, Rules};
use crate::par;
use crate::rng::Rng;

pub type Rule = Vec<Ask>;

/// The same contents with the sides exchanged: they come in pairs.
fn other(code: u32) -> u32 {
    match code {
        0 => 0,
        c => ((c - 1) ^ 1) + 1,
    }
}
fn turned(mask: u32, answers: usize) -> u32 {
    (0..answers as u32)
        .filter(|&c| mask >> c & 1 == 1)
        .map(|c| {
            1 << if c as usize == answers - 1 {
                c
            } else {
                other(c)
            }
        })
        .sum()
}
/// A rule at one cell in one image: where it looks, and what it accepts if the
/// piece is mine and if it is theirs. True for the steady layer.
type Placed = Vec<(bool, Cell, [u32; 2])>;

/// The rules made ready for a board.
pub struct Watch {
    at: Vec<Vec<Placed>>,
}
pub(super) struct Around {
    w: i32,
    h: i32,
    contents: usize,
    images: Vec<(Vec<Cell>, Vec<Cell>)>,
}
impl Around {
    pub(super) fn new<R: Rules>(g: &R) -> Around {
        let back = |map: &Vec<Cell>| {
            let mut out = vec![0; map.len()];
            map.iter()
                .enumerate()
                .for_each(|(i, &c)| out[c as usize] = i as Cell);
            out
        };
        Around {
            w: g.size().0 as i32,
            h: g.size().1 as i32,
            contents: g.contents().len(),
            images: g
                .symmetries()
                .iter()
                .map(|m| (m.clone(), back(m)))
                .collect(),
        }
    }
    fn answers(&self, layer: u8) -> usize {
        1 + if layer == STEADY { 3 } else { self.contents }
    }
    /// The cell at an offset in an image of the board, None if it is outside.
    fn look(&self, image: usize, cell: usize, a: (i8, i8)) -> Option<Cell> {
        let (map, back) = &self.images[image];
        let c = map[cell] as i32;
        let (x, y) = (c % self.w + a.1 as i32, c / self.w + a.0 as i32);
        let inside = x >= 0 && y >= 0 && x < self.w && y < self.h;
        inside.then(|| back[(y * self.w + x) as usize])
    }
}
impl Watch {
    pub fn new<R: Rules>(g: &R, rules: &[Rule]) -> Watch {
        let eye = Around::new(g);
        let place = |rule: &Rule, image, cell| -> Option<Placed> {
            let mut out = vec![];
            for a in rule {
                let n = eye.answers(a.layer);
                match eye.look(image, cell, (a.dy, a.dx)) {
                    Some(c) => out.push((a.layer == STEADY, c, [a.mask, turned(a.mask, n)])),
                    None if a.mask >> (n - 1) & 1 == 1 => (),
                    None => return None,
                }
            }
            out.sort();
            Some(out)
        };
        let at = (0..g.cells())
            .map(|cell| {
                let mut all: Vec<Placed> = (rules.iter())
                    .flat_map(|r| (0..eye.images.len()).map(move |k| (r, k)))
                    .filter_map(|(r, k)| place(r, k, cell))
                    .collect();
                all.sort_by_key(|p| p.len());
                let mut kept: Vec<Placed> = vec![];
                for p in all {
                    if !kept.contains(&p) {
                        kept.push(p);
                    }
                }
                kept
            })
            .collect();
        Watch { at }
    }
    /// 1 for a piece of mine that stays, 2 for one of theirs, 0 if no rule says so.
    pub fn mark(&self, content: &[u8], out: &mut [u8]) {
        debug_assert_eq!(out.len(), self.at.len());
        out.fill(0);
        if self.at.is_empty() {
            return;
        }
        loop {
            let mut more = false;
            for (cell, rules) in self.at.iter().enumerate() {
                if content[cell] == 0 || out[cell] != 0 {
                    continue;
                }
                let who = (content[cell] as usize + 1) % 2;
                let fits = |p: &Placed| {
                    p.iter().all(|&(steady, c, mask)| {
                        let v = if steady {
                            out[c as usize]
                        } else {
                            content[c as usize]
                        };
                        mask[who] >> v & 1 == 1
                    })
                };
                if rules.iter().any(fits) {
                    out[cell] = 1 + who as u8;
                    more = true;
                }
            }
            if !more {
                return;
            }
        }
    }
}

/// Boards, each with the pieces that changed hands later.
pub struct Evidence {
    pub boards: Vec<(Vec<u8>, Vec<bool>)>,
}
/// Random games, each with boards from so many moments.
pub fn watch<R: Rules>(g: &R, games: usize, moments: usize, seed: u64, threads: usize) -> Evidence {
    let ids: Vec<u64> = (0..games as u64).collect();
    let boards = par::map(&ids, threads, |_, &i| {
        let (mut rng, mut moves) = (Rng::of(seed, 12, i), vec![]);
        let (mut s, mut all) = (g.start(), vec![]);
        loop {
            let mut look = vec![0u8; g.cells()];
            g.look(&s, &mut look);
            all.push(look);
            if g.outcome(&s).is_some() {
                break;
            }
            g.moves(&s, &mut moves);
            s = g.play(&s, moves[rng.below(moves.len())]);
        }
        let side = |t: usize, c: usize| match all[t][c] {
            0 => 0,
            x => 1 + (x as usize + 1 + t) % 2,
        };
        let pick = |rng: &mut Rng| rng.below(all.len() - 1);
        (0..moments)
            .map(|_| {
                let t = pick(&mut rng);
                let changed = |c| (t + 1..all.len()).any(|u| side(u, c) != side(t, c));
                (all[t].clone(), (0..g.cells()).map(changed).collect())
            })
            .collect::<Vec<_>>()
    });
    Evidence {
        boards: boards.concat(),
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub rules: usize,
    pub questions: usize,
    /// How far from the piece a question may look.
    pub reach: i8,
    /// Pieces that a rule must newly explain, in games that it did not come from.
    pub evidence: usize,
    pub threads: usize,
}
impl Cfg {
    pub fn new(threads: usize) -> Cfg {
        Cfg {
            rules: 12,
            questions: 6,
            reach: 1,
            evidence: 200,
            threads,
        }
    }
}
/// How many pieces the rules speak of, and how many of those changed.
pub fn tally<R: Rules>(g: &R, rules: &[Rule], e: &Evidence, threads: usize) -> (usize, usize) {
    let w = Watch::new(g, rules);
    let all = par::map(&e.boards, threads, |_, (b, changed)| {
        let mut out = vec![0; b.len()];
        w.mark(b, &mut out);
        let said = |c: &usize| out[*c] != 0;
        let n = (0..b.len()).filter(said).count();
        (n, (0..b.len()).filter(said).filter(|&c| changed[c]).count())
    });
    all.iter().fold((0, 0), |a, b| (a.0 + b.0, a.1 + b.1))
}
/// Find rules one after another. A rule stays if it never fails, in the games
/// that it came from and in others.
pub fn learn<R: Rules>(g: &R, e: &Evidence, others: &Evidence, cfg: &Cfg) -> Vec<Rule> {
    let eye = Around::new(g);
    let mut rules: Vec<Rule> = vec![];
    let mut said = tally(g, &rules, others, cfg.threads).0;
    let near = -cfg.reach..=cfg.reach;
    let places: Vec<(u8, i8, i8)> = [CONTENT, STEADY]
        .into_iter()
        .flat_map(|l| {
            near.clone()
                .flat_map(move |y| (-cfg.reach..=cfg.reach).map(move |x| (l, y, x)))
        })
        .filter(|p| (p.1, p.2) != (0, 0))
        .collect();
    while rules.len() < cfg.rules {
        let w = Watch::new(g, &rules);
        let marks = par::map(&e.boards, cfg.threads, |_, (b, _)| {
            let mut out = vec![0; b.len()];
            w.mark(b, &mut out);
            out
        });
        // Every piece not yet explained, in every image.
        let mut left: Vec<(u32, u16, u8)> = vec![];
        for (i, (b, _)) in e.boards.iter().enumerate() {
            for c in (0..b.len()).filter(|&c| b[c] != 0 && marks[i][c] == 0) {
                left.extend((0..eye.images.len()).map(|k| (i as u32, c as u16, k as u8)));
            }
        }
        let bad = |p: &(u32, u16, u8)| e.boards[p.0 as usize].1[p.1 as usize];
        if !left.iter().any(bad) {
            break;
        }
        let read = |p: &(u32, u16, u8), a: (u8, i8, i8)| -> usize {
            let (b, c) = (&e.boards[p.0 as usize].0, p.1 as usize);
            let Some(at) = eye.look(p.2 as usize, c, (a.1, a.2)) else {
                return eye.answers(a.0) - 1;
            };
            let v = if a.0 == STEADY {
                marks[p.0 as usize][at as usize]
            } else {
                b[at as usize]
            };
            if b[c] % 2 == 1 {
                v as usize
            } else {
                other(v as u32) as usize
            }
        };
        // The best set of answers to one question, by how much more often the
        // pieces stay, for as many of them as possible.
        let best = |left: &[(u32, u16, u8)], a| -> (f64, u32) {
            let mut bins = [[0f64; 2]; 32];
            left.iter()
                .for_each(|p| bins[read(p, a)][bad(p) as usize] += 1.0);
            let sum = |k: usize| bins.iter().map(|b| b[k]).sum::<f64>();
            let before = (sum(0) / (sum(0) + sum(1))).ln();
            let n = eye.answers(a.0);
            let mut by: Vec<usize> = (0..n).filter(|&c| bins[c][0] > 0.0).collect();
            by.sort_by(|&x, &y| (bins[x][1] / bins[x][0]).total_cmp(&(bins[y][1] / bins[y][0])));
            let (mut good, mut fail, mut mask) = (0.0, 0.0, 0);
            let mut best = (0.0, 0);
            for c in by {
                (good, fail, mask) = (good + bins[c][0], fail + bins[c][1], mask | 1u32 << c);
                let gain = good * ((good / (good + fail)).ln() - before);
                if gain > best.0 && mask.count_ones() < n as u32 {
                    best = (gain, mask);
                }
            }
            best
        };
        // One rule from every first question with every single answer.
        let firsts: Vec<((u8, i8, i8), u32)> = (places.iter())
            .flat_map(|&a| (0..eye.answers(a.0)).map(move |c| (a, 1 << c)))
            .collect();
        let grown = par::map(&firsts, cfg.threads, |_, &(a, mask)| {
            let ask = |a: (u8, i8, i8), mask| Ask {
                layer: a.0,
                dy: a.1,
                dx: a.2,
                mask,
            };
            let mut rule = vec![ask(a, mask)];
            let mut left = left.clone();
            left.retain(|p| mask >> read(p, a) & 1 == 1);
            while rule.len() < cfg.questions && left.iter().any(bad) {
                let tried = places.iter().map(|&a| (best(&left, a), a));
                let ((_, mask), a) = tried.max_by(|x, y| x.0 .0.total_cmp(&y.0 .0)).unwrap();
                if mask == 0 {
                    break;
                }
                left.retain(|p| mask >> read(p, a) & 1 == 1);
                rule.push(ask(a, mask));
            }
            rule.sort();
            (!left.iter().any(bad)).then_some((left.len(), rule))
        });
        let mut grown: Vec<(usize, Rule)> = grown.into_iter().flatten().collect();
        grown.sort_by(|a, b| b.cmp(a));
        grown.dedup();
        let mut found = None;
        for (_, rule) in grown {
            rules.push(rule);
            let now = tally(g, &rules, others, cfg.threads);
            let fails = now.1 > 0 || tally(g, &rules, e, cfg.threads).1 > 0;
            if !fails && now.0 >= said + cfg.evidence {
                found = Some(now.0);
                break;
            }
            rules.pop();
        }
        match found {
            Some(n) => said = n,
            None => break,
        }
    }
    rules
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::*;
    use crate::game::C4;

    #[test]
    fn it_learns_which_pieces_stay_and_only_where_some_do_not() {
        let cfg = Cfg::new(4);
        let see = |seed| watch(&Othello, 1500, 3, seed, 4);
        let rules = learn(&Othello, &see(1), &see(2), &cfg);
        // A corner, and then an edge next to what stays.
        let (said, wrong) = tally(&Othello, &rules, &see(3), 4);
        assert!(rules.len() >= 2 && said > 2000, "{rules:?} {said}");
        assert!(wrong * 1000 <= said, "{wrong} of {said}");
        let c4 = |seed| watch(&C4, 300, 3, seed, 4);
        assert!(learn(&C4, &c4(1), &c4(2), &cfg).is_empty());
    }
}
