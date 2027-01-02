//! The whole way from the rules to a player, in one go. Several loops that begin
//! with nothing, long practice for each, one player out of all of them, and
//! practice for that one. Every stage is a generation in Knotrail, and a course
//! that was stopped goes on with the stage it was in.
use super::cycle::{self, Cycle};
use super::mind::Ready;
use super::store::{name, Book, Source};
use super::{join, play, practise, Rules};
use std::collections::HashSet;
use std::path::{Path, PathBuf};

#[derive(Clone, Copy, Debug)]
pub struct Cfg {
    /// The first loop. The others have the seeds after it, and share its discoveries.
    pub first: cycle::Cfg,
    pub loops: u64,
    /// Generations of each loop, and stages of long practice after them.
    pub generations: u32,
    pub stages: u32,
    pub long: practise::Cfg,
    /// Stages of practice for the joined player.
    pub last: u32,
    pub end: practise::Cfg,
}
impl Cfg {
    pub fn new(seed: u64, threads: usize) -> Cfg {
        let mut first = cycle::Cfg::new(seed, threads);
        (first.play.games, first.play.sims) = (8000, 600);
        let long = practise::Cfg {
            steps: 500,
            games: 12_288,
            rate: 0.003,
            ..practise::Cfg::new(threads)
        };
        Cfg {
            first,
            loops: 2,
            generations: 3,
            stages: 4,
            long,
            last: 2,
            end: practise::Cfg {
                steps: 300,
                rate: 0.002,
                ..long
            },
        }
    }
    /// All that decides a result, so not the threads.
    fn text<R: Rules>(&self, g: &R, reserve: &HashSet<R::State>) -> String {
        let mut c = *self;
        (c.long.threads, c.end.threads) = (0, 0);
        let first = c.first.text(g, reserve);
        format!(
            "course 2\nloops {} generations {} stages {} last {}\nlong {:?}\nend {:?}\n{first}",
            c.loops, c.generations, c.stages, c.last, c.long, c.end
        )
    }
}
pub struct Course<'a, R: Rules> {
    g: &'a R,
    dir: PathBuf,
    cfg: Cfg,
    reserve: HashSet<R::State>,
    /// The course's own history, with the joined player.
    pub book: Book,
    now: Option<(u64, Cycle<'a, R>)>,
}
impl<'a, R: Rules> Course<'a, R> {
    pub fn open(
        g: &'a R,
        dir: &Path,
        cfg: Cfg,
        reserve: HashSet<R::State>,
    ) -> Result<Course<'a, R>, String> {
        std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
        let book = Book::open(&dir.join("player.knot"), &cfg.text(g, &reserve))?;
        Ok(Course {
            g,
            dir: dir.into(),
            cfg,
            reserve,
            book,
            now: None,
        })
    }
    fn cycle(&self, i: u64) -> Result<Cycle<'a, R>, String> {
        let mut cfg = self.cfg.first;
        cfg.seed += i;
        let file = self.dir.join(format!("loop-{}.knot", i + 1));
        Cycle::open(self.g, &file, cfg, self.reserve.clone())
    }
    /// Practise, and keep it if it beats the holder without search.
    fn practise(&self, book: &mut Book, p: &practise::Cfg, seed: u64) -> Result<String, String> {
        let (g, holder) = (self.g, book.mind(book.tip)?);
        let now = book.generation(book.tip)? + 1;
        let seed = seed * 10_000 + now as u64;
        let next = practise::practise(g, &holder, p, &self.reserve, seed, |_, _, _| ());
        let c = &self.cfg.first;
        let (a, b) = (Ready::new(g, &next), Ready::new(g, &holder));
        let (points, games) = play::duel(
            g,
            &a,
            &b,
            c.pairs,
            c.opening,
            &self.reserve,
            seed,
            c.play.threads,
        );
        let accepted = points > 0.5;
        let pin = book.finish(now, &holder, &next, accepted)?;
        Ok(format!(
            "generation {now}: practice, {} games, {} patterns, {:.1}% against the holder in {} games, {} {}",
            p.steps * p.games,
            next.patterns.len(),
            100.0 * points,
            2 * games,
            if accepted { "ACCEPTED" } else { "rejected" },
            &name(&pin)[..12]
        ))
    }
    /// The next stage, in words. None when the course is over.
    pub fn step(&mut self) -> Result<Option<String>, String> {
        let c = self.cfg;
        for i in 0..c.loops {
            if self.book.generation(self.book.tip)? > 0 {
                break; // joined already
            }
            let mut cycle = match self.now.take() {
                Some((k, cycle)) if k == i => cycle,
                _ => self.cycle(i)?,
            };
            let at = cycle.book.generation(cycle.book.tip)?;
            if at < c.generations {
                let told = cycle.step()?;
                self.now = Some((i, cycle));
                return Ok(Some(format!("loop {} | {told}", i + 1)));
            }
            if at < c.generations + c.stages {
                let told = self.practise(&mut cycle.book, &c.long, c.first.seed + i)?;
                self.now = Some((i, cycle));
                return Ok(Some(format!("loop {} | {told}", i + 1)));
            }
        }
        let at = self.book.generation(self.book.tip)?;
        if at == 0 {
            let (mut all, mut from) = (vec![], vec![]);
            for i in 0..c.loops {
                let b = self.cycle(i)?.book;
                all.push(b.mind(b.tip)?);
                from.push(Source {
                    history: format!("loop-{}", i + 1),
                    generation: b.generation(b.tip)?,
                    pin: b.tip,
                });
            }
            let m = join::join(self.g, &all).ok_or("the loops have not found the same shapes")?;
            let pin = self.book.joined(1, &m, &from)?;
            return Ok(Some(format!(
                "joined | {} patterns from {}, {}",
                m.patterns.len(),
                (from.iter())
                    .map(|s| name(&s.pin)[..12].to_string())
                    .collect::<Vec<_>>()
                    .join(" and "),
                &name(&pin)[..12]
            )));
        }
        if at < 1 + c.last {
            // The book is opened again, so that the course can be asked meanwhile.
            let mut book = Book::open(
                &self.dir.join("player.knot"),
                &self.cfg.text(self.g, &self.reserve),
            )?;
            let told = self.practise(&mut book, &c.end, c.first.seed + c.loops)?;
            self.book = book;
            return Ok(Some(format!("joined | {told}")));
        }
        Ok(None)
    }
}

