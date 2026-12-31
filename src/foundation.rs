//! Research authority over a pair of legal actions. Both game adapters supply
//! XII observations and paired continuations. Learn owns the matched comparison.
//! Every accepted predicate remains a discovery primitive unless explicitly masked.
mod store;
use crate::knot::say;
use knotrail_learn::{qualify, Matched};
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
pub use store::{acquire, begin, change, inspect, restore, step};

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum Game {
    ConnectFour,
    Othello,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Case {
    pub id: String,
    pub actions: [u8; 2],
    pub features: [i64; 15],
    // First two pairs use policy continuations, last four use random continuations.
    pub outcomes: [i8; 12],
}
impl Case {
    fn delta(&self) -> i64 {
        self.outcomes
            .as_chunks::<2>()
            .0
            .iter()
            .enumerate()
            .map(|(i, p)| (if i < 2 { 2 } else { 1 }) * (i64::from(p[1]) - i64::from(p[0])))
            .sum()
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Panel {
    pub game: Game,
    pub source: String,
    pub rows: Vec<Case>,
}
impl Panel {
    fn validate(&self, game: Game, seen: &mut HashSet<String>) -> Result<(), String> {
        let max = if game == Game::ConnectFour { 7 } else { 64 };
        if self.game != game
            || self.source.is_empty()
            || self.rows.is_empty()
            || self.rows.iter().any(|r| {
                r.id.is_empty()
                    || !seen.insert(r.id.clone())
                    || r.actions[0] == r.actions[1]
                    || r.actions.iter().any(|&a| a >= max)
                    || r.outcomes.iter().any(|y| !(-1..=1).contains(y))
            })
        {
            return Err("invalid, duplicated or overlapping decision evidence".into());
        }
        Ok(())
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Evidence {
    pub discovery: Panel,
    pub qualification: Panel,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
struct Rule {
    parent: Option<usize>,
    feature: usize,
    cut: i64,
    above: bool,
    challenge: bool,
}
impl Rule {
    fn applies(self, x: &[i64; 15], active: &[bool]) -> bool {
        self.parent.is_none_or(|i| active[i]) && (x[self.feature] > self.cut) == self.above
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Authority {
    pub discovery: bool,
    pub execution: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct Entry {
    rule: Rule,
    accepted: bool,
    authority: Authority,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Program {
    game: Game,
    entries: Vec<Entry>,
}
impl Program {
    // Withdrawal from scoring never erases a descendant's structural input.
    fn run(&self, x: &[i64; 15]) -> (bool, Vec<bool>) {
        let mut active = Vec::with_capacity(self.entries.len());
        let mut change = false;
        for item in &self.entries {
            let hit = item.accepted && item.rule.applies(x, &active);
            if hit && item.authority.execution {
                change = item.rule.challenge;
            }
            active.push(hit);
        }
        (change, active)
    }
    /// Works without rollout outcomes or training state.
    pub fn choose(&self, actions: [u8; 2], features: &[i64; 15]) -> u8 {
        actions[self.run(features).0 as usize]
    }
    fn grant(&mut self, index: usize, permission: Authority) -> Result<(), String> {
        let item = self.entries.get_mut(index).ok_or("unknown proposal")?;
        if !item.accepted {
            return Err("qualification required".into());
        }
        item.authority = permission;
        Ok(())
    }
    fn measure(&self, panel: &Panel) -> Vec<(String, Option<i64>)> {
        panel
            .rows
            .iter()
            .map(|r| {
                let change = self.choose(r.actions, &r.features) == r.actions[1];
                (r.id.clone(), Some(if change { r.delta() } else { 0 }))
            })
            .collect()
    }
    fn propose(&self, panel: &Panel) -> Result<(Rule, i64, usize), String> {
        let states: Vec<_> = panel.rows.iter().map(|r| self.run(&r.features)).collect();
        let previous: HashSet<_> = self.entries.iter().map(|e| e.rule).collect();
        let parents = std::iter::once(None).chain(
            self.entries
                .iter()
                .enumerate()
                .filter(|(_, e)| e.authority.discovery)
                .map(|(i, _)| Some(i)),
        );
        let mut best = None;
        let mut examined = 0;
        for parent in parents {
            for feature in 0..15 {
                let mut col: Vec<_> = panel.rows.iter().map(|r| r.features[feature]).collect();
                col.sort_unstable();
                let mut cuts: Vec<_> = (1..32).map(|q| col[col.len() * q / 32]).collect();
                cuts.dedup();
                for cut in cuts {
                    for above in [false, true] {
                        for challenge in [true, false] {
                            let rule = Rule {
                                parent,
                                feature,
                                cut,
                                above,
                                challenge,
                            };
                            if previous.contains(&rule) {
                                continue;
                            }
                            examined += 1;
                            let gain: i64 = panel
                                .rows
                                .iter()
                                .zip(&states)
                                .filter(|(r, (now, active))| {
                                    *now != challenge && rule.applies(&r.features, active)
                                })
                                .map(|(r, _)| if challenge { r.delta() } else { -r.delta() })
                                .sum();
                            if gain > 0 && best.is_none_or(|(_, score)| gain > score) {
                                best = Some((rule, gain))
                            }
                        }
                    }
                }
            }
        }
        best.map(|(r, g)| (r, g, examined))
            .ok_or("no improving untried predicate".into())
    }
}

fn accept(m: &Matched) -> bool {
    m.net > 0
        && m.scored_pairs > 0
        && m.lost_coverage == 0
        && m.gained_coverage == 0
        && m.both_absent == 0
}
fn compare(a: &Program, b: &Program, p: &Panel) -> Result<Matched, String> {
    qualify(&a.measure(p), &b.measure(p)).map_err(say)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn structural_use_survives_both_withdrawals() {
        let mut p = Program {
            game: Game::Othello,
            entries: vec![],
        };
        for i in 0..2 {
            p.entries.push(Entry {
                rule: Rule {
                    parent: if i == 1 { Some(0) } else { None },
                    feature: i,
                    cut: 0,
                    above: true,
                    challenge: true,
                },
                accepted: true,
                authority: Authority {
                    discovery: true,
                    execution: true,
                },
            });
        }
        let mut x = [0; 15];
        x[0] = 1;
        p.grant(
            0,
            Authority {
                discovery: false,
                execution: false,
            },
        )
        .unwrap();
        assert_eq!(p.choose([1, 2], &x), 1);
        x[1] = 1;
        assert_eq!(p.choose([1, 2], &x), 2);
        p.entries[0].accepted = false;
        assert_eq!(p.choose([1, 2], &x), 1);
        assert!(p
            .grant(
                0,
                Authority {
                    discovery: true,
                    execution: true
                }
            )
            .is_err());
    }
}
