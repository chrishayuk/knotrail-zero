//! The learning loop: play, revise the evaluation, revise the policy, judge
//! each candidate in a match, and go on with what was accepted.
//!
//! Knotrail is the only place that holds its state. The games are not stored:
//! they follow from the mind that played them and the setup, so a loop that is
//! opened again plays them again. A step gives the same commit whether the loop
//! was stopped before it or not.
use crate::arena::{Fixture, Kind, Score};
use crate::game::{Game, State};
use crate::gate::{Gate, Verdict};
use crate::knot::{Evaluator, Progress};
use crate::learn;
use crate::mind::Mind;
use crate::rng::Rng;
use crate::selfplay::{self_play, Past, Play, Sample, Side};
use crate::setup::Setup;
use crate::starts::starts;
use crate::teach::{self, Lesson};
use std::collections::{BTreeMap, HashSet};
use std::path::Path;
use std::time::{Duration, Instant};

/// One game in so many is held out.
const HELD_OUT: u32 = 10;
/// Decides the order of the lessons.
const LESSON_SEED: u64 = 900_000;
/// Each generation has its own random numbers for every purpose.
const PLAY_SEEDS: u64 = 1000;
const VALUE_GATE_SEEDS: u64 = 77;
const POLICY_GATE_SEEDS: u64 = 78;

