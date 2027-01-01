//! The neural opponent, in plain Rust: the residual network of neural/player.py
//! with its batch normalisation folded into the weights, and the same search.
//! It shares nothing with Zero but the rules.
use knotrail_zero::game::{State, C4};

const CELLS: usize = 42;
struct Conv {
    k: usize,
    from: usize,
    to: usize,
    w: Vec<f32>,
    b: Vec<f32>,
}
struct Dense {
    from: usize,
    w: Vec<f32>,
    b: Vec<f32>,
}
impl Conv {
    /// Channels last: a cell's channels lie together, so the inner loop is a row of weights.
    fn run(&self, x: &[f32], out: &mut Vec<f32>) {
        out.clear();
        out.resize(CELLS * self.to, 0.);
        let r = (self.k / 2) as i32;
        for y in 0..6i32 {
            for c in 0..7i32 {
                let into = &mut out[(y * 7 + c) as usize * self.to..][..self.to];
                into.copy_from_slice(&self.b);
                for dy in 0..self.k as i32 {
                    for dx in 0..self.k as i32 {
                        let (sy, sx) = (y + dy - r, c + dx - r);
                        if !(0..6).contains(&sy) || !(0..7).contains(&sx) {
                            continue;
                        }
                        let from = &x[(sy * 7 + sx) as usize * self.from..][..self.from];
                        let at = (dy as usize * self.k + dx as usize) * self.from * self.to;
                        for (i, &v) in from.iter().enumerate() {
                            if v == 0. {
                                continue;
                            }
                            let row = &self.w[at + i * self.to..][..self.to];
                            for (o, w) in into.iter_mut().zip(row) {
                                *o += v * w;
                            }
                        }
                    }
                }
            }
        }
    }
}
impl Dense {
    fn run(&self, x: &[f32]) -> Vec<f32> {
        (self.w.chunks_exact(self.from).zip(&self.b))
            .map(|(row, b)| b + row.iter().zip(x).map(|(w, x)| w * x).sum::<f32>())
            .collect()
    }
}
fn relu(x: &mut [f32]) {
    for v in x {
        *v = v.max(0.)
    }
}
pub struct Net {
    first: Conv,
    blocks: Vec<(Conv, Conv)>,
    policy: (Conv, Dense),
    value: (Conv, Dense, Dense),
    pub parameters: usize,
}
impl Net {
    /// Two little-endian counts (channels, blocks), then every weight in order.
    pub fn read(bytes: &[u8]) -> Option<Net> {
        let count = |i: usize| Some(u32::from_le_bytes(bytes.get(i * 4..i * 4 + 4)?.try_into().ok()?) as usize);
        let (c, n) = (count(0)?, count(1)?);
        if !(1..=256).contains(&c) || n > 32 || bytes.len() % 4 != 0 {
            return None;
        }
        let all: Vec<f32> = (bytes[8..].chunks_exact(4))
            .map(|b| f32::from_le_bytes(b.try_into().unwrap()))
            .collect();
        let mut at = 0;
        let mut take = |n: usize| {
            let part = all.get(at..at + n)?.to_vec();
            at += n;
            Some(part)
        };
        let mut conv = |k: usize, from: usize, to: usize| {
            Some(Conv { k, from, to, w: take(k * k * from * to)?, b: take(to)? })
        };
        let first = conv(3, 2, c)?;
        let blocks = (0..n).map(|_| Some((conv(3, c, c)?, conv(3, c, c)?))).collect::<Option<_>>()?;
        let (p, v) = (conv(1, c, 2)?, conv(1, c, 1)?);
        let mut dense = |from: usize, to: usize| Some(Dense { from, w: take(from * to)?, b: take(to)? });
        let (pd, v1, v2) = (dense(84, 7)?, dense(42, 64)?, dense(64, 1)?);
        (at == all.len()).then_some(Net { first, blocks, policy: (p, pd), value: (v, v1, v2), parameters: all.len() })
    }
    /// Seven logits and the value for the player to move.
    pub fn predict(&self, s: &State) -> (Vec<f32>, f32) {
        let mut x = vec![0f32; CELLS * 2];
        for y in 0..6 {
            for c in 0..7 {
                let b = C4.bit(c, y);
                x[(y * 7 + c) * 2] = (s.mine & b != 0) as u8 as f32;
                x[(y * 7 + c) * 2 + 1] = (s.theirs & b != 0) as u8 as f32;
            }
        }
        let (mut h, mut a, mut b) = (vec![], vec![], vec![]);
        self.first.run(&x, &mut h);
        relu(&mut h);
        for (one, two) in &self.blocks {
            one.run(&h, &mut a);
            relu(&mut a);
            two.run(&a, &mut b);
            for (h, b) in h.iter_mut().zip(&b) {
                *h = (*h + b).max(0.)
            }
        }
        // The heads were trained on channels first.
        self.policy.0.run(&h, &mut a);
        relu(&mut a);
        let flat: Vec<f32> = (0..2).flat_map(|c| (0..CELLS).map(move |i| (i, c))).map(|(i, c)| a[i * 2 + c]).collect();
        let logits = self.policy.1.run(&flat);
        self.value.0.run(&h, &mut b);
        relu(&mut b);
        let mut v = self.value.1.run(&b);
        relu(&mut v);
        (logits, self.value.2.run(&v)[0].tanh())
    }
}
fn prior(logits: &[f32], s: &State) -> Vec<(u8, f64)> {
    let moves = C4.moves(s);
    let most = moves.as_slice().iter().map(|&m| logits[m as usize]).fold(f32::MIN, f32::max);
    let p: Vec<f32> = moves.as_slice().iter().map(|&m| (logits[m as usize] - most).exp()).collect();
    let sum: f32 = p.iter().sum();
    moves.as_slice().iter().zip(p).map(|(&m, p)| (m, (p / sum) as f64)).collect()
}
struct Node {
    s: State,
    n: u32,
    w: f64,
    over: Option<f64>,
    /// Move, chance, and the node after it once it was visited.
    edges: Vec<(u8, f64, Option<usize>)>,
}
pub struct Tree {
    nodes: Vec<Node>,
    pub sims: u32,
}
impl Tree {
    pub fn new(s: State) -> Tree {
        Tree { nodes: vec![Node { s, n: 0, w: 0., over: C4.outcome(&s), edges: vec![] }], sims: 0 }
    }
    pub fn simulate(&mut self, net: &Net) {
        let mut path = vec![0];
        while !self.nodes[*path.last().unwrap()].edges.is_empty() {
            let at = *path.last().unwrap();
            let node = &self.nodes[at];
            let bonus = 1.5 * (node.n as f64).sqrt();
            let mut best = (f64::NEG_INFINITY, 0);
            for (i, &(_, p, to)) in node.edges.iter().enumerate() {
                let score = match to {
                    None => bonus * p,
                    Some(v) => {
                        let v = &self.nodes[v];
                        -v.w / v.n as f64 + bonus * p / (1 + v.n) as f64
                    }
                };
                if score > best.0 {
                    best = (score, i)
                }
            }
            let (m, _, to) = node.edges[best.1];
            path.push(match to {
                Some(v) => v,
                None => {
                    let s = C4.play(&node.s, m);
                    let v = self.nodes.len();
                    self.nodes.push(Node { s, n: 0, w: 0., over: C4.outcome(&s), edges: vec![] });
                    self.nodes[at].edges[best.1].2 = Some(v);
                    v
                }
            });
        }
        let leaf = *path.last().unwrap();
        let mut z = match self.nodes[leaf].over {
            Some(z) => z,
            None => {
                let (logits, v) = net.predict(&self.nodes[leaf].s);
                self.nodes[leaf].edges = prior(&logits, &self.nodes[leaf].s).into_iter().map(|(m, p)| (m, p, None)).collect();
                v as f64
            }
        };
        for &v in path.iter().rev() {
            self.nodes[v].w += z;
            self.nodes[v].n += 1;
            z = -z;
        }
        self.sims += 1;
    }
    pub fn positions(&self) -> usize {
        self.nodes.len()
    }
    /// Move, visits, and its mean for the player to move. The prior stands in before any visit.
    pub fn moves(&self) -> Vec<(u8, u32, f64)> {
        (self.nodes[0].edges.iter())
            .map(|&(m, p, to)| match to.map(|v| &self.nodes[v]) {
                Some(v) => (m, v.n, -v.w / v.n as f64),
                None if self.sims <= 1 => (m, 0, p),
                None => (m, 0, 0.),
            })
            .collect()
    }
    pub fn best(&self) -> (u8, f64) {
        let root = &self.nodes[0];
        let seen = root.edges.iter().filter_map(|&(m, _, to)| to.map(|v| (m, self.nodes[v].n, -self.nodes[v].w / self.nodes[v].n as f64)));
        let most = seen.max_by(|a, b| a.1.cmp(&b.1).then(a.2.total_cmp(&b.2)).then(b.0.cmp(&a.0)));
        match most {
            Some((m, _, q)) => (m, q),
            None => {
                let mut best = (0, f64::NEG_INFINITY);
                for &(m, p, _) in &root.edges {
                    if p > best.1 {
                        best = (m, p)
                    }
                }
                (best.0, root.w / root.n.max(1) as f64)
            }
        }
    }
    pub fn line(&self) -> Vec<u8> {
        let (mut at, mut out) = (0, vec![]);
        while let Some(&(m, _, Some(v))) = (self.nodes[at].edges.iter()).filter(|e| e.2.is_some()).max_by_key(|e| self.nodes[e.2.unwrap()].n) {
            out.push(m);
            at = v;
        }
        out
    }
}
