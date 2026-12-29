//! Championship II. Frozen autonomous DISCOVER scorer and two search hybrids.
use knotrail_zero::{
    game::{State, C4},
    mcts::{Config, Leaf, Search},
    mind::Mind,
    model::Compiled,
    policy::{softmax, CompiledPolicy},
    rng::Rng,
};
#[allow(dead_code)]
#[path = "../../examples/relations/branch.rs"]
mod branch;
#[allow(dead_code)]
#[path = "../../examples/relations/fit.rs"]
mod fit;
#[allow(dead_code)]
#[path = "../../examples/relations/miner.rs"]
mod miner;
#[allow(dead_code)]
#[path = "../../examples/relations/observe.rs"]
mod observe;
#[allow(dead_code)]
#[path = "../../examples/relations/rules.rs"]
mod rules;
#[allow(dead_code)]
mod player {
    include!("../../examples/relations/player.rs");
    impl Player {
        pub fn autonomous() -> Self {
            let (layout, model) = decode(include_bytes!("../../results/championship2/compact.bin"));
            let mut used: Vec<_> = model.iter().flat_map(Row::ids).collect();
            used.sort_unstable();
            used.dedup();
            let values = vec![0; layout.fields.len()];
            let view = layout.view();
            assert!(!layout.duel);
            for &(m, f) in &layout.edges {
                let reflection = cells(m)
                    .map(|i| 1u64 << (i / 8 * 8 + 6 - i % 8))
                    .sum::<u64>();
                assert!(layout.edges.contains(&(reflection, f)));
            }
            Self {
                layout,
                model,
                view,
                used,
                mirror: values.clone(),
                values,
                symmetric: true,
            }
        }
    }
}
pub fn parse(line: &str) -> Option<State> {
    let mut s = C4.start();
    for b in line.bytes() {
        let a = b.checked_sub(b'0')?;
        if C4.outcome(&s).is_some() || !C4.moves(&s).as_slice().contains(&a) {
            return None;
        }
        s = C4.play(&s, a);
    }
    C4.outcome(&s).is_none().then_some(s)
}
fn board(line: &str) -> State {
    parse(line).unwrap()
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Role {
    Direct,
    Guided,
    Champion,
}

pub struct Engine {
    player: player::Player,
    layout: observe::Layout,
    view: observe::View,
    gates: rules::Rules,
    ordered: Option<(Compiled, CompiledPolicy, f64)>,
}

pub struct Decision {
    pub action: u8,
    pub scores: [f32; 7],
    pub sims: u64,
    pub moves: Vec<(u8, u32, f64)>,
}

impl Engine {
    pub fn new(role: Role) -> Self {
        let layout = observe::Layout::new("spread", &[0xf, 0x1010101, 0x1020408]);
        let gates = rules::Rules(
            include_str!("../../results/championship2/filter.rules")
                .lines()
                .map(|row| {
                    let (i, m) = row.split_once(' ').unwrap();
                    (i.parse().unwrap(), m.parse().unwrap())
                })
                .collect(),
        );
        let ordered = match role {
            Role::Direct => None,
            Role::Guided => Some((include_str!("../../results/championship/guided.model"), 0.5)),
            Role::Champion => Some((
                include_str!("../../results/championship/champion.model"),
                0.25,
            )),
        }
        .map(|(text, share)| {
            let m = Mind::from_text(text).unwrap();
            (m.model.compile(&C4), m.policy.compile(&C4), share)
        });
        Self {
            player: player::Player::autonomous(),
            view: layout.view(),
            layout,
            gates,
            ordered,
        }
    }

    // DISCOVER full, frozen predicate 1-4-2-0-2-0-2. Keep the earlier
    // filter available for counterfactual replay of the witness.
    pub fn scores(&mut self, s: &State, extended: bool) -> [f32; 7] {
        let mut z = self.player.predict(s, "share");
        if let Some(permit) = self.gates.run(&self.layout, s, &mut self.view) {
            for (score, p) in z.iter_mut().zip(permit) {
                if !p.is_finite() {
                    *score = f32::NEG_INFINITY;
                }
            }
        }
        if extended {
            let legal = self.view.legal;
            let mut union = [0u64; 7];
            for &(m, _) in &self.layout.edges {
                let land = m & legal;
                if m.count_ones() == 4
                    && (m & s.mine).count_ones() == 2
                    && m & s.theirs == 0
                    && land.count_ones() == 2
                {
                    for i in miner::cells(land) {
                        union[i % 8] |= land ^ (1 << i);
                    }
                }
            }
            let chosen = std::array::from_fn(|i| {
                if union[i].count_ones() >= 2 {
                    z[i]
                } else {
                    f32::NEG_INFINITY
                }
            });
            if chosen.iter().any(|x| x.is_finite()) {
                return chosen;
            }
        }
        z
    }

    pub fn decide(&mut self, s: State, limit: u32, expired: impl Fn() -> bool) -> Decision {
        let scores = self.scores(&s, true);
        let Some((v, p, share)) = &self.ordered else {
            return Decision {
                action: player::choose(scores),
                scores,
                sims: 0,
                moves: vec![],
            };
        };
        let leaf = Leaf::Ordered(v, p);
        let cfg = Config::new(limit);
        let mut tree = Search::new(C4, s, leaf, cfg, Rng::new(0));
        tree.simulate();
        // First expansion has no child visits. Initialise the root only,
        // retaining positive mass for every legal move and unchanged inner search.
        let mut dump = tree.dump();
        let edges = &mut dump.nodes[0].edges;
        let mut legacy: Vec<_> = edges
            .iter()
            .map(|e| p.raw(&s, C4.landing(&s, e.mv)))
            .collect();
        let mut direct: Vec<_> = edges
            .iter()
            .map(|e| 4. * scores[e.mv as usize] as f64)
            .collect();
        softmax(&mut legacy);
        softmax(&mut direct);
        for ((e, a), b) in edges.iter_mut().zip(legacy).zip(direct) {
            e.prior = ((1. - share) * a + share * b).max(f64::MIN_POSITIVE);
        }
        tree = Search::restore(C4, leaf, cfg, &dump);
        while tree.sims < u64::from(limit) && !expired() {
            tree.simulate();
        }
        let moves = tree.moves();
        let mut best = (player::choose(scores), 0, f64::NEG_INFINITY);
        for &(a, n, q) in &moves {
            if scores[a as usize].is_finite() && n > 0 && (n > best.1 || n == best.1 && q > best.2)
            {
                best = (a, n, q);
            }
        }
        Decision {
            action: best.0,
            scores,
            sims: tree.sims,
            moves,
        }
    }
}
