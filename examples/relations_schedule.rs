//! REPRESENT-026. Compile repeated accesses, retain every table and addition.
//! Research interpreter only. No new serialized format or model fitting.
#[allow(dead_code)]
#[path = "relations/branch.rs"]
mod branch;
#[allow(dead_code)]
#[path = "relations/fit.rs"]
mod fit;
#[allow(dead_code)]
#[path = "relations/miner.rs"]
mod miner;
#[allow(dead_code)]
#[path = "relations/observe.rs"]
mod observe;
#[allow(dead_code)]
#[path = "relations/player.rs"]
mod player;
#[allow(dead_code)]
#[path = "relations/rules.rs"]
mod rules;

use knotrail_zero::{
    arena::cpu,
    game::{State, C4},
};
use miner::cells;
use observe::{Field, Layout, View};
use player::Player;
use rules::Rules;
use std::{
    io::{self, BufRead},
    mem::size_of,
};

fn board(s: &str) -> State {
    s.bytes()
        .fold(State::default(), |s, c| C4.play(&s, c - b'0'))
}

type Scores = [f32; 7];
struct Plan<const N: usize> {
    fields: Vec<Field>,
    // Only the selected fields and their mirrors need an observation.
    address: Vec<[[u16; N]; 2]>,
    values: Vec<u8>,
    leaves: Vec<f32>,
    layout: Layout,
    view: View,
    tests: Vec<(Field, u8)>,
}
impl<const N: usize> Plan<N> {
    fn compile(p: Player, g: &Rules) -> Self {
        let layout = p.layout;
        assert!(!layout.duel);
        for &(e, t) in &layout.edges {
            let other = cells(e)
                .map(|i| 1u64 << (8 * (i / 8) + 6 - i % 8))
                .sum::<u64>();
            assert!(layout.edges.contains(&(other, t)));
        }
        let tests = g.0.iter().map(|&(i, m)| (layout.fields[i], m)).collect();
        let mut fields = Vec::new();
        let mut address = Vec::new();
        let mut leaves = Vec::new();
        for row in p.model {
            assert!(!row.tree && row.refs.len() == N && row.leaf.len() == 1 << (2 * N));
            let ids = std::array::from_fn(|flip| {
                std::array::from_fn(|k| {
                    let mut f = layout.fields[row.refs[k]];
                    if flip == 1 {
                        f = f.mirror();
                    }
                    let i = fields.iter().position(|&x| x == f).unwrap_or_else(|| {
                        fields.push(f);
                        fields.len() - 1
                    });
                    u16::try_from(i).unwrap()
                })
            });
            address.push(ids);
            leaves.extend(row.leaf);
        }
        let values = vec![0; fields.len()];
        Self {
            layout,
            view: p.view,
            tests,
            fields,
            address,
            values,
            leaves,
        }
    }
    // Vector payloads only. Original row, mirror and used-index arrays are dropped.
    fn payload(&self) -> usize {
        self.fields.len() * size_of::<Field>()
            + self.values.len()
            + self.address.len() * size_of::<[[u16; N]; 2]>()
            + self.leaves.len() * size_of::<f32>()
            + self.tests.len() * size_of::<(Field, u8)>()
    }
    fn scores(&mut self, s: &State) -> Scores {
        self.layout.observe(s, &mut self.view);
        let mut out = [f32::NEG_INFINITY; 7];
        for &(field, m) in &self.tests {
            let mut any = false;
            for c in cells(self.view.legal) {
                if (1 << field.read(&self.view, c)) & m != 0 {
                    out[c % 8] = 1.;
                    any = true;
                }
            }
            if any {
                return out;
            }
        }
        for c in cells(self.view.legal) {
            for (slot, f) in self.values.iter_mut().zip(&self.fields) {
                *slot = f.read(&self.view, c);
            }
            let lookup = |ids: &[u16; N]| {
                ids.iter()
                    .fold(0, |v, &i| (v << 2) | usize::from(self.values[i as usize]))
            };
            let mut first = -0.0f32;
            let mut second = -0.0f32;
            for (j, [a, b]) in self.address.iter().enumerate() {
                let start = j << (2 * N);
                first += self.leaves[start + lookup(a)];
                second += self.leaves[start + lookup(b)];
            }
            out[c % 8] = (first + second) * 0.5;
        }
        out
    }
}

