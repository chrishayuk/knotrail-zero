//! The learning loop: play, revise the evaluation, revise the policy, judge
//! each candidate in a match, and go on with what was accepted.
//!
//! Knotrail is the only place that holds its state. The games are not stored:
//! they follow from the mind that played them and the setup, so a loop that is
//! opened again plays them again. A step gives the same commit whether the loop
//! was stopped before it or not.
use crate::arena::{play_match, Kind, Score};
use crate::game::{Game, State, TTT};
use crate::knot::{Evaluator, Progress};
use crate::learn;
use crate::mind::Mind;
use crate::rng::Rng;
use crate::selfplay::{self_play, Play, Sample};
use crate::teach::{self, Lesson};
use std::collections::BTreeMap;
use std::path::Path;
use std::time::{Duration, Instant};

/// One game in so many is held out.
const HELD_OUT: u32 = 10;
/// Decides the order of the lessons.
const LESSON_SEED: u64 = 900_000;
/// Generations of games that a revision learns from.
const WINDOW: u32 = 3;
/// Rounds of growth that the policy gets in one generation.
const POLICY_ROUNDS: usize = 4;
/// Each generation has its own random numbers for every purpose.
const PLAY_SEEDS: u64 = 1000;
const VALUE_GATE_SEEDS: u64 = 77;
const POLICY_GATE_SEEDS: u64 = 78;

fn is_held_out(s: &Sample) -> bool {
    s.game.is_multiple_of(HELD_OUT)
}
/// What the evaluation should say: half the result, half what the search
/// thought.
pub fn targets(samples: &[Sample], hold: bool) -> Vec<(State, f64)> {
    samples
        .iter()
        .filter(|s| is_held_out(s) == hold)
        .map(|s| (s.s, 0.5 * s.z + 0.5 * s.q))
        .collect()
}
/// The searched positions as lessons, of held-out games or of the others.
pub fn lessons(game: &Game, samples: &[Sample], hold: bool) -> Vec<Lesson> {
    let mut out: Vec<Lesson> = samples
        .iter()
        .filter(|s| is_held_out(s) == hold)
        .filter_map(|s| {
            let total: u32 = s.visits.iter().sum();
            let visits = &s.visits[..game.moves(&s.s).n as usize];
            (total > 0).then(|| Lesson {
                s: s.s,
                share: visits.iter().map(|&n| n as f64 / total as f64).collect(),
            })
        })
        .collect();
    // Lessons are drawn from all over, not game after game.
    let mut rng = Rng::new(LESSON_SEED);
    for i in (1..out.len()).rev() {
        out.swap(i, rng.below(i + 1));
    }
    out
}

/// Everything that decides how the loop goes, and the number of threads,
/// which does not.
#[derive(Clone, Debug)]
pub struct Setup {
    pub game: Game,
    pub seed: u64,
    /// Games of self-play in a generation, and simulations a move.
    pub games: usize,
    pub sims: u32,
    /// A match that judges a candidate has twice as many games.
    pub pairs: usize,
    /// Random moves at the start of its games.
    pub opening: usize,
    /// Points that a candidate needs. It has already predicted held-out games
    /// better, so it replaces the holder unless it plays worse. A higher bar,
    /// such as the 55% of AlphaGo Zero, stalls in a game that good players
    /// draw.
    pub gate: f64,
    pub warm: usize,
    pub wander: f64,
    pub prove: bool,
    pub value: learn::Cfg,
    /// None leaves the policy out of the loop.
    pub policy: Option<teach::Cfg>,
    pub threads: usize,
}
impl Setup {
    pub fn usual(game: Game, seed: u64, threads: usize) -> Setup {
        let small = game == TTT;
        let mut value = learn::Cfg::new(threads);
        value.span = (game.w.min(game.h) as i32).min(4);
        Setup {
            game,
            seed,
            games: if small { 600 } else { 1200 },
            sims: if small { 50 } else { 200 },
            pairs: 50,
            opening: if small { 2 } else { 4 },
            gate: 0.5,
            warm: if small { 3 } else { 8 },
            wander: if small { 0.1 } else { 0.03 },
            prove: false,
            value,
            policy: None,
            threads,
        }
    }
    pub fn with_policy(mut self) -> Setup {
        self.policy = Some(teach::Cfg {
            rounds: POLICY_ROUNDS,
            ..teach::Cfg::new(self.threads)
        });
        self
    }
    /// The setup as it is stored, without the threads.
    fn text(&self) -> String {
        let mut s = self.clone();
        (s.threads, s.value.threads) = (0, 0);
        if let Some(policy) = &mut s.policy {
            policy.threads = 0;
        }
        format!("{s:?}")
    }
    fn last_part(&self) -> u32 {
        self.policy.is_some() as u32
    }
}

