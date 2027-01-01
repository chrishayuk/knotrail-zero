//! Everything that decides how a learning loop goes, and how that is stored.
use crate::game::{Game, State, TTT};
use crate::mcts::Noise;
use crate::starts::Kind;
use crate::{learn, teach};
use std::fmt::Debug;

/// The version of the rules: the constants and the code of the loop, the
/// learner, the search and the random numbers, which decide a result as much
/// as the setup does. Raise it with every change that could change a result.
/// A loop of other rules is refused, and so never has steps of two programs.
pub const RULES: u32 = 1;
/// Generations of games that a revision learns from.
const WINDOW: u32 = 3;
/// Rounds of growth that the policy gets in one generation.
const POLICY_ROUNDS: usize = 4;

/// Where a loop departs from the first one, which has none of this.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Variant {
    /// The adaptive gate with so many pairs at most, and not the fixed one.
    pub adaptive: Option<usize>,
    /// No gate at all: every candidate is accepted. It wins over `adaptive`.
    pub ungated: bool,
    /// Generations of games that a revision learns from.
    pub window: u32,
    /// Share of the games of self-play that are against an earlier holder.
    pub past: f64,
    /// Other random numbers from a generation on: that generation and the
    /// seed. For histories that leave the first one there.
    pub reseed: Option<(u32, u64)>,
    /// Games that do not begin at the empty board: where, and what share.
    pub starts: Option<(Kind, f64)>,
    pub noise: Option<Noise>,
    /// Positions kept for a later examination. A game of self-play that
    /// reaches one of them teaches nothing. Give mirror images too.
    pub reserve: Option<&'static [State]>,
}
impl Default for Variant {
    fn default() -> Variant {
        Variant {
            adaptive: None,
            ungated: false,
            window: WINDOW,
            past: 0.0,
            reseed: None,
            starts: None,
            noise: None,
            reserve: None,
        }
    }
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
    pub variant: Variant,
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
            variant: Variant::default(),
        }
    }
    pub fn with_policy(mut self) -> Setup {
        self.policy = Some(teach::Cfg {
            rounds: POLICY_ROUNDS,
            ..teach::Cfg::new(self.threads)
        });
        self
    }
    /// The setup as it is stored: one `name value` line for each thing that
    /// decides a result, so not the threads. The first line is the version of
    /// the rules. A variant is named only where there is one, so that what is
    /// added later does not refuse the loops of today.
    pub fn text(&self) -> String {
        // Taken apart by name: a field that is added and forgotten here does
        // not compile.
        let Setup {
            game,
            seed,
            games,
            sims,
            pairs,
            opening,
            gate,
            warm,
            wander,
            prove,
            value,
            policy,
            threads: _,
            variant,
        } = self;
        let mut out = format!("rules {RULES}\n");
        let mut put = |name: &str, value: &dyn Debug| {
            out.push_str(&format!("{name} {value:?}\n"));
        };
        put("game", &game.name);
        put("seed", seed);
        put("games", games);
        put("sims", sims);
        put("pairs", pairs);
        put("opening", opening);
        put("gate", gate);
        put("warm", warm);
        put("wander", wander);
        put("prove", prove);
        value_lines(value, &mut put);
        if let Some(policy) = policy {
            policy_lines(policy, &mut put);
        }
        let usual = Variant::default();
        if let Some(pairs) = variant.adaptive {
            put("variant.adaptive", &pairs);
        }
        if variant.window != usual.window {
            put("variant.window", &variant.window);
        }
        if variant.past != usual.past {
            put("variant.past", &variant.past);
        }
        if variant.ungated {
            put("variant.ungated", &true);
        }
        if let Some(starts) = variant.starts {
            put("variant.starts", &starts);
        }
        if let Some(noise) = variant.noise {
            put("variant.noise", &(noise.share, noise.alpha));
        }
        if let Some(reseed) = variant.reseed {
            put("variant.reseed", &reseed);
        }
        if let Some(reserve) = variant.reserve {
            put("variant.reserve", &(reserve.len(), mark(reserve)));
        }
        out
    }
    /// The seed of a generation.
    pub fn seed_at(&self, generation: u32) -> u64 {
        match self.variant.reseed {
            Some((from, seed)) if generation >= from => seed,
            _ => self.seed,
        }
    }
    /// Whether a stored text is of this setup and of these rules. The loops of
    /// 27 December 2026 were stored as Rust's own text, without a version:
    /// they are of the first rules.
    pub fn is_stored_as(&self, text: &str) -> bool {
        text == self.text() || (RULES == 1 && Some(text) == self.first_text().as_deref())
    }
    fn first_text(&self) -> Option<String> {
        if self.variant != Variant::default() {
            return None;
        }
        let mut s = self.clone();
        (s.threads, s.value.threads) = (0, 0);
        if let Some(policy) = &mut s.policy {
            policy.threads = 0;
        }
        let text = format!("{s:?}");
        Some(text.replace(&format!(", variant: {:?}", s.variant), ""))
    }
    pub fn last_part(&self) -> u32 {
        self.policy.is_some() as u32
    }
}

