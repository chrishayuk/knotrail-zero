//! Exact interventions on each published policy change. A direct policy's
//! term identity is (position, birth, template). Verify append-only structure
//! before using the index to carry a weight change to later generations.
use super::*;
use crate::direct::{Tests, LIMIT};
use knotrail_zero::{
    game::State,
    par,
    policy::{cell_of, fits},
    tactics::trace_force,
};
use std::collections::HashMap;
use std::fmt::Write as _;

struct Case {
    kind: &'static str,
    id: usize,
    s: State,
    right: Vec<u8>,
}

type Scores = Vec<f64>;
type Line = Vec<(State, u8)>;
#[derive(Default)]
struct Context {
    // Compile active indices only once per state, in original summation order.
    active: HashMap<State, Vec<(u8, Vec<usize>)>>,
    paths: Vec<(Line, bool)>,
}
impl Context {
    fn choose(&mut self, s: State, base: &Policy, w: &Scores) -> u8 {
        let moves = self.active.entry(s).or_insert_with(|| {
            C4.moves(&s)
                .as_slice()
                .iter()
                .map(|&m| {
                    let (x, y) = cell_of(&C4, C4.landing(&s, m));
                    (
                        m,
                        base.terms
                            .iter()
                            .enumerate()
                            .filter_map(|(i, t)| fits(&C4, &t.template, &s, x, y).then_some(i))
                            .collect(),
                    )
                })
                .collect()
        });
        let mut best = (0, f64::NEG_INFINITY);
        for (m, idx) in moves {
            let score = idx.iter().map(|&i| w[i]).sum::<f64>();
            if score > best.1 {
                best = (*m, score)
            }
        }
        best.0
    }
    fn test(&mut self, c: &Case, p: &Policy, w: &Scores) -> (usize, bool) {
        if c.kind != "force" {
            let m = self.choose(c.s, p, w);
            return (m as usize, c.right.contains(&m));
        }
        // Identical policy moves imply an identical defender trace, including
        // the solver calls. Only run a new line on a cache miss.
        for i in 0..self.paths.len() {
            let same = (0..self.paths[i].0.len()).all(|j| {
                let (s, m) = self.paths[i].0[j];
                self.choose(s, p, w) == m
            });
            if same {
                return (i, self.paths[i].1);
            }
        }
        let mut line = vec![];
        let ok = trace_force(&C4, &c.s, LIMIT, c.id, |&s| {
            let m = self.choose(s, p, w);
            line.push((s, m));
            m
        });
        assert!(ok.is_some(), "unresolved force task {}", c.id);
        let id = self.paths.len();
        self.paths.push((line, ok.unwrap()));
        (id, ok.unwrap())
    }
}

fn weights(p: &Policy, n: usize) -> Scores {
    let mut w: Vec<_> = p.terms.iter().map(|t| t.weight).collect();
    w.resize(n, 0.);
    w
}

struct Change {
    g: usize,
    name: String,
    i: Option<usize>,
    at: Scores,
    later: Scores,
}
fn changes(all: &[Policy], w: &[Scores]) -> Vec<Change> {
    let mut out = vec![];
    for g in 1..all.len() {
        let old = all[g - 1].terms.len();
        let now = all[g].terms.len();
        assert!(old <= now);
        for (a, b) in all[g - 1].terms.iter().zip(&all[g].terms) {
            assert_eq!((a.born, &a.template), (b.born, &b.template));
        }
        if w[g - 1] == w[g] {
            continue;
        }
        for (name, range) in [("drift", 0..old), ("new", old..now)] {
            for i in range.clone().map(Some).chain([None]) {
                let mut at = w[g].clone();
                let mut later = w.last().unwrap().clone();
                for k in range.clone().filter(|&k| i.is_none_or(|j| j == k)) {
                    at[k] = w[g - 1][k];
                    later[k] = if w[g][k] == later[k] {
                        at[k]
                    } else {
                        later[k] - (w[g][k] - w[g - 1][k])
                    };
                }
                if at != w[g] {
                    out.push(Change {
                        g,
                        name: name.into(),
                        i,
                        at,
                        later,
                    })
                }
            }
        }
    }
    out
}

fn cases(t: &Tests) -> Vec<Case> {
    let mut out: Vec<_> = t
        .solved
        .iter()
        .enumerate()
        .map(|(id, q)| Case {
            kind: "exam",
            id,
            s: q.s,
            right: q
                .keeps
                .iter()
                .filter_map(|&(m, b)| b.then_some(m))
                .collect(),
        })
        .collect();
    let kinds = ["win", "block", "double", "prevent", "prepare", "force"];
    out.extend(t.open.iter().enumerate().map(|(id, t)| Case {
        kind: kinds[t.level as usize],
        id,
        s: t.s,
        right: t.right.clone(),
    }));
    out
}