#[cfg(test)]
mod tests {
    use super::super::games::Othello;
    use super::*;
    use crate::game::TTT;

    fn small(threads: usize) -> Cfg {
        let mut c = Cfg::new(3, threads);
        let f = &mut c.first;
        (f.play.games, f.play.sims, f.pairs, f.look) = (40, 20, 30, 200);
        (f.grow.rounds, f.grow.block, f.opening) = (8, 4, 2);
        for p in [f.practise.as_mut().unwrap(), &mut c.long, &mut c.end] {
            (p.steps, p.games, p.every, p.opening) = (3, 64, 2, 2);
        }
        (c.generations, c.stages, c.last) = (1, 1, 1);
        c
    }
    /// Stopped after every stage and with other threads, it ends in the same commit.
    fn ends_the_same<R: Rules>(g: &R) {
        let dir = |n| {
            std::env::temp_dir().join(format!(
                "zero-course-{}-{}-{n}",
                std::process::id(),
                g.name()
            ))
        };
        let (one, two) = (dir(1), dir(2));
        let mut whole = Course::open(g, &one, small(4), HashSet::new()).unwrap();
        let mut stages = 0;
        while whole.step().unwrap().is_some() {
            stages += 1;
            let mut again = Course::open(g, &two, small(2), HashSet::new()).unwrap();
            again.step().unwrap().unwrap();
        }
        assert_eq!(stages, 2 * 2 + 2);
        let mut again = Course::open(g, &two, small(2), HashSet::new()).unwrap();
        assert!(again.step().unwrap().is_none());
        assert_eq!(whole.book.tip, again.book.tip);
        // Every generation after the joining says what it was joined from, and
        // what it names is there.
        let history = whole.book.history().unwrap();
        assert!(whole.book.sources(history[0]).unwrap().is_empty());
        for pin in &history[1..] {
            let from = whole.book.sources(*pin).unwrap();
            assert_eq!(from.len(), 2);
            for (i, s) in from.iter().enumerate() {
                let b = whole.cycle(i as u64).unwrap().book;
                assert_eq!((s.pin, s.generation), (b.tip, 2));
                assert_eq!(s.history, format!("loop-{}", i + 1));
                assert!(!b.mind(s.pin).unwrap().patterns.is_empty());
            }
        }
        assert!(!whole.book.mind(whole.book.tip).unwrap().patterns.is_empty());
        let mut other = small(4);
        other.long.steps += 1;
        assert!(Course::open(g, &two, other, HashSet::new()).is_err());
        drop((whole, again));
        for d in [one, two] {
            std::fs::remove_dir_all(d).unwrap();
        }
    }
    #[test]
    fn a_stopped_course_ends_the_same_in_two_games() {
        ends_the_same(&TTT);
        ends_the_same(&Othello);
    }
}