fn is_held_out(s: &Sample) -> bool {
    s.game.is_multiple_of(HELD_OUT)
}
/// The samples of the games that reach none of these positions.
fn without(mut samples: Vec<Sample>, reserve: &[State]) -> Vec<Sample> {
    let reserve: HashSet<State> = reserve.iter().copied().collect();
    let met: HashSet<u32> = (samples.iter())
        .filter(|s| reserve.contains(&s.s))
        .map(|s| s.game)
        .collect();
    samples.retain(|s| !met.contains(&s.game));
    samples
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

/// What a step did, in words for a person, and its verdict.
#[derive(Clone, Debug)]
pub struct Step {
    pub generation: u32,
    pub part: u32,
    /// None if there was no candidate.
    pub verdict: Option<Verdict>,
    /// The last step of its generation.
    pub ends: bool,
    pub told: Vec<String>,
    /// What it took to publish the step.
    pub storing: Duration,
}

/// A mind made ready for self-play.
struct Compiled {
    model: crate::model::Compiled,
    policy: crate::policy::CompiledPolicy,
}
impl Compiled {
    fn of(game: &Game, mind: &Mind) -> Compiled {
        Compiled {
            model: mind.model.compile(game),
            policy: mind.policy.compile(game),
        }
    }
    fn side(&self) -> Side<'_> {
        // What has learned nothing yet judges by playouts.
        let known = (self.model.terms() > 0).then_some(&self.model);
        let ordered = (self.policy.terms() > 0).then_some(&self.policy);
        Side {
            kind: if ordered.is_some() {
                Kind::Ordered
            } else {
                Kind::Lookahead
            },
            model: known,
            policy: ordered,
        }
    }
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
        let book = if file.exists() {
            Evaluator::open(file)?
        } else {
            Evaluator::create(file, &setup.game)?
        };
        Self::with(book, setup)
    }
    /// Go on with the line of history that the book is open at.
    pub fn with(mut book: Evaluator, setup: Setup) -> Result<Cycle, String> {
        let text = setup.text();
        let at = match book.progress(book.tip)? {
            Some(at) if setup.is_stored_as(&at.setup) => at,
            Some(at) => {
                return Err(format!(
                    "the loop in this file has another setup or other rules:\n{}\nnot\n{text}",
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
    fn play(&self, generation: u32, mind: &Mind) -> Result<Vec<Sample>, String> {
        let history = if self.setup.variant.past > 0.0 || self.setup.variant.starts.is_some() {
            self.generations()?
        } else {
            BTreeMap::new()
        };
        Ok(self.play_with(generation, mind, &history))
    }
    /// Replay a whole training population for overlap audits. Read the
    /// revision history once and keep just one generation of games at a time.
    pub fn replay_samples(&self, mut observe: impl FnMut(u32, &[Sample])) -> Result<(), String> {
        let history = self.generations()?;
        let last = *history.keys().next_back().ok_or("no complete generation")?;
        for g in 0..last {
            let mind = history.get(&g).ok_or("incomplete history")?;
            observe(g, &self.play_with(g, mind, &history));
        }
        Ok(())
    }
    fn play_with(&self, generation: u32, mind: &Mind, all: &BTreeMap<u32, Mind>) -> Vec<Sample> {
        let s = &self.setup;
        let me = Compiled::of(&s.game, mind);
        let mut earlier = vec![];
        if s.variant.past > 0.0 || s.variant.starts.is_some() {
            let learned = all.range(..generation).map(|m| m.1);
            earlier.extend(
                learned
                    .filter(|m| !m.model.terms.is_empty())
                    .map(|m| Compiled::of(&s.game, m)),
            );
        }
        let players: Vec<Side> = earlier.iter().map(|m| m.side()).collect();
        let past = Past {
            players: &players,
            share: s.variant.past,
        };
        let seed = s.seed_at(generation) * PLAY_SEEDS + generation as u64;
        let begun = match s.variant.starts {
            Some((kind, share)) => {
                let models: Vec<_> = earlier.iter().map(|m| &m.model).collect();
                let count = (share * s.games as f64).round() as usize;
                starts(&s.game, kind, &models, count, seed)
            }
            None => vec![],
        };
        let play = Play {
            games: s.games,
            sims: s.sims,
            warm: s.warm,
            wander: s.wander,
            threads: s.threads,
            prove: s.prove,
            noise: s.variant.noise,
        };
        let samples = self_play(
            &s.game,
            me.side(),
            past,
            &begun,
            &play,
            seed,
            generation * s.games as u32,
        );
        match s.variant.reserve {
            Some(reserve) => without(samples, reserve),
            None => samples,
        }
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
            let games = self.play(generation, &mind)?;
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
        let oldest = at.generation.saturating_sub(self.setup.variant.window);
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
            verdict: None,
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
        let (score, verdict) = self.judge(&candidate, at.part, at.generation);
        step.verdict = Some(verdict);
        let (what, terms) = match at.part {
            0 => ("", candidate.model.terms.len()),
            _ => ("policy ", candidate.policy.terms.len()),
        };
        let end = format!(
            "{terms} terms | against the holder {} | {}",
            score.show(),
            verdict.word()
        );
        let why = format!("generation {}: {what}{end}", at.generation);
        let start = Instant::now();
        if verdict.is_accepted() {
            self.book.accept(&candidate, &at, &why)?;
            self.mind = candidate;
        } else {
            self.book.refuse(&candidate, &at, verdict, &why)?;
        }
        step.storing = start.elapsed();
        told[0] = format!("{} | {end}", told[0]);
        step.told = told;
        self.at = at;
        Ok(step)
    }
    fn judge(&self, candidate: &Mind, part: u32, generation: u32) -> (Score, Verdict) {
        let s = &self.setup;
        let seeds = if part == 0 {
            VALUE_GATE_SEEDS
        } else {
            POLICY_GATE_SEEDS
        };
        let gate = match s.variant.adaptive {
            _ if s.variant.ungated => Gate::Always,
            Some(pairs) => Gate::Adaptive { pairs },
            None => Gate::Fixed {
                pairs: s.pairs,
                bar: s.gate,
            },
        };
        let fixture = Fixture {
            game: s.game,
            opening: s.opening,
            seed: s.seed_at(generation) * seeds + generation as u64,
            threads: s.threads,
        };
        gate.judge(
            &fixture,
            &candidate.player(&s.game, s.sims),
            &self.mind.player(&s.game, s.sims),
        )
    }
    fn revise_value(&self, window: &[Sample], generation: u32) -> (Option<Mind>, Vec<String>) {
        let s = &self.setup;
        let (train, hold) = (targets(window, false), targets(window, true));
        let seed = s.seed_at(generation) * PLAY_SEEDS + generation as u64;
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
            s.seed_at(generation) * PLAY_SEEDS + generation as u64,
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