struct Record {
    history: Vec<bool>,
    // Original contribution, after revision, later. Counts on fixed inputs.
    active: Vec<bool>,
    ablated: Vec<(bool, bool)>,
    reversed: Vec<(bool, bool)>,
    detail: String,
}
fn record(c: &Case, base: &Policy, w: &[Scores], diff: &[Change], early: usize) -> Record {
    let mut ctx = Context::default();
    let observations: Vec<_> = w.iter().map(|a| ctx.test(c, base, a)).collect();
    let history: Vec<_> = observations.iter().map(|m| m.1).collect();
    let active = (0..early)
        .map(|i| ctx.active[&c.s].iter().any(|(_, xs)| xs.contains(&i)))
        .collect();
    let ablated = (0..early)
        .map(|i| {
            let mut off = |j: usize| {
                let mut a = w[j].clone();
                a[i] = 0.;
                ctx.test(c, base, &a).1
            };
            (off(0), off(w.len() - 1))
        })
        .collect();
    let reversed: Vec<_> = diff
        .iter()
        .map(|d| (ctx.test(c, base, &d.at).1, ctx.test(c, base, &d.later).1))
        .collect();
    let mut detail = String::new();
    if history[0] && !history.last().unwrap() {
        let first = history.iter().position(|x| !*x).unwrap();
        let last = history.iter().rposition(|&x| x).unwrap() + 1;
        let h: String = history.iter().map(|&x| if x { '1' } else { '0' }).collect();
        let (s, a, b) = if c.kind == "force" {
            let left = &ctx.paths[observations[first - 1].0].0;
            let right = &ctx.paths[observations[first].0].0;
            let (&(s, a), &(t, b)) = left.iter().zip(right).find(|(a, b)| a != b).unwrap();
            assert_eq!(s, t);
            (s, a, b)
        } else {
            (
                c.s,
                observations[first - 1].0 as u8,
                observations[first].0 as u8,
            )
        };
        let mut rescue = vec![];
        let mut persistent = vec![];
        let mut shifts = vec![];
        for (k, d) in diff.iter().enumerate().filter(|(_, d)| d.g == first) {
            let key = d.i.map_or_else(|| d.name.clone(), |i| i.to_string());
            if reversed[k].0 {
                rescue.push(key.clone())
            }
            if reversed[k].1 {
                persistent.push(key)
            }
            if let Some(i) = d.i {
                let on = |m| {
                    ctx.active[&s]
                        .iter()
                        .find(|x| x.0 == m)
                        .unwrap()
                        .1
                        .contains(&i) as i32
                };
                let delta = (on(b) - on(a)) as f64 * (w[first][i] - w[first - 1][i]);
                if delta != 0. {
                    shifts.push((delta, i))
                }
            }
        }
        shifts.sort_by(|a, b| b.0.total_cmp(&a.0));
        let list = |xs: Vec<String>| {
            if xs.is_empty() {
                "-".into()
            } else {
                xs.join(",")
            }
        };
        let terms = list(shifts.iter().map(|(d, i)| format!("{i}:{d:.6}")).collect());
        writeln!(
            detail,
            "{} {} {h} {} {} {} {} {a} {b} {} {} {terms}",
            c.kind,
            c.id,
            first + 5,
            last + 5,
            s.mine,
            s.theirs,
            list(rescue),
            list(persistent)
        )
        .unwrap();
    }
    Record {
        history,
        active,
        ablated,
        reversed,
        detail,
    }
}
pub fn trace(args: &[String]) {
    let t = Tests::suite(args);
    let all: Vec<_> = (5..=15).map(|g| source(3, g)).collect();
    let base = all.last().unwrap();
    let early = all[0].terms.len();
    let w: Vec<_> = all.iter().map(|p| weights(p, base.terms.len())).collect();
    let diff = changes(&all, &w);
    let cs = cases(&t);
    let r = par::map(&cs, t.threads, |_, c| record(c, base, &w, &diff, early));
    let mut lost=log("lost","kind index right_g5_to_15 first_loss last_loss mine theirs before after rescues_here rescues_at_15 term:change_in_after_minus_before");
    let mut counts = log(
        "changes",
        "generation kind correct gained_since_5 lost_since_5 lost_this_step recovered_this_step",
    );
    for a in &r {
        write!(lost, "{}", a.detail).unwrap();
    }
    for g in 0..w.len() {
        for kind in [
            "exam", "win", "block", "double", "prevent", "prepare", "force",
        ] {
            let h: Vec<_> = cs
                .iter()
                .zip(&r)
                .filter(|(c, _)| c.kind == kind)
                .map(|(_, a)| &a.history)
                .collect();
            let count = |i: usize, j: usize| h.iter().filter(|x| x[i] && !x[j]).count();
            let old = g.saturating_sub(1);
            writeln!(
                counts,
                "{} {kind} {} {} {} {} {}",
                g + 5,
                h.iter().filter(|x| x[g]).count(),
                count(g, 0),
                count(0, g),
                count(old, g),
                count(g, old)
            )
            .unwrap();
        }
    }
    let mut out=log("interventions","generation group term previous current step_rescued step_damaged recovered_5_lost_15 spoiled_5_wrong_15_right all_helped_15 all_harmed_15");
    for (k, d) in diff.iter().enumerate() {
        let mut stats = [0; 6];
        for a in &r {
            let h = &a.history;
            let (here, later) = a.reversed[k];
            let g = d.g;
            for (i, b) in [
                h[g - 1] && !h[g] && here,
                h[g] && !here,
                h[0] && !h[10] && later,
                !h[0] && h[10] && !later,
                !h[10] && later,
                h[10] && !later,
            ]
            .into_iter()
            .enumerate()
            {
                stats[i] += usize::from(b)
            }
        }
        let meta = d.i.map_or_else(
            || "all - -".into(),
            |i| format!("{i} {} {}", w[d.g - 1][i], w[d.g][i]),
        );
        writeln!(
            out,
            "{} {} {meta} {}",
            d.g + 5,
            d.name,
            stats.map(|n| n.to_string()).join(" ")
        )
        .unwrap();
    }
    let mut terms = log(
        "terms",
        "index fired_boards_5_and_15 helped_5 hurt_5 helped_15 hurt_15 still_helped_same_board",
    );
    for i in 0..early {
        let mut stats = [0; 6];
        for a in &r {
            let h = &a.history;
            let (x, y) = a.ablated[i];
            for (j, b) in [
                a.active[i],
                h[0] && !x,
                !h[0] && x,
                h[10] && !y,
                !h[10] && y,
                h[0] && !x && h[10] && !y,
            ]
            .into_iter()
            .enumerate()
            {
                stats[j] += usize::from(b)
            }
        }
        writeln!(terms, "{i} {}", stats.map(|x| x.to_string()).join(" ")).unwrap();
    }
    fs::copy("work/retention/3/history.txt", format!("{OUT}/history.txt")).unwrap();
    fs::write(format!("{OUT}/seed3-15.policy"), base.to_text()).unwrap();
    println!(
        "{} changes, {} losses",
        diff.len(),
        r.iter().filter(|x| !x.detail.is_empty()).count()
    );
}

