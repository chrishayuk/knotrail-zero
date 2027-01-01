//! What a player has learned: the shapes that it found, and patterns that say
//! how good a move is. A pattern is another pattern and one question more, so
//! every pattern but the first ones depends on an earlier one. Its weight
//! counts for a move if its whole chain of questions is answered yes. The move
//! with the greatest sum is played, and nothing is played ahead.
use super::discover::{placements, Shape};
use super::steady::{Rule, Watch};
use super::{Cell, Move, Rules};

/// What a question can be about.
pub const CONTENT: u8 = 0;
/// Who would complete a discovered shape by filling the cell: nobody, I, the
/// other player, or both of us.
pub const MARK: u8 = 1;
/// Whether an even number of cells is filled. It has no place.
pub const PARITY: u8 = 2;
/// How full the fullest shape through a cell is that I can still complete, and
/// then the same of the other player. 0 is that there is none, 1 an empty one.
pub const FULL: u8 = 3;
/// In how many shapes through the cell only two cells are missing, or fewer.
pub const MANY: u8 = 5;
/// Whose piece a cell holds that will never change hands again: nobody's that is
/// known, mine or theirs.
pub const STEADY: u8 = 7;
/// Who could make a move into a cell at once. The rules say so.
pub const CAN: u8 = 8;
/// Which of the four kinds of place a cell is, by even or odd row and column.
/// It belongs to the board, so it does not turn with what is on it.
pub const PLACE: u8 = 9;
/// The first layer of an idea. An idea is a rule: questions around a cell. It
/// has two layers. One says of each cell whether the rule fits there, in any
/// image of the board. The next has no place: in how many of the empty cells
/// the rule fits, wherever they are. So a pattern can ask about something that
/// was learned, near its move or anywhere. Ideas come in pairs: after each one
/// the same with the sides exchanged.
pub const IDEA: u8 = 10;
const LAYERS: usize = 10;
const MARKS: usize = 4;
/// Counts stop here.
const MOST: usize = 3;