fn reference(p: &mut Player, g: &Rules, s: &State) -> Scores {
    if !g.0.is_empty() {
        if let Some(z) = g.run(&p.layout, s, &mut p.view) {
            return z;
        }
    }
    p.predict(s, "share")
}
fn measure(boards: &[State], mut call: impl FnMut(&State) -> Scores) -> f64 {
    let now = cpu();
    for s in boards {
        std::hint::black_box(player::choose(call(s)));
    }
    (cpu() - now) * 1e6 / boards.len() as f64
}
fn run<const N: usize>(mut original: Player, file: &str, rules: Rules, mode: &str) {
    let mut plan = Plan::<N>::compile(Player::open(file), &rules);
    if mode == "play" || mode == "scores" {
        player::serve(mode, |s| plan.scores(s));
        return;
    }
    assert_eq!(mode, "check");
    let boards: Vec<_> = io::stdin()
        .lock()
        .lines()
        .map(|r| board(&r.unwrap()))
        .collect();
    let mut saved = 0;
    for s in &boards {
        let a = reference(&mut original, &rules, s);
        let b = plan.scores(s);
        assert_eq!(a.map(f32::to_bits), b.map(f32::to_bits));
        assert_eq!(player::choose(a), player::choose(b));
        if !rules.0.is_empty() && rules.run(&original.layout, s, &mut original.view).is_some() {
            saved += 1
        }
    }
    println!(
        "{} {} {} {} {}",
        boards.len(),
        saved,
        2 * original.used.len(),
        plan.fields.len(),
        plan.payload()
    );
    let panel = &boards[..2048];
    for i in 0..10 {
        let mut old = || measure(panel, |s| reference(&mut original, &rules, s));
        let mut new = || measure(panel, |s| plan.scores(s));
        let (a, b) = if i % 2 == 0 {
            (old(), new())
        } else {
            let y = new();
            (old(), y)
        };
        println!("{a} {b}");
    }
}

fn main() {
    let a: Vec<_> = std::env::args().collect();
    let p = Player::open(&a[2]);
    let r = if let Some(g) = a.get(3) {
        Rules::load(g)
    } else {
        Rules(vec![])
    };
    match p.model[0].refs.len() {
        3 => run::<3>(p, &a[2], r, &a[1]),
        4 => run::<4>(p, &a[2], r, &a[1]),
        6 => run::<6>(p, &a[2], r, &a[1]),
        _ => panic!("unsupported arity"),
    }
}

#[cfg(test)]
mod schedule_tests {
    use super::*;
    #[test]
    fn symmetric_reads_and_rules_are_bit_exact() {
        let make = || {
            let mut bytes = b"ZeroRelationsDiagnostic1 raw 0 1\n".to_vec();
            bytes.push(3);
            for id in [23u16, 25, 24] {
                bytes.extend(id.to_le_bytes())
            }
            for i in 0..64 {
                bytes.extend(((i as f32 - 23.) / 7.).to_le_bytes())
            }
            let path = std::env::temp_dir()
                .join(format!("zero-test-schedule-{}.diag", std::process::id()));
            std::fs::OpenOptions::new()
                .create_new(true)
                .write(true)
                .open(&path)
                .and_then(|mut f| std::io::Write::write_all(&mut f, &bytes))
                .unwrap();
            let p = Player::open(path.to_str().unwrap());
            std::fs::remove_file(path).unwrap();
            p
        };
        for rules in [Rules(vec![]), Rules(vec![(23, 4)])] {
            let mut p = make();
            let mut q = Plan::<3>::compile(make(), &rules);
            assert_eq!(q.fields.len(), 3);
            for seq in ["", "3", "15632", "546441", "000000"] {
                let s = board(seq);
                assert_eq!(
                    reference(&mut p, &rules, &s).map(f32::to_bits),
                    q.scores(&s).map(f32::to_bits)
                );
            }
        }
    }
}