mod games;
pub use games::games;

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::{
        game::OFF,
        model::{Pred, Template, Term},
        rng::Rng,
    };
    #[test]
    fn a_reversion_keeps_subsequent_weight_changes_and_reaches_the_same_move() {
        let p = |x: f64| Policy {
            terms: vec![Term {
                born: 1,
                template: Template {
                    preds: vec![Pred {
                        dy: 0,
                        dx: -1,
                        mask: OFF,
                    }],
                },
                weight: x,
            }],
        };
        let all = [p(1.), p(-2.), p(-1.5)];
        let w: Vec<_> = all.iter().map(|p| weights(p, 1)).collect();
        let diff = changes(&all, &w);
        assert_eq!(diff[0].at, vec![1.]);
        assert_eq!(diff[0].later, vec![1.5]);
        let mut c = Context::default();
        for (i, p) in all.iter().enumerate() {
            let s = C4.start();
            assert_eq!(
                c.choose(s, &all[2], &w[i]),
                direct(p).choose(&C4, &s, &mut Rng::new(1))
            );
        }
    }
    #[test]
    #[should_panic]
    fn refuse_to_attribute_weight_changes_to_a_replaced_template() {
        let p = Policy {
            terms: vec![Term {
                born: 1,
                template: Template::default(),
                weight: 1.,
            }],
        };
        let mut q = p.clone();
        q.terms[0].template.preds.push(Pred {
            dy: 0,
            dx: -1,
            mask: OFF,
        });
        changes(&[p, q], &[vec![1.], vec![1.]]);
    }
}