/// One question: what a layer says at an offset from the cell of the move.
/// Bit i of the mask accepts answer i, and the last answer is off the board.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Ask {
    pub layer: u8,
    pub dy: i8,
    pub dx: i8,
    pub mask: u32,
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pattern {
    /// The pattern that this one adds a question to.
    pub parent: Option<u32>,
    pub ask: Ask,
    pub weight: f64,
    pub born: u32,
}
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Mind {
    pub shapes: Vec<Shape>,
    /// What it knows of pieces that stay.
    pub steady: Vec<Rule>,
    /// What it can ask about as one thing. A rule may ask about earlier ideas.
    pub ideas: Vec<Rule>,
    pub patterns: Vec<Pattern>,
}
impl Mind {
    pub fn depth(&self, mut i: u32) -> usize {
        let mut n = 1;
        while let Some(p) = self.patterns[i as usize].parent {
            (i, n) = (p, n + 1);
        }
        n
    }
    /// One line for each shape and each pattern.
    pub fn to_text(&self) -> String {
        let mut out = String::new();
        for s in &self.shapes {
            let cells: Vec<String> = s.iter().map(|c| format!("{},{}", c.0, c.1)).collect();
            out += &format!("shape {}\n", cells.join(" "));
        }
        for (name, rules) in [("steady", &self.steady), ("idea", &self.ideas)] {
            for r in rules {
                let ask = |a: &Ask| format!("{},{},{},{}", a.layer, a.dy, a.dx, a.mask);
                let asks: Vec<String> = r.iter().map(ask).collect();
                out += &format!("{name} {}\n", asks.join(" "));
            }
        }
        for p in &self.patterns {
            let parent = p.parent.map_or("-".into(), |i| i.to_string());
            let Ask {
                layer,
                dy,
                dx,
                mask,
            } = p.ask;
            out += &format!(
                "pattern {parent} {layer} {dy} {dx} {mask} {:?} {}\n",
                p.weight, p.born
            );
        }
        out
    }
    pub fn from_text(text: &str) -> Option<Mind> {
        let mut out = Mind::default();
        for line in text.lines() {
            let w: Vec<&str> = line.split(' ').collect();
            match (w[0], w.len()) {
                ("shape", 2..) => {
                    let cell = |c: &&str| {
                        let (y, x) = c.split_once(',')?;
                        Some((y.parse().ok()?, x.parse().ok()?))
                    };
                    out.shapes
                        .push(w[1..].iter().map(cell).collect::<Option<_>>()?);
                }
                ("steady" | "idea", 2..) => {
                    let ask = |a: &&str| {
                        let mut n = a.split(',');
                        Some(Ask {
                            layer: n.next()?.parse().ok()?,
                            dy: n.next()?.parse().ok()?,
                            dx: n.next()?.parse().ok()?,
                            mask: n.next()?.parse().ok()?,
                        })
                    };
                    let rule = w[1..].iter().map(ask).collect::<Option<_>>()?;
                    if w[0] == "idea" {
                        out.ideas.push(rule)
                    } else {
                        out.steady.push(rule)
                    }
                }
                ("pattern", 8) => {
                    let parent = match w[1] {
                        "-" => None,
                        i => Some(i.parse().ok()?),
                    };
                    // A pattern can only depend on an earlier one.
                    if parent.is_some_and(|i: u32| i as usize >= out.patterns.len()) {
                        return None;
                    }
                    out.patterns.push(Pattern {
                        parent,
                        ask: Ask {
                            layer: w[2].parse().ok()?,
                            dy: w[3].parse().ok()?,
                            dx: w[4].parse().ok()?,
                            mask: w[5].parse().ok()?,
                        },
                        weight: w[6].parse().ok()?,
                        born: w[7].parse().ok()?,
                    });
                }
                _ => return None,
            }
        }
        Some(out)
    }
    /// For people.
    pub fn show<R: Rules>(&self, g: &R, i: u32) -> String {
        let p = &self.patterns[i as usize];
        let k = p.ask.layer.saturating_sub(IDEA) / 2 + 1;
        let named: Vec<String> = match p.ask.layer {
            l if l < IDEA => vec![],
            l if (l - IDEA).is_multiple_of(2) => vec![format!("not idea {k}"), format!("idea {k}")],
            _ => (0..=MOST)
                .map(|i| format!("idea {k} at {i} moves"))
                .collect(),
        };
        let mut words: Vec<&str> = match p.ask.layer {
            CONTENT => g.contents().to_vec(),
            MARK => vec!["no shape", "my shape", "their shape", "shape of both"],
            PARITY => vec!["even", "odd"],
            CAN => vec![
                "no move here",
                "I can move here",
                "they can move here",
                "both can move here",
            ],
            PLACE => vec![
                "even row and column",
                "even row, odd column",
                "odd row, even column",
                "odd row and column",
            ],
            STEADY => vec!["not known to stay", "mine for good", "theirs for good"],
            _ => vec![],
        };
        // The numbers of a count, with whose shapes they are of.
        let whose = ["my", "their"][(p.ask.layer as usize + 1) % 2];
        let counts: Vec<String> = (0..31)
            .map(|i| match (p.ask.layer, i) {
                (MANY.., _) => format!("{i} near {whose} shapes"),
                (_, 0) => format!("no {whose} shape open"),
                _ => format!("{whose} shape has {}", i - 1),
            })
            .collect();
        if (FULL..STEADY).contains(&p.ask.layer) {
            let eye = Eye::new(g, self);
            words.extend(
                counts[..eye.answers(p.ask.layer) - 1]
                    .iter()
                    .map(|s| s.as_str()),
            );
        }
        words.extend(named.iter().map(|s| s.as_str()));
        words.push("off");
        let said: Vec<&str> = (words.iter().enumerate())
            .filter(|(i, _)| p.ask.mask >> i & 1 == 1)
            .map(|w| *w.1)
            .collect();
        let own = format!("{}@({:+},{:+})", said.join("|"), p.ask.dx, p.ask.dy);
        p.parent
            .map_or(own.clone(), |q| self.show(g, q) + " & " + &own)
    }
}

/// A board as the questions see it: every layer, each with a cell more that
/// stands for all that is off the board.
#[derive(Clone, Debug, Default)]
pub struct View(pub Vec<u8>);

