//! In-memory adapter over the Othello experiments. See ../PROVENANCE.md.
#![allow(dead_code)]
mod dump;
mod game;
mod mcts;
mod model;
mod observer;
mod policy;
mod relations;
mod rng;
use game::{State, ENV};
use policy::{CompiledPolicy, Policy};
use rng::Rng;
use std::cell::{Cell, RefCell};
include!("constants.rs");
include!("blend.rs");
include!("channels.rs");

struct Models {
    base: [CompiledPolicy; 3],
    early: Policy,
    persist: Program,
    table: relations::Rules,
    maps: [Field; 3],
}
thread_local! {
 static MODELS:Models=Models{
  base:BASE.map(|s|Policy::from_text(s).unwrap().compile(&ENV)),
  early:Policy::from_text(EARLY).unwrap(),persist:Program::read(),
  table:relations::Rules::new(TABLE.to_vec()), maps:std::array::from_fn(Field::new),
 };
 static OUTPUT:RefCell<String>=const{RefCell::new(String::new())};
}

fn cells(mut mask: u64) -> Vec<u8> {
    let mut ids = vec![];
    while mask != 0 {
        ids.push(mask.trailing_zeros() as u8);
        mask &= mask - 1
    }
    ids
}
fn json_cell(s: State) -> String {
    (0..64)
        .map(|x| {
            if s.mine >> x & 1 == 1 {
                'B'
            } else if s.theirs >> x & 1 == 1 {
                'W'
            } else {
                '.'
            }
        })
        .collect()
}
struct Trace {
    mask: u64,
    one: u64,
    info: String,
}
impl Models {
    // Witness by removal. An edge means that the prediction at this round
    // disappears if just this previous neighbour is absent from the marks.
    fn infer(&self, s: State, iv: bool) -> Trace {
        let occ = s.mine | s.theirs;
        let mut known = if iv { self.persist.base } else { 0 };
        let mut rounds = vec![];
        let mut links = vec![];
        if known & occ != 0 {
            rounds.push(cells(known & occ))
        }
        let mut one = 0;
        for step in 0..64 {
            let extend = |mask: u64| {
                if iv {
                    let mut out = mask;
                    for m in cells(occ & !mask) {
                        let same = if s.mine >> m & 1 == 1 {
                            s.mine
                        } else {
                            s.theirs
                        };
                        if self.persist.stages[step.min(1)].iter().any(|clause| {
                            clause.iter().all(|&(y, x, linked)| {
                                let b = offset(m, y, x);
                                if linked {
                                    mask & same & b != 0
                                } else {
                                    b == 0
                                }
                            })
                        }) {
                            out |= 1 << m
                        }
                    }
                    out
                } else {
                    self.table.complete(s.mine, s.theirs, mask, 1, true)
                }
            };
            let next = extend(known);
            if step == 0 {
                one = next
            }
            if next == known {
                break;
            }
            let added = cells(next & !known);
            for &m in &added {
                let requires: Vec<u8> = cells(known & occ)
                    .into_iter()
                    .filter(|&i| {
                        (m / 8).abs_diff(i / 8) <= 1
                            && (m % 8).abs_diff(i % 8) <= 1
                            && extend(known & !(1u64 << i)) >> m & 1 == 0
                    })
                    .collect();
                links.push(format!(r#"{{"cell":{m},"requires":{requires:?}}}"#));
            }
            rounds.push(added);
            known = next;
        }
        if iv {
            assert_eq!(known, self.persist.mask(s, 5))
        }
        let info = format!(
            r#","inference":{{"rounds":{rounds:?},"permanent":{:?},"links":[{}]}}"#,
            cells(known & occ),
            links.join(",")
        );
        Trace {
            mask: known,
            one,
            info,
        }
    }
    fn graph(&self, s: State, m: u8, mask: u64, mute: u32) -> (f64, String) {
        let x = observer::probe(m.into(), s.mine, s.theirs, mask, false);
        let mut act = [0; GRAPH.len()];
        let raw = (self.base[0].raw(&s, 1 << m) * 1e6).round() as i32;
        let mut score = raw;
        let mut items = vec![];
        for (i, &[id, a, b, g, parent, w]) in GRAPH.iter().enumerate() {
            let fired = match g {
                -1 => true,
                t if t < 0 => {
                    let j = (-2 - t) as usize;
                    observer::count(&x, j, j) > 0
                }
                t => act[t as usize] > 0,
            };
            if fired {
                act[i] = observer::count(&x, a as usize, b as usize)
            }
            let v = if mute == id as u32 { 0 } else { act[i] * w };
            if v != 0 {
                score += v;
                let edge = if parent > 0 {
                    format!(r#","parent":{parent}"#)
                } else {
                    String::new()
                };
                items.push(format!(
                    r#"{{"term":{id},"value":{}{edge}}}"#,
                    v as f64 / 1e6
                ));
            }
        }
        (
            score as f64 / 1e6,
            format!(
                r#","base":{},"contributions":[{}]"#,
                raw as f64 / 1e6,
                items.join(",")
            ),
        )
    }
    fn local(&self, s: State, moves: &[u8], t: &Trace, k: usize) -> (u8, Vec<f64>, String) {
        let mut field = Vec::with_capacity(NMAP);
        for f in &self.maps {
            f.fill(s, t.mask, &mut field)
        }
        let on = |j: usize, m: u8| field[j] >> m & 1 != 0;
        let signals: Vec<[f64; 6]> = moves
            .iter()
            .map(|&m| {
                let base = self.base.each_ref().map(|p| p.raw(&s, 1 << m));
                let z: [f64; 3] =
                    std::array::from_fn(|i| adjust(s, m, t.mask, &self.maps[i].extra, base[i]));
                let terms = &self.maps[k].extra;
                [
                    z[k],
                    base[k],
                    z[k] - adjust(s, m, 0, terms, base[k]),
                    z[k] - adjust(s, m, t.one, terms, base[k]),
                    z[(k + 1) % 3],
                    z[(k + 2) % 3],
                ]
            })
            .collect();
        let phase = (s.mine | s.theirs).count_ones() as f64 / 64.;
        let top: [f64; 6] = std::array::from_fn(|i| {
            signals
                .iter()
                .map(|z| z[i])
                .fold(f64::NEG_INFINITY, f64::max)
        });
        // Deployment equations of judgement/score.py. No memory or teacher reads.
        let scores: Vec<f64> = signals
            .iter()
            .map(|z| {
                let mut sig = z.to_vec();
                sig.extend((0..6).map(|i| (top[i] == z[i]) as u8 as f64));
                let mut row = sig.clone();
                for i in 0..6 {
                    for j in i..6 {
                        row.push(z[i] * z[j])
                    }
                }
                for scale in [phase, phase * phase] {
                    row.extend(sig.iter().map(|a| a * scale))
                }
                let mut extra: Vec<f64> = z.iter().map(|x| x * x * x).collect();
                for cut in [0.5, 0.75] {
                    extra.extend(sig.iter().map(|x| if phase > cut { *x } else { 0. }))
                }
                extra.push(z[0] * (phase * phase * phase));
                z[0] + dot(&row, &D_W[k]) + dot(&extra, &EXTRA[k])
            })
            .collect();
        let mut rank: Vec<usize> = (0..moves.len()).collect();
        rank.sort_by(|&i, &j| scores[j].partial_cmp(&scores[i]).unwrap());
        let (i, j) = (rank[0], rank[1 % rank.len()]);
        let (a, b) = (moves[i], moves[j]);
        let gap = scores[i] - scores[j];
        let x = (gap / (CUTS[k][1] + 1e-8)).min(4.);
        let h = [0, 4, 5].map(|d| (signals[i][d] >= signals[j][d]) as u8 as f64);
        let mut ctx = vec![1., x, x * x];
        ctx.extend(h);
        ctx.extend(h.map(|y| y * x));
        ctx.extend([h[0] * h[1], h[0] * h[2], h[1] * h[2]]);
        ctx.extend(CUTS[k].map(|v| (gap <= v) as u8 as f64));
        let mut terms = vec![];
        let q = L_RULES[k].map(|[op, g, _, target, _, _, _]| {
            assert_eq!(op, 0);
            let read = |m| (on(g, m) && on(target, m)) as u8 as f64;
            read(b) - read(a)
        });
        for (id, v) in q.iter().zip(L_W[k]).enumerate() {
            let n = v.0 * v.1;
            if n != 0. {
                terms.push(format!(r#"{{"term":{id},"value":{n}}}"#))
            }
        }
        let bias = dot(&ctx, &L_BIAS[k]);
        let y = dot(&q, &L_W[k]) + bias;
        let cut = L_CUT[k];
        let chosen = if y > cut { b } else { a };
        (
            chosen,
            scores,
            format!(
                r#","judgement":{{"first":{a},"second":{b},"score":{y},"cut":{cut},"base":{bias},"contributions":[{}]}}"#,
                terms.join(",")
            ),
        )
    }
}
fn dot(x: &[f64], w: &[f64]) -> f64 {
    assert_eq!(x.len(), w.len());
    x.iter().zip(w).map(|(x, w)| x * w).sum()
}
#[allow(clippy::too_many_arguments)]
fn query(
    s: State,
    op: u32,
    seed: u32,
    ply: u32,
    n: u32,
    disabled: bool,
    mute: u32,
) -> Option<String> {
    if s.mine & s.theirs != 0 {
        return None;
    }
    let legal = ENV.moves(&s);
    let ms = legal.as_slice();
    if op == 100 {
        return Some(format!(
            r#"{{"legal":{:?},"pass":{},"terminal":{},"mine":{},"theirs":{}}}"#,
            if ms == [64] { &[][..] } else { ms },
            ms == [64],
            ms.is_empty(),
            s.mine.count_ones(),
            s.theirs.count_ones()
        ));
    }
    if op > 100 {
        let a = u8::try_from(op - 101).ok()?;
        return ms
            .contains(&a)
            .then(|| format!("{:?}", json_cell(ENV.play(&s, a).turned())));
    }
    if op > 10 || mute != 0 && (op != 6 || !GRAPH.iter().any(|r| r[0] == mute as i32)) {
        return None;
    }
    if ms.is_empty() || ms == [64] {
        return Some(format!(
            r#"{{"move":{},"simulations":0,"candidates":[]}}"#,
            if ms.is_empty() { "null" } else { "64" }
        ));
    }
    MODELS.with(|models| {
        let mut cand = vec![String::new(); ms.len()];
        let mut meta = String::new();
        let mut chosen = 64;
        let mut sims = 0;
        let mut random = Rng::of(673201, seed.into(), ply.into());
        let trace = if matches!(op, 2..=6 | 8 | 9) && !disabled {
            let t = models.infer(s, op == 2);
            meta += &t.info;
            t
        } else {
            Trace {
                mask: 0,
                one: 0,
                info: String::new(),
            }
        };
        match op {
            0 => chosen = ms[random.below(ms.len())],
            1 | 2 | 6 => {
                let mut scores = vec![];
                for (i, &m) in ms.iter().enumerate() {
                    let (z, details) = match op {
                        1 => {
                            let (x, y) = policy::cell_of(&ENV, 1 << m);
                            let mut items = vec![];
                            for (j, a) in models.early.terms.iter().enumerate() {
                                if policy::fits(&ENV, &a.template, &s, x, y) {
                                    items.push(format!(r#"{{"term":{j},"value":{}}}"#, a.weight))
                                }
                            }
                            (
                                models.early.raw(&ENV, &s, m),
                                format!(r#","base":0,"contributions":[{}]"#, items.join(",")),
                            )
                        }
                        2 => {
                            let q = Candidate::new(&models.base[0], s, m, trace.mask, 0.);
                            let items: Vec<_> = q
                                .features
                                .iter()
                                .map(|&j| format!(r#"{{"term":{j},"value":{}}}"#, PERSIST[j]))
                                .collect();
                            (
                                q.score(&PERSIST),
                                format!(
                                    r#","base":{},"contributions":[{}]"#,
                                    q.prior,
                                    items.join(",")
                                ),
                            )
                        }
                        _ => models.graph(s, m, trace.mask, mute),
                    };
                    cand[i] = format!(r#","score":{z}{details}"#);
                    scores.push(z);
                }
                let best = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
                let tied: Vec<u8> = ms
                    .iter()
                    .zip(scores)
                    .filter(|(_, v)| *v == best)
                    .map(|(&m, _)| m)
                    .collect();
                chosen = tied[if op == 6 { 0 } else { random.below(tied.len()) }];
            }
            3..=5 | 8 => {
                let (mv, scores, details) = models.local(s, ms, &trace, usize::from(op == 3));
                chosen = mv;
                meta += &details;
                for (c, z) in cand.iter_mut().zip(scores) {
                    *c = format!(r#","score":{z}"#)
                }
            }
            9 => {
                let votes = [0, 1, 2].map(|k| models.local(s, ms, &trace, k).0);
                let mut best = 0;
                for (c, &m) in cand.iter_mut().zip(ms) {
                    let count = votes.iter().filter(|&&a| a == m).count();
                    if count > best {
                        best = count;
                        chosen = m
                    }
                    *c = format!(r#","score":{count}"#);
                }
                meta += &format!(r#","votes":{votes:?}"#);
            }
            _ => (),
        }
        if matches!(op, 4 | 5 | 7 | 10) {
            if !(1..=10000).contains(&n) {
                return None;
            }
            PICK.set(chosen);
            VALUE.set(op == 5 || op == 10);
            if chosen != 64 {
                meta += &format!(r#","proposal":{chosen}"#)
            }
            let mut u = mcts::Search::new(
                ENV,
                s,
                mcts::Leaf::Rollout,
                mcts::Config::new(n),
                Rng::of(677403, seed.into(), ply.into()),
            );
            u.run();
            sims = u.sims;
            chosen = u.best().0;
            for (m, v, q) in u.moves() {
                let i = ms.iter().position(|&a| a == m).unwrap();
                cand[i] += &format!(r#","visits":{v}"#);
                if v > 0 {
                    cand[i] += &format!(r#","mean":{q}"#)
                }
            }
        }
        let c: Vec<_> = ms
            .iter()
            .zip(cand)
            .map(|(m, d)| format!(r#"{{"move":{m}{d}}}"#))
            .collect();
        Some(format!(
            r#"{{"move":{chosen},"simulations":{sims},"candidates":[{}]{meta}}}"#,
            c.join(",")
        ))
    })
}
#[no_mangle]
pub extern "C" fn run(
    mine: u64,
    theirs: u64,
    op: u32,
    seed: u32,
    ply: u32,
    n: u32,
    disabled: u32,
    mute: u32,
) -> *const u8 {
    let answer = query(
        State { mine, theirs },
        op,
        seed,
        ply,
        n,
        disabled != 0,
        mute,
    )
    .unwrap_or_else(|| "null".into());
    OUTPUT.with(|x| {
        x.replace(answer);
        x.borrow().as_ptr()
    })
}
#[no_mangle]
pub extern "C" fn length() -> usize {
    OUTPUT.with(|x| x.borrow().len())
}
#[cfg(not(target_arch = "wasm32"))]
fn main() {
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let mut args = line.split_ascii_whitespace();
        let mine = args.next().unwrap().parse().unwrap();
        let theirs = args.next().unwrap().parse().unwrap();
        let [op, seed, ply, n, d, m] =
            std::array::from_fn(|_| args.next().unwrap().parse().unwrap());
        run(mine, theirs, op, seed, ply, n, d, m);
        OUTPUT.with(|s| println!("{}", s.borrow()));
    }
}