/// Tells one list of positions from another, in whatever order they come.
fn mark(list: &[State]) -> u64 {
    let mut list = list.to_vec();
    list.sort();
    (list.iter().flat_map(|s| [s.mine, s.theirs]))
        .flat_map(u64::to_le_bytes)
        .fold(0xcbf29ce484222325, |h, b| {
            (h ^ b as u64).wrapping_mul(0x100000001b3)
        })
}

fn value_lines(cfg: &learn::Cfg, put: &mut dyn FnMut(&str, &dyn Debug)) {
    let learn::Cfg {
        span,
        cells,
        rounds,
        grow,
        passes,
        rate,
        gain,
        better,
        terms,
        scored,
        beam,
        children,
        thrift,
        alike,
        threads: _,
    } = cfg;
    put("value.span", span);
    put("value.cells", cells);
    put("value.rounds", rounds);
    put("value.grow", grow);
    put("value.passes", passes);
    put("value.rate", rate);
    put("value.gain", gain);
    put("value.better", better);
    put("value.terms", terms);
    put("value.scored", scored);
    put("value.beam", beam);
    put("value.children", children);
    put("value.thrift", thrift);
    put("value.alike", alike);
}
fn policy_lines(cfg: &teach::Cfg, put: &mut dyn FnMut(&str, &dyn Debug)) {
    let teach::Cfg {
        reach,
        cells,
        rounds,
        grow,
        passes,
        batch,
        rate,
        decay,
        better,
        scored,
        beam,
        children,
        thrift,
        threads: _,
    } = cfg;
    put("policy.reach", reach);
    put("policy.cells", cells);
    put("policy.rounds", rounds);
    put("policy.grow", grow);
    put("policy.passes", passes);
    put("policy.batch", batch);
    put("policy.rate", rate);
    put("policy.decay", decay);
    put("policy.better", better);
    put("policy.scored", scored);
    put("policy.beam", beam);
    put("policy.children", children);
    put("policy.thrift", thrift);
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::C4;

    /// What the file of the full run of 27 December 2026 holds.
    const FIRST: &str = r#"Setup { game: Game { name: "connect-four", w: 7, h: 6, k: 4, gravity: true }, seed: 1, games: 2000, sims: 300, pairs: 50, opening: 4, gate: 0.5, warm: 8, wander: 0.03, prove: false, value: Cfg { span: 4, cells: 6, rounds: 4, grow: 6, passes: 12, rate: 0.02, gain: 0.002, better: 0.0005, terms: 160, scored: 20000, beam: 32, children: 3, thrift: 0.95, alike: 0.85, threads: 0 }, policy: Some(Cfg { reach: 3, cells: 5, rounds: 4, grow: 8, passes: 4, batch: 64, rate: 0.02, decay: 1e-5, better: 0.0005, scored: 12000, beam: 24, children: 3, thrift: 0.97, threads: 0 }), threads: 0 }"#;

    fn full(threads: usize) -> Setup {
        let mut s = Setup::usual(C4, 1, threads).with_policy();
        (s.games, s.sims) = (2000, 300);
        s
    }
    #[test]
    fn the_files_of_the_first_loops_are_still_known() {
        assert!(full(11).is_stored_as(FIRST));
        let mut other = full(11);
        other.seed = 2;
        assert!(!other.is_stored_as(FIRST));
    }
    #[test]
    fn a_text_is_for_one_setup_and_one_version_of_the_rules() {
        let setup = full(4);
        assert_eq!(setup.text(), full(9).text());
        assert!(setup.is_stored_as(&setup.text()));
        let version = format!("rules {RULES}\n");
        assert!(setup.text().starts_with(&version));
        let later = setup.text().replace(&version, "rules 999\n");
        assert!(!setup.is_stored_as(&later));
        // Every kind of change gives another text, and none is the first text.
        let changes: [fn(&mut Setup); 10] = [
            |s| s.wander = 0.04,
            |s| s.value.beam += 1,
            |s| s.policy = None,
            |s| s.variant.adaptive = Some(2000),
            |s| s.variant.window = 10,
            |s| s.variant.past = 0.25,
            |s| s.variant.reseed = Some((2, 5)),
            |s| s.variant.ungated = true,
            |s| s.variant.starts = Some((Kind::Mixed, 0.5)),
            |s| {
                s.variant.noise = Some(Noise {
                    share: 0.25,
                    alpha: 1.0,
                })
            },
        ];
        for change in changes {
            let mut other = setup.clone();
            change(&mut other);
            assert_ne!(other.text(), setup.text());
            assert!(!other.is_stored_as(&setup.text()) && !other.is_stored_as(FIRST));
        }
    }
}