/// What is needed to look at the boards of a game with some shapes.
pub struct Eye {
    w: i32,
    h: i32,
    cells: usize,
    contents: usize,
    lines: Vec<Vec<Cell>>,
    longest: usize,
    watch: Option<Watch>,
    pub images: Vec<Vec<Cell>>,
    layers: usize,
    /// For each idea, cell and image: where its rule looks, and what it accepts.
    ideas: Vec<Vec<Vec<Placed>>>,
}
/// A rule around one cell in one image: where it looks, and what it accepts.
type Placed = Vec<(u32, u32)>;
/// The same question with the sides exchanged.
pub fn exchanged(a: Ask, contents: usize) -> Ask {
    let swap = |mask: u32, x: u32, y: u32| {
        let (at_x, at_y) = (mask >> x & 1, mask >> y & 1);
        mask & !(1 << x | 1 << y) | at_x << y | at_y << x
    };
    match a.layer {
        CONTENT => Ask {
            mask: (1..contents as u32)
                .step_by(2)
                .fold(a.mask, |m, c| swap(m, c, c + 1)),
            ..a
        },
        MARK | STEADY | CAN => Ask {
            mask: swap(a.mask, 1, 2),
            ..a
        },
        FULL..STEADY => Ask {
            layer: ((a.layer - FULL) ^ 1) + FULL,
            ..a
        },
        l if l >= IDEA => Ask {
            layer: IDEA + (((l - IDEA) / 2) ^ 1) * 2 + (l - IDEA) % 2,
            ..a
        },
        _ => a,
    }
}
impl Eye {
    pub fn new<R: Rules>(g: &R, mind: &Mind) -> Eye {
        let shapes = &mind.shapes;
        assert!(
            shapes.iter().all(|s| s.len() < 28),
            "a shape too large to count"
        );
        let mut eye = Eye {
            watch: (!mind.steady.is_empty()).then(|| Watch::new(g, &mind.steady)),
            longest: shapes.iter().map(Vec::len).max().unwrap_or(0),
            w: g.size().0 as i32,
            h: g.size().1 as i32,
            cells: g.cells(),
            contents: g.contents().len(),
            lines: shapes.iter().flat_map(|s| placements(g, s)).collect(),
            images: g.symmetries(),
            layers: LAYERS + 2 * mind.ideas.len(),
            ideas: vec![],
        };
        // A rule around a cell as an image has it, read in the board itself.
        let n = eye.cells;
        let placed = |rule: &Rule, cell: usize, map: &Vec<Cell>| {
            let mut back = vec![0; n];
            (map.iter().enumerate()).for_each(|(i, &c)| back[c as usize] = i);
            (rule.iter())
                .map(|a| {
                    let at = eye.index(a.layer, a.dy, a.dx, map[cell]);
                    let (layer, x) = (at / (n + 1), at % (n + 1));
                    let x = if x == n || a.layer == PLACE {
                        x
                    } else {
                        back[x]
                    };
                    ((layer * (n + 1) + x) as u32, a.mask)
                })
                .collect()
        };
        eye.ideas = (mind.ideas.iter())
            .map(|rule| {
                (0..n)
                    .map(|c| eye.images.iter().map(|map| placed(rule, c, map)).collect())
                    .collect()
            })
            .collect();
        eye
    }
    /// The layers that have a place, with the counts or without them, and with
    /// what is about the cells themselves or without it.
    pub fn layers(&self, counts: bool, places: bool) -> Vec<u8> {
        let mut out = vec![CONTENT];
        if !self.lines.is_empty() {
            out.push(MARK);
            if counts {
                out.extend(FULL..STEADY);
            }
        }
        if self.watch.is_some() {
            out.push(STEADY);
        }
        if places {
            out.extend([CAN, PLACE]);
        }
        out.extend((0..self.ideas.len()).map(|k| IDEA + 2 * k as u8));
        out
    }
    /// The layers that have no place.
    pub fn wholes(&self) -> Vec<u8> {
        let mut out = vec![PARITY];
        out.extend((0..self.ideas.len()).map(|k| IDEA + 2 * k as u8 + 1));
        out
    }
    /// How many answers a layer has, with that of being off the board.
    pub fn answers(&self, layer: u8) -> usize {
        1 + match layer {
            CONTENT => self.contents,
            MARK => MARKS,
            PARITY => 2,
            FULL..MANY => self.longest + 2,
            STEADY => 3,
            CAN | PLACE => 4,
            l if l >= IDEA && (l - IDEA).is_multiple_of(2) => 2,
            _ => MOST + 1,
        }
    }
    pub fn see<R: Rules>(&self, g: &R, s: &R::State, out: &mut View) {
        let (n, v) = (self.cells, &mut out.0);
        v.clear();
        v.resize(self.layers * (n + 1), 0);
        g.look(s, &mut v[..n]);
        v[n] = self.contents as u8;
        let (content, rest) = v.split_at_mut(n + 1);
        let layer = |l: u8| (l as usize - 1) * (n + 1);
        for line in &self.lines {
            let mut held = [0usize; 2];
            for &c in line {
                match content[c as usize] {
                    0 => (),
                    x => held[(x as usize + 1) % 2] += 1,
                }
            }
            for who in 0..2 {
                if held[1 - who] > 0 {
                    continue;
                }
                let missing = line.len() - held[who];
                for &c in line {
                    let c = c as usize;
                    let full = &mut rest[layer(FULL + who as u8) + c];
                    *full = (*full).max(1 + held[who] as u8);
                    if missing <= 2 {
                        let many = &mut rest[layer(MANY + who as u8) + c];
                        *many = (*many + 1).min(MOST as u8);
                    }
                    if missing == 1 && content[c] == 0 {
                        rest[layer(MARK) + c] |= 1 << who;
                    }
                }
            }
        }
        if let Some(w) = &self.watch {
            w.mark(content, &mut rest[layer(STEADY)..][..n]);
        }
        let (mut moves, waiting) = (vec![], g.waiting(s));
        for (who, s) in [Some(s), waiting.as_ref()].into_iter().enumerate() {
            let Some(s) = s else { continue };
            g.moves(s, &mut moves);
            for to in moves.iter().filter_map(|&m| g.place(s, m).to) {
                rest[layer(CAN) + to as usize] |= 1 << who;
            }
        }
        for c in 0..n {
            let (x, y) = (c % self.w as usize, c / self.w as usize);
            rest[layer(PLACE) + c] = (2 * (y % 2) + x % 2) as u8;
        }
        for l in MARK..LAYERS as u8 {
            rest[layer(l) + n] = self.answers(l) as u8 - 1;
        }
        let filled = content[..n].iter().filter(|c| **c != 0).count();
        rest[layer(PARITY)..layer(PARITY) + n + 1].fill((filled % 2) as u8);
        if self.ideas.is_empty() {
            return;
        }
        let open: Vec<usize> = (0..n).filter(|&c| v[c] == 0).collect();
        for (k, idea) in self.ideas.iter().enumerate() {
            let at = (LAYERS + 2 * k) * (n + 1);
            for c in 0..n {
                let fits = |asks: &Placed| {
                    (asks.iter()).all(|&(at, mask)| mask >> v[at as usize] & 1 == 1)
                };
                v[at + c] = idea[c].iter().any(fits) as u8;
            }
            v[at + n] = 2;
            let count = open.iter().filter(|&&c| v[at + c] == 1).count().min(MOST);
            v[at + n + 1..at + 2 * (n + 1)].fill(count as u8);
        }
    }
    /// The same board after a symmetry.
    pub fn turn(&self, v: &View, image: usize, out: &mut View) {
        out.0.clone_from(&v.0);
        for layer in (0..self.layers).filter(|&l| l != PLACE as usize) {
            let at = layer * (self.cells + 1);
            for (i, &to) in self.images[image].iter().enumerate() {
                out.0[at + to as usize] = v.0[at + i];
            }
        }
    }
    /// Where a view has the answer to a question about a move into a cell.
    pub fn index(&self, layer: u8, dy: i8, dx: i8, cell: Cell) -> usize {
        let (x, y) = (
            cell as i32 % self.w + dx as i32,
            cell as i32 / self.w + dy as i32,
        );
        let inside = x >= 0 && y >= 0 && x < self.w && y < self.h;
        let at = if inside {
            (y * self.w + x) as usize
        } else {
            self.cells
        };
        layer as usize * (self.cells + 1) + at
    }
    /// Every offset that two cells of the board can have.
    pub fn offsets(&self) -> Vec<(i8, i8)> {
        let (w, h) = (self.w as i8, self.h as i8);
        (1 - h..h)
            .flat_map(|y| (1 - w..w).map(move |x| (y, x)))
            .collect()
    }
}

