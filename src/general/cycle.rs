//! The loop: discover, play against itself, learn from its own search, and go on
//! with the new player only if it plays better without any search. The state is
//! in Knotrail, and a stopped loop goes on where it was.
use super::grow::{self, Lesson};
use super::mind::{Mind, Ready};
use super::store::{name, Book};
use super::{discover, play, practise, steady, Rules};
use std::collections::{BTreeMap, HashSet};
use std::path::Path;

/// One game in so many decides what stays, and teaches nothing.
const OTHERS: usize = 10;
#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    pub seed: u64,
    pub play: play::Cfg,
    pub grow: grow::Cfg,
    /// Games without search after every revision.
    pub practise: Option<practise::Cfg>,
    /// Generations of games that a revision learns from.
    pub window: u32,
    pub pairs: usize,
    pub opening: usize,
    /// Random games that the discoveries are made from.
    pub look: usize,
    /// Loops with the same seed here discover the same, and can be joined.
    pub look_seed: u64,
}
impl Cfg {
    pub fn new(seed: u64, threads: usize) -> Cfg {
        let play = play::Cfg {
            games: 2000,
            sims: 300,
            warm: 10,
            wander: 0.05,
            threads,
        };
        Cfg {
            seed,
            play,
            grow: grow::Cfg {
                rounds: 120,
                ..grow::Cfg::new(threads)
            },
            practise: Some(practise::Cfg {
                steps: 300,
                games: 4096,
                rate: 0.003,
                ..practise::Cfg::new(threads)
            }),
            window: 3,
            pairs: 1000,
            opening: 4,
            look: 1500,
            look_seed: seed,
        }
    }
    /// All that decides a result, so not the threads.
    pub(super) fn text<R: Rules>(&self, g: &R, reserve: &HashSet<R::State>) -> String {
        let mut all: Vec<_> = reserve.iter().collect();
        all.sort();
        use sha2::{Digest, Sha256};
        let kept = Sha256::digest(format!("{all:?}"));
        let mark: String = kept.iter().take(8).map(|b| format!("{b:02x}")).collect();
        let mut cfg = *self;
        (cfg.play.threads, cfg.grow.threads) = (0, 0);
        if let Some(p) = &mut cfg.practise {
            p.threads = 0;
        }
        format!(
            "general 4\ngame {}\nreserve {} {mark}\n{cfg:?}\n",
            g.name(),
            all.len()
        )
    }
}
type Games<S> = Vec<Vec<Lesson<S>>>;
pub struct Cycle<'a, R: Rules> {
    g: &'a R,
    cfg: Cfg,
    reserve: HashSet<R::State>,
    pub book: Book,
    pub mind: Mind,
    pub generation: u32,
    games: BTreeMap<u32, Games<R::State>>,
}
impl<'a, R: Rules> Cycle<'a, R> {
    pub fn open(
        g: &'a R,
        path: &Path,
        cfg: Cfg,
        reserve: HashSet<R::State>,
    ) -> Result<Cycle<'a, R>, String> {
        let book = Book::open(path, &cfg.text(g, &reserve))?;
        Ok(Cycle {
            mind: book.mind(book.tip)?,
            generation: book.generation(book.tip)?,
            g,
            cfg,
            reserve,
            book,
            games: BTreeMap::new(),
        })
    }
    /// What can be found out before any skill: by random games.
    fn discover(&self) -> Mind {
        let (g, seed, n) = (self.g, self.cfg.look_seed, self.cfg.look);
        let threads = self.cfg.play.threads;
        let boards = discover::boards(g, n, seed);
        let see = |k| steady::watch(g, n, 4, seed * 100 + k, threads);
        Mind {
            shapes: discover::never(g, &boards, &discover::Cfg::default()),
            steady: steady::learn(g, &see(1), &see(2), &steady::Cfg::new(threads)),
            ..Default::default()
        }
    }
    /// One generation, in words.
    pub fn step(&mut self) -> Result<String, String> {
        let (g, cfg, now) = (self.g, self.cfg, self.generation + 1);
        let history = self.book.history()?;
        let first = now.saturating_sub(cfg.window);
        self.games.retain(|k, _| *k >= first);
        for k in first..now {
            if !self.games.contains_key(&k) {
                // The games follow from the player of that generation.
                let mind = self.book.mind(history[k as usize])?;
                let seed = cfg.seed * 10_000 + k as u64;
                let all = play::lessons(g, &mind, &cfg.play, &self.reserve, seed);
                self.games.insert(k, all);
            }
        }
        let base = if self.mind.patterns.is_empty() {
            self.discover()
        } else {
            self.mind.clone()
        };
        let (mut known, mut others) = (vec![], vec![]);
        for all in self.games.values() {
            for (i, game) in all.iter().enumerate() {
                if i % OTHERS == 0 {
                    &mut others
                } else {
                    &mut known
                }
                .extend(game.iter().cloned());
            }
        }
        let (mut error, seed) = (vec![], cfg.seed * 10_000 + now as u64);
        let next = grow::revise(g, &base, &known, &others, &cfg.grow, now, seed, |p, _| {
            error.push(format!("{:.4}", p.other))
        });
        let next = match &cfg.practise {
            Some(p) => {
                let next = practise::practise(g, &next, p, &self.reserve, seed, |_, _, _| ());
                let (next, size) = grow::calm(g, &next, &others, seed, cfg.play.threads);
                error.push(format!("votes times {size:.3}"));
                next
            }
            None => next,
        };
        let (a, b) = (Ready::new(g, &next), Ready::new(g, &self.mind));
        let (pairs, opening) = (cfg.pairs, cfg.opening);
        let (points, played) = play::duel(
            g,
            &a,
            &b,
            pairs,
            opening,
            &self.reserve,
            seed,
            cfg.play.threads,
        );
        let accepted = points > 0.5;
        // A base that was just discovered is not in the book yet.
        let pin = self.book.finish(now, &self.mind, &next, accepted)?;
        let told = format!(
            "generation {now}: {} lessons, {} shapes, {} rules of what stays, {} patterns, error on other games {}, without search {:.1}% against the holder in {} games, {} {}",
            known.len(), next.shapes.len(), next.steady.len(), next.patterns.len(), error.join(" "),
            100.0 * points, 2 * played, if accepted { "ACCEPTED" } else { "rejected" }, &name(&pin)[..12]
        );
        if accepted {
            self.mind = next;
        }
        self.generation = now;
        Ok(told)
    }
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::*;
    use crate::game::TTT;

    fn small(seed: u64, threads: usize) -> Cfg {
        let mut c = Cfg::new(seed, threads);
        (c.play.games, c.play.sims, c.pairs, c.look) = (60, 30, 40, 200);
        (c.grow.rounds, c.grow.block, c.opening) = (12, 4, 2);
        let p = c.practise.as_mut().unwrap();
        (p.steps, p.games, p.every, p.opening) = (4, 64, 2, 2);
        c
    }
    /// A loop that is opened again for every step makes the same commits, and
    /// the graph gives back the very mind.
    fn goes_on<R: Rules>(g: &R) {
        let dir = std::env::temp_dir();
        let at = |n| {
            dir.join(format!(
                "zero-general-{}-{}-{n}",
                std::process::id(),
                g.name()
            ))
        };
        let (one, two) = (at(1), at(2));
        let clean = || {
            for f in [&one, &two] {
                for end in ["", "-wal", "-shm"] {
                    let _ = std::fs::remove_file(format!("{}{end}", f.display()));
                }
            }
        };
        clean();
        let mut whole = Cycle::open(g, &one, small(3, 4), HashSet::new()).unwrap();
        for _ in 0..3 {
            whole.step().unwrap();
            let mut again = Cycle::open(g, &two, small(3, 2), HashSet::new()).unwrap();
            again.step().unwrap();
            assert_eq!(whole.book.tip, again.book.tip);
        }
        assert!(!whole.mind.patterns.is_empty());
        // Other sizes of the votes, and the same moves.
        let lessons = play::lessons(g, &whole.mind, &whole.cfg.play, &HashSet::new(), 9).concat();
        let (calm, size) = grow::calm(g, &whole.mind, &lessons, 1, 4);
        assert!(size > 0.0);
        let (a, b) = (Ready::new(g, &whole.mind), Ready::new(g, &calm));
        for l in &lessons {
            // Moves that are as good as each other may change places by rounding.
            let scores = a.scores(g, &l.s, &l.moves, usize::MAX);
            let best = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            let m = b.choose(g, &l.s);
            let at = l.moves.iter().position(|&x| x == m).unwrap();
            assert!(
                best - scores[at] < 1e-9,
                "{} below the best",
                best - scores[at]
            );
        }
        assert_eq!(whole.book.mind(whole.book.tip).unwrap(), whole.mind);
        assert_eq!(whole.book.history().unwrap().len(), 4);
        assert!(Cycle::open(g, &two, small(4, 4), HashSet::new()).is_err());
        drop(whole);
        clean();
    }
    #[test]
    fn a_stopped_loop_goes_on_in_two_games() {
        goes_on(&TTT);
        goes_on(&Othello);
    }
}
