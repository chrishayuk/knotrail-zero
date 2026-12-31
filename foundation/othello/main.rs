//! Native competitive adapter. The only model inputs are published research files.
//! A query names the two bitboards, profile, seed, ply and budget. A1 is bit zero.
#![allow(dead_code)]
mod dump;
mod game;
mod mcts;
mod model;
mod policy;
mod relations;
mod rng;
use game::{State, ENV};
use policy::{CompiledPolicy, Policy};
use rng::Rng;
use std::cell::Cell;
include!("constants.rs");
include!("blend.rs");
include!("channels.rs");

struct Models {
    base: [CompiledPolicy; 3],
    table: relations::Rules,
    maps: [Field; 3],
}
impl Models {
    fn propose(&self, s: State, moves: &[u8], k: usize) -> u8 {
        let one = self.table.complete(s.mine, s.theirs, 0, 1, true);
        let mask = self.table.complete(s.mine, s.theirs, one, 63, true);
        let mut field = Vec::with_capacity(NMAP);
        for f in &self.maps {
            f.fill(s, mask, &mut field)
        }
        let on = |j: usize, m: u8| field[j] >> m & 1 != 0;
        let signals: Vec<[f64; 6]> = moves
            .iter()
            .map(|&m| {
                let base = self.base.each_ref().map(|p| p.raw(&s, 1 << m));
                let z: [f64; 3] =
                    std::array::from_fn(|i| adjust(s, m, mask, &self.maps[i].extra, base[i]));
                let terms = &self.maps[k].extra;
                [
                    z[k],
                    base[k],
                    z[k] - adjust(s, m, 0, terms, base[k]),
                    z[k] - adjust(s, m, one, terms, base[k]),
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
        let q = L_RULES[k].map(|[op, g, _, target, _, _, _]| {
            assert_eq!(op, 0);
            let read = |m| (on(g, m) && on(target, m)) as u8 as f64;
            read(b) - read(a)
        });
        let bias = dot(&ctx, &L_BIAS[k]);
        let y = dot(&q, &L_W[k]) + bias;
        let cut = L_CUT[k];
        if y > cut {
            b
        } else {
            a
        }
    }
    fn decide(&self, s: State, role: &str, seed: u64, ply: u64, n: u32) -> (u8, u64) {
        assert_eq!(s.mine & s.theirs, 0);
        let legal = ENV.moves(&s);
        let ms = legal.as_slice();
        if ms.is_empty() {
            return (65, 0);
        }
        if ms == [64] {
            return (64, 0);
        }
        let prior = match role {
            "direct" => return (self.propose(s, ms, 1), 0),
            "guided" | "champion" => self.propose(s, ms, 0),
            "uct" => 64,
            _ => panic!("unknown profile"),
        };
        assert!((1..=10000).contains(&n));
        PICK.set(prior);
        VALUE.set(role == "champion");
        let mut u = mcts::Search::new(
            ENV,
            s,
            mcts::Leaf::Rollout,
            mcts::Config::new(n),
            Rng::of(677403, seed, ply),
        );
        u.run();
        (u.best().0, u.sims)
    }
}
fn dot(x: &[f64], w: &[f64]) -> f64 {
    assert_eq!(x.len(), w.len());
    x.iter().zip(w).map(|(x, w)| x * w).sum()
}
fn main() {
    let engine = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let fields: Vec<_> = line.split_whitespace().collect();
        let [a, b, role, seed, ply, n] = fields.as_slice() else {
            panic!("expected mine theirs profile seed ply simulations")
        };
        let (m, sims) = engine.decide(
            State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            },
            role,
            seed.parse().unwrap(),
            ply.parse().unwrap(),
            n.parse().unwrap(),
        );
        println!("{m} {sims}");
    }
}
