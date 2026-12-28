//! ACCUMULATE. One historical bank with three optional columns. A route
//! chooses between actions, including the identity of the next controller.
use super::*;
use std::collections::BTreeSet;
fn parent() -> Dirs {
    Dirs {
        out: "results/handoff-replica".into(),
        work: "work/handoff-replica".into(),
    }
}
const CELLS: usize = 1024 + 7 * 32;
const OLD: u8 = 4;
#[derive(Clone, Copy)]
struct Plan([u8; CELLS]);
impl Plan {
    fn fixed(order: &[u8]) -> Self {
        let mut p = Self([0; CELLS]);
        for i in 1024..CELLS {
            let flags = (i - 1024) / 32 + 1;
            p.0[i] = order
                .iter()
                .copied()
                .find(|&v| flags & (1 << (v - 1)) != 0)
                .unwrap_or(0)
        }
        p
    }
    fn act(&self, c: &Options) -> Move {
        behaviour::choose(self, c)
    }
    fn save(&self, d: &Dirs, s: u64, label: &str) {
        let mut w = log(d, &format!("plan-{s}-{label}"), "cell action");
        for (k, v) in self.0.iter().enumerate() {
            if *v != 0 {
                writeln!(w, "{k} {v}").unwrap()
            }
        }
    }
    fn read(d: &Dirs, s: u64, label: &str) -> Self {
        let mut plan = Self::fixed(&[]);
        for row in fs::read_to_string(format!("{}/plan-{s}-{label}.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
        {
            let (k, v) = row.split_once(' ').unwrap();
            let (k, v) = (k.parse::<usize>().unwrap(), v.parse::<u8>().unwrap());
            assert!(v > 0 && v <= OLD && plan.0[k] == 0);
            plan.0[k] = v
        }
        plan
    }
}
#[derive(Clone, Copy, Debug)]
struct Options {
    key: usize,
    actions: [Move; 5],
    solos: [Move; 5],
}
struct Extra {
    weights: Vec<f64>,
    gate: Vec<f64>,
    cut: f64,
}
struct Shared {
    a: Agent,
    extra: [Option<Extra>; 3],
}
impl Shared {
    fn new(s: u64) -> Self {
        let a = Agent::new(s);
        let ps = PlayerSet::new(&parent(), s);
        let cut = [
            ps.prior_gate.threshold,
            ps.new[0].1.threshold,
            ps.new[1].1.threshold,
        ];
        let extra = std::array::from_fn(|i| {
            if cut[i] == f64::MAX {
                return None;
            }
            let (columns, gates) = if i == 0 {
                (main_study(), source_run())
            } else {
                let path = branch(&parent(), REFITS[i - 1].0);
                (branch(&parent(), REFITS[i - 1].0), path)
            };
            let read = |path: String, n| {
                Rule::parse(&fs::read_to_string(path).unwrap(), n)
                    .unwrap()
                    .weights
            };
            let weights = read(
                format!("{}/sixth/{s}-complement.txt", columns.out),
                a.b.weights.len(),
            );
            let gate = read(file(&gates, s, 1000, "complement"), WIDTH + 2 * a.b.width());
            Some(Extra {
                weights,
                gate,
                cut: cut[i],
            })
        });
        Self { a, extra }
    }
    fn overhead(&self) -> usize {
        std::mem::size_of_val(&self.extra)
            + self
                .extra
                .iter()
                .flatten()
                .map(|x| 8 * (x.gate.capacity() + x.weights.capacity()))
                .sum::<usize>()
    }
    fn options(&self, x: State, k: usize) -> Options {
        self.options_with(x, k, false, None)
    }
    // Experimental controls can reverse exact tie order or replace the
    // five proposals. The routing features and controller rules stay fixed.
    fn options_with(
        &self,
        x: State,
        k: usize,
        reverse: bool,
        proposals: Option<[u8; 5]>,
    ) -> Options {
        self.rank(x, k, reverse, proposals, None)
    }
    // Optional reflected scores reuse the native sums already needed for
    // routing. Tie direction only changes for the first five specialists.
    fn rank(
        &self,
        x: State,
        k: usize,
        reverse: bool,
        proposals: Option<[u8; 5]>,
        reflected: Option<(&[[f64; 5]; 7], bool)>,
    ) -> Options {
        let b = &self.a.b;
        let old = b.old.select(&b.dict, &C4, &x);
        let mut ids = Vec::with_capacity(256);
        let mut spans = [(0, 0); 7];
        let mut tops = [(f64::NEG_INFINITY, 0u8); 8];
        for &m in C4.moves(&x).as_slice() {
            let start = ids.len();
            let mut sum = [0.; 8];
            b.dict.active_at(&C4, &x, m, |i| {
                ids.push(i);
                for (n, w) in sum.iter_mut().zip(b.weights[i]) {
                    *n += w
                }
                for (v, extra) in sum[5..].iter_mut().zip(&self.extra) {
                    if let Some(c) = extra {
                        *v += c.weights[i]
                    }
                }
            });
            spans[m as usize] = (start, ids.len());
            if let Some((other, _)) = reflected {
                for (a, b) in sum.iter_mut().zip(other[6 - m as usize]) {
                    *a += b
                }
            }
            for (j, (top, v)) in tops.iter_mut().zip(sum).enumerate() {
                let high = reverse || (j < 5 && reflected.is_some_and(|(_, high)| high));
                if v > top.0 || (high && v == top.0) {
                    *top = (v, m)
                }
            }
        }
        if let Some(moves) = proposals {
            for (top, m) in tops.iter_mut().zip(moves) {
                top.1 = m
            }
        }
        let mut votes = [0usize; 7];
        for (i, (_, m)) in tops[..5].iter().enumerate() {
            votes[*m as usize] |= 1 << i
        }
        let old_move = (tops[old].1, old);
        let r = &self.a.entry;
        let mut base = old_move;
        let mut best = f64::NEG_INFINITY;
        if !r.weights.is_empty() {
            for index in 0..7 {
                let m = if reverse { 6 - index } else { index };
                let v = votes[m];
                if v == 0 {
                    continue;
                }
                let supports = |j: usize| v & (1 << j) != 0;
                if v == 31 {
                    base = (m as u8, if k == NONE { old } else { k });
                    break;
                }
                let (lo, hi) = spans[m];
                let mut y = r.weights[v];
                for &i in &ids[lo..hi] {
                    y += r.weights[32 + 2 * i]
                }
                b.dict
                    .active_at(&C4, &x.turned(), m as u8, |i| y += r.weights[33 + 2 * i]);
                y += if supports(old) { r.margin } else { 0. };
                y += if supports(k) { r.carry } else { 0. };
                if y > best || y == best && supports(old) {
                    best = y;
                    base = (
                        m as u8,
                        if supports(k) {
                            k
                        } else if supports(old) {
                            old
                        } else {
                            v.trailing_zeros() as usize
                        },
                    )
                }
            }
        }
        let mask = votes[base.0 as usize];
        let mut actions = [base; 5];
        actions[4] = old_move;
        let mut flags = 0;
        for (j, extra) in self.extra.iter().enumerate() {
            let Some(e) = extra else { continue };
            let m = tops[5 + j].1;
            if votes[m as usize] != 0 {
                continue;
            }
            let input = Compare { base, mask }.inputs(b, x, k, m);
            if input.iter().map(|&i| e.gate[i]).sum::<f64>() >= e.cut {
                actions[1 + j] = (m, NONE);
                flags |= 1 << j
            }
        }
        let old_votes = votes[old_move.0 as usize];
        let key = if flags == 0 {
            32 * old_votes + mask
        } else {
            1024 + 32 * (flags - 1) + mask
        };
        Options {
            key,
            actions,
            solos: std::array::from_fn(|i| (tops[i].1, i)),
        }
    }
}
fn stamp<F: Fn(State, usize) -> Move>(x: State, act: F) -> bool {
    let y = prove(x, NONE, &mut 5_000_000, &act).unwrap();
    assert_eq!(y, backward(x, NONE, &mut HashMap::new(), &act));
    y
}
mod assess;
mod behaviour;
mod fit;
mod inventory;
mod portable;
pub(in super::super::super::super) fn run(d: &Dirs, threads: usize, action: &str, args: &[String]) {
    match action {
        a if a.starts_with("inter-") => behaviour::interfere::run(d, threads, &a[6..], args),
        "organise" => behaviour::organise(d, threads),
        "qualify" => behaviour::qualify(d, threads),
        "compare" => behaviour::compare(d, threads, arg(args, "key", 237100u64)),
        "recommend" => behaviour::recommend(d, args),
        "catalogue" => behaviour::catalogue(d, threads),
        "replay" => assess::run(d, threads, false),
        "sealed" => assess::run(d, threads, true),
        "play" => assess::play(d, threads, arg(args, "key", 236200u64)),
        "export" => portable::export(d, threads),
        "move" => portable::recommend(d, args),
        "fit" => fit::run(d, threads),
        _ => panic!("unknown accumulation stage"),
    }
}
#[test]
fn gate_priority_is_explicit() {
    let x = Plan::fixed(&[2, 3]);
    assert_eq!(x.0[1024], 0);
    assert_eq!(x.0[1024 + 32], 2);
    assert_eq!(x.0[1024 + 5 * 32], 2);
    assert_eq!(x.0[1024 + 4 * 32], 3);
    assert_eq!(x.0[CELLS - 1], 2);
}