/// A mind made ready for a game. Patterns are in the order of a walk through
/// the tree of what depends on what, so that a no skips all that depends on it.
pub struct Ready {
    pub eye: Eye,
    pub(super) weights: Vec<f64>,
    /// Where to go on after a no.
    skip: Vec<u32>,
    /// For each cell of a move: where each pattern looks, and what it accepts.
    asks: Vec<Vec<(u16, u32)>>,
    pub order: Vec<u32>,
}
impl Ready {
    pub fn new<R: Rules>(g: &R, mind: &Mind) -> Ready {
        let eye = Eye::new(g, mind);
        let n = mind.patterns.len();
        let mut children = vec![vec![]; n + 1];
        for (i, p) in mind.patterns.iter().enumerate() {
            children[p.parent.map_or(n, |p| p as usize)].push(i as u32);
        }
        let (mut order, mut skip) = (vec![], vec![0; n]);
        walk(n, &children, &mut order, &mut skip);
        let asks = (0..g.cells() as Cell)
            .map(|cell| {
                (order.iter().map(|&i| mind.patterns[i as usize].ask))
                    .map(|a| (eye.index(a.layer, a.dy, a.dx, cell) as u16, a.mask))
                    .collect()
            })
            .collect();
        Ready {
            weights: order
                .iter()
                .map(|&i| mind.patterns[i as usize].weight)
                .collect(),
            eye,
            skip,
            asks,
            order,
        }
    }
    /// Visit the patterns that fit, by their place in `order`.
    #[inline]
    pub fn each(&self, v: &View, cell: Cell, mut f: impl FnMut(usize)) {
        let (asks, mut i) = (&self.asks[cell as usize], 0);
        while i < asks.len() {
            let (at, mask) = asks[i];
            if mask >> v.0[at as usize] & 1 == 1 {
                f(i);
                i += 1;
            } else {
                i = self.skip[i] as usize;
            }
        }
    }
    pub fn score(&self, v: &View, cell: Cell) -> f64 {
        let mut sum = 0.0;
        self.each(v, cell, |i| sum += self.weights[i]);
        sum
    }
    /// The score of every move, over so many images of the board.
    pub fn scores<R: Rules>(&self, g: &R, s: &R::State, moves: &[Move], images: usize) -> Vec<f64> {
        let (mut v, mut turned) = (View::default(), View::default());
        self.eye.see(g, s, &mut v);
        let mut out = vec![0.0; moves.len()];
        let images = images.min(self.eye.images.len());
        for (k, map) in self.eye.images[..images].iter().enumerate() {
            let v = if k == 0 {
                &v
            } else {
                self.eye.turn(&v, k, &mut turned);
                &turned
            };
            for (x, &m) in out.iter_mut().zip(moves) {
                if let Some(to) = g.place(s, m).to {
                    *x += self.score(v, map[to as usize]) / images as f64;
                }
            }
        }
        out
    }
    /// The move that it plays without any search.
    pub fn choose<R: Rules>(&self, g: &R, s: &R::State) -> Move {
        let mut moves = vec![];
        g.moves(s, &mut moves);
        let scores = self.scores(g, s, &moves, usize::MAX);
        let mut best = 0;
        for i in 1..moves.len() {
            if scores[i] > scores[best] {
                best = i;
            }
        }
        moves[best]
    }
}
fn walk(at: usize, children: &[Vec<u32>], order: &mut Vec<u32>, skip: &mut [u32]) {
    for &c in &children[at] {
        let here = order.len();
        order.push(c);
        walk(c as usize, children, order, skip);
        skip[here] = order.len() as u32;
    }
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::*;
    use crate::game::C4;
    use crate::rng::Rng;

    /// A mind of chance, with shapes that need not mean anything.
    fn any<R: Rules>(g: &R, rng: &mut Rng) -> Mind {
        let shapes = vec![vec![(0, 0), (0, 1), (0, 2)], vec![(0, 0), (1, 1)]];
        let corner = |layer| Ask {
            layer,
            dy: -1,
            dx: 0,
            mask: 8,
        };
        let steady = vec![vec![
            corner(CONTENT),
            Ask {
                dy: 0,
                dx: -1,
                ..corner(CONTENT)
            },
        ]];
        let mut mind = Mind {
            shapes,
            steady,
            ..Default::default()
        };
        let (eye, mut patterns) = (Eye::new(g, &mind), vec![]);
        for i in 0..200 {
            let layer = rng.below(LAYERS) as u8;
            let all = (1u32 << eye.answers(layer)) - 1;
            patterns.push(Pattern {
                parent: (i > 0 && rng.below(4) > 0).then(|| rng.below(i) as u32),
                ask: Ask {
                    layer,
                    dy: rng.below(5) as i8 - 2,
                    dx: rng.below(5) as i8 - 2,
                    mask: 1 + rng.below(all as usize) as u32,
                },
                weight: rng.unit() - 0.5,
                born: 1,
            });
        }
        mind.patterns = patterns;
        mind
    }
    #[test]
    fn it_sees_who_can_move_where_and_the_kind_of_place() {
        let eye = Eye::new(&Othello, &Mind::default());
        let (mut v, mut turned) = (View::default(), View::default());
        eye.see(&Othello, &Othello.start(), &mut v);
        let at = |v: &View, layer, cell| v.0[eye.index(layer, 0, 0, cell)];
        let count = |who| (0..64).filter(|&c| at(&v, CAN, c) == who).count();
        // Four moves for each side at the start, all to different cells.
        assert_eq!((count(1), count(2), count(3)), (4, 4, 0));
        for k in 0..eye.images.len() {
            eye.turn(&v, k, &mut turned);
            for c in 0..64 {
                assert_eq!(at(&turned, CAN, eye.images[k][c as usize]), at(&v, CAN, c));
                assert_eq!(at(&turned, PLACE, c), (2 * (c / 8 % 2) + c % 2) as u8);
            }
        }
        let eye = Eye::new(&C4, &Mind::default());
        eye.see(&C4, &C4.start(), &mut v);
        let open = (0..42)
            .filter(|&c| v.0[eye.index(CAN, 0, 0, c)] == 1)
            .count();
        assert_eq!(open, 7);
    }

    fn agrees<R: Rules>(g: &R, seed: u64) {
        let mut rng = Rng::new(seed);
        let mind = any(g, &mut rng);
        assert_eq!(Mind::from_text(&mind.to_text()).as_ref(), Some(&mind));
        let ready = Ready::new(g, &mind);
        let (mut s, mut v, mut moves) = (g.start(), View::default(), vec![]);
        while g.outcome(&s).is_none() {
            g.moves(&s, &mut moves);
            ready.eye.see(g, &s, &mut v);
            for &m in &moves {
                let Some(cell) = g.place(&s, m).to else {
                    continue;
                };
                // The definition: every question of the chain is answered yes.
                let fits = |mut i: u32| loop {
                    let p = mind.patterns[i as usize];
                    let at = ready.eye.index(p.ask.layer, p.ask.dy, p.ask.dx, cell);
                    if p.ask.mask >> v.0[at] & 1 == 0 {
                        return false;
                    }
                    match p.parent {
                        Some(q) => i = q,
                        None => return true,
                    }
                };
                let sum: f64 = (0..200u32)
                    .filter(|&i| fits(i))
                    .map(|i| mind.patterns[i as usize].weight)
                    .sum();
                assert!((sum - ready.score(&v, cell)).abs() < 1e-9);
            }
            s = g.play(&s, moves[rng.below(moves.len())]);
        }
    }
    #[test]
    fn a_ready_mind_equals_the_definition_in_two_games() {
        for seed in 1..6 {
            agrees(&C4, seed);
            agrees(&Othello, seed);
        }
    }
    #[test]
    fn a_mark_is_where_a_shape_would_be_completed() {
        let shape = vec![vec![(0, 0), (0, 1), (0, 2), (0, 3)]];
        let eye = Eye::new(
            &C4,
            &Mind {
                shapes: shape,
                ..Mind::default()
            },
        );
        // Three of the first player in a row, and it is the other one's turn.
        let s = [0, 0, 1, 1, 2]
            .iter()
            .fold(Rules::start(&C4), |s, &m| Rules::play(&C4, &s, m));
        let mut v = View::default();
        eye.see(&C4, &s, &mut v);
        let marks: Vec<u8> = (0..42).map(|c| v.0[eye.index(MARK, 0, 0, c)]).collect();
        assert_eq!(marks[3], 2);
        assert_eq!(marks.iter().filter(|m| **m != 0).count(), 1);
        // The other player has three of one line through the same cell, and I
        // have none left there along the lowest row.
        let at = |layer, cell| v.0[eye.index(layer, 0, 0, cell)];
        assert_eq!((at(FULL, 3), at(FULL + 1, 3)), (1, 4));
        assert_eq!((at(MANY, 3), at(MANY + 1, 3)), (0, 2));
        assert_eq!((at(FULL, 0), at(FULL + 1, 0)), (0, 4));
    }
}