/// What a step did, in words for a person, and its verdict.
#[derive(Clone, Debug)]
pub struct Step {
    pub generation: u32,
    pub part: u32,
    pub accepted: bool,
    /// The last step of its generation.
    pub ends: bool,
    pub told: Vec<String>,
    /// What it took to publish the step.
    pub storing: Duration,
}

pub struct Cycle {
    pub setup: Setup,
    pub book: Evaluator,
    /// What the loop goes on with.
    pub mind: Mind,
    pub at: Progress,
    games: BTreeMap<u32, Vec<Sample>>,
}
impl Cycle {
    /// Go on with the loop in a file, or begin it there.
    pub fn open(file: &Path, setup: Setup) -> Result<Cycle, String> {
        let text = setup.text();
        let mut book = if file.exists() {
            Evaluator::open(file)?
        } else {
            Evaluator::create(file, &setup.game)?
        };
        let at = match book.progress(book.tip)? {
            Some(at) if at.setup == text => at,
            Some(at) => {
                return Err(format!(
                    "the loop in this file has another setup:\n{}\nnot\n{text}",
                    at.setup
                ))
            }
            None => {
                let at = Progress {
                    setup: text,
                    generation: 0,
                    part: setup.last_part(),
                };
                book.pass(&at, "the loop begins")?;
                at
            }
        };
        Ok(Cycle {
            mind: book.mind(book.tip)?,
            games: BTreeMap::new(),
            setup,
            book,
            at,
        })
    }
    /// The mind at the end of each finished generation, from the graph.
    pub fn generations(&self) -> Result<BTreeMap<u32, Mind>, String> {
        let mut out = BTreeMap::new();
        for r in self.book.history()? {
            if let Some(p) = self.book.progress(r.commit)? {
                if p.part == self.setup.last_part() {
                    out.insert(p.generation, self.book.mind(r.commit)?);
                }
            }
        }
        Ok(out)
    }
    /// The games that a mind plays at the end of its generation.
    fn play(&self, generation: u32, mind: &Mind) -> Vec<Sample> {
        let s = &self.setup;
        let (model, policy) = (mind.model.compile(&s.game), mind.policy.compile(&s.game));
        let known = !mind.model.terms.is_empty();
        let ordered = policy.terms() > 0;
        let play = Play {
            games: s.games,
            sims: s.sims,
            kind: match (generation, ordered) {
                (0, _) => Kind::Rollout,
                (_, true) => Kind::Ordered,
                (_, false) => Kind::Lookahead,
            },
            warm: s.warm,
            wander: s.wander,
            threads: s.threads,
            prove: s.prove,
        };
        self_play(
            &s.game,
            known.then_some(&model),
            ordered.then_some(&policy),
            &play,
            s.seed * PLAY_SEEDS + generation as u64,
            generation * s.games as u32,
        )
    }
    /// The games of a finished generation, played again if they are not held.
    pub fn experience(&mut self, generation: u32) -> Result<&[Sample], String> {
        if !self.games.contains_key(&generation) {
            let is_now = generation == self.at.generation && self.at.part == self.setup.last_part();
            let mind = if is_now {
                self.mind.clone()
            } else {
                let mut all = self.generations()?;
                all.remove(&generation)
                    .ok_or(format!("generation {generation} is not finished"))?
            };
            let games = self.play(generation, &mind);
            self.games.insert(generation, games);
        }
        Ok(&self.games[&generation])
    }
    /// The next step, finished and published when this returns.
    pub fn step(&mut self) -> Result<Step, String> {
        let is_end = self.at.part == self.setup.last_part();
        let at = Progress {
            setup: self.at.setup.clone(),
            generation: self.at.generation + is_end as u32,
            part: if is_end { 0 } else { self.at.part + 1 },
        };
        let oldest = at.generation.saturating_sub(WINDOW);
        self.games.retain(|g, _| *g >= oldest);
        let mut window = vec![];
        for g in (oldest..at.generation).rev() {
            window.extend_from_slice(self.experience(g)?);
        }
        let (candidate, mut told) = match at.part {
            0 => self.revise_value(&window, at.generation),
            _ => self.revise_policy(&window, at.generation),
        };
        let mut step = Step {
            generation: at.generation,
            part: at.part,
            accepted: false,
            ends: at.part == self.setup.last_part(),
            told: vec![],
            storing: Duration::ZERO,
        };
        let Some(candidate) = candidate else {
            let start = Instant::now();
            self.book.pass(&at, &told[0])?;
            step.storing = start.elapsed();
            step.told = told;
            self.at = at;
            return Ok(step);
        };
        let gate = self.judge(&candidate, at.part, at.generation);
        step.accepted = gate.points() >= self.setup.gate;
        let (what, terms) = match at.part {
            0 => ("", candidate.model.terms.len()),
            _ => ("policy ", candidate.policy.terms.len()),
        };
        let verdict = if step.accepted {
            "ACCEPTED"
        } else {
            "rejected"
        };
        let end = format!(
            "{terms} terms | against the holder {} | {verdict}",
            gate.show()
        );
        let why = format!("generation {}: {what}{end}", at.generation);
        let start = Instant::now();
        if step.accepted {
            self.book.accept(&candidate, &at, &why)?;
            self.mind = candidate;
        } else {
            self.book.reject(&candidate, &at, &why)?;
        }
        step.storing = start.elapsed();
        told[0] = format!("{} | {end}", told[0]);
        step.told = told;
        self.at = at;
        Ok(step)
    }
    fn judge(&self, candidate: &Mind, part: u32, generation: u32) -> Score {
        let s = &self.setup;
        let seeds = if part == 0 {
            VALUE_GATE_SEEDS
        } else {
            POLICY_GATE_SEEDS
        };
        play_match(
            &s.game,
            &candidate.player(&s.game, s.sims),
            &self.mind.player(&s.game, s.sims),
            s.pairs,
            s.opening,
            s.seed * seeds + generation as u64,
            s.threads,
        )
    }
    fn revise_value(&self, window: &[Sample], generation: u32) -> (Option<Mind>, Vec<String>) {
        let s = &self.setup;
        let (train, hold) = (targets(window, false), targets(window, true));
        let seed = s.seed * PLAY_SEEDS + generation as u64;
        let model = &self.mind.model;
        let (model, r) = learn::revise(&s.game, model, &train, &hold, &s.value, generation, seed);
        let mut told = vec![format!(
            "generation {generation}: train {} hold {} | held-out error {:.4} -> fitted {:.4} -> grown {:.4} | +{} terms in {} rounds, -{}",
            train.len(), hold.len(), r.hold_before, r.hold_fitted, r.hold_after, r.added.len(), r.rounds_kept, r.dropped
        )];
        told.extend((r.added.iter()).map(|(shown, gain)| format!("    new {gain:.4} {shown}")));
        let policy = self.mind.policy.clone();
        (Some(Mind { model, policy }), told)
    }
    /// None while there is no evaluation yet that a policy could serve.
    fn revise_policy(&self, window: &[Sample], generation: u32) -> (Option<Mind>, Vec<String>) {
        let s = &self.setup;
        let cfg = match &s.policy {
            Some(cfg) if !self.mind.model.terms.is_empty() => cfg,
            _ => {
                return (
                    None,
                    vec![format!("    policy {generation}: nothing to order yet")],
                )
            }
        };
        let (policy, progress) = teach::revise(
            &s.game,
            &self.mind.policy,
            &lessons(&s.game, window, false),
            &lessons(&s.game, window, true),
            cfg,
            generation,
            s.seed * PLAY_SEEDS + generation as u64,
        );
        let told = format!(
            "    policy {generation}: held-out cross entropy {:.4} -> {:.4}",
            progress[0].held_out,
            progress[progress.len() - 1].held_out
        );
        let model = self.mind.model.clone();
        (Some(Mind { model, policy }), vec![told])
    }
}
