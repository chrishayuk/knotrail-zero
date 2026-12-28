//! Hold the move fixed. A co-voter really proposed that move. Resetting
//! means forgetting the owner only, never changing the orientation bit.
use super::*;
const N: usize = NONE + 1;
#[derive(Clone, Copy)]
struct Choice {
    m: u8,
    j: usize,
    votes: usize,
}
impl Choice {
    fn candidates(self) -> usize {
        self.votes | (1 << self.j)
    }
}
struct Board<'a> {
    p: &'a Shared,
    base: Plan,
    actions: RefCell<HashMap<(State, usize), Choice>>,
}
impl<'a> Board<'a> {
    fn new(p: &'a Shared) -> Self {
        Self {
            p,
            base: ab(),
            actions: RefCell::new(HashMap::new()),
        }
    }
    fn get(&self, x: State, k: usize) -> Choice {
        *self
            .actions
            .borrow_mut()
            .entry((x, k))
            .or_insert_with(|| choice(self.p, &self.base, x, k))
    }
    fn win(&self, x: State, rule: impl Fn(State, usize, Choice) -> usize) -> bool {
        stamp(x, |y, k| {
            let c = self.get(y, k);
            (c.m, rule(y, k, c))
        })
    }
    // First decide which controller continues. Then require every defence.
    fn possible(
        &self,
        x: State,
        k: usize,
        free: bool,
        memo: &mut HashMap<(State, usize), bool>,
    ) -> bool {
        if let Some(v) = memo.get(&(x, k)) {
            return *v;
        }
        let c = self.get(x, k);
        let t = C4.play(&x, c.m);
        let win = if let Some(z) = C4.outcome(&t) {
            z < 0.
        } else {
            (0..N).any(|j| {
                (free || c.candidates() >> j & 1 != 0)
                    && C4.moves(&t).as_slice().iter().all(|&m| {
                        let u = C4.play(&t, m);
                        C4.outcome(&u).is_none() && self.possible(u, j, free, memo)
                    })
            })
        };
        memo.insert((x, k), win);
        win
    }
}
fn choice(p: &Shared, base: &Plan, x: State, k: usize) -> Choice {
    let y = reflect(x);
    let options = p.rank(x, k, false, None, Some((&diagnose::scores(p, y), x > y)));
    let (m, j) = base.act(&options);
    let votes = options
        .solos
        .iter()
        .filter(|q| q.0 == m)
        .fold(0, |v, q| v | (1 << q.1));
    Choice { m, j, votes }
}
pub(super) fn diagnose(d: &Dirs, s: u64, xs: &[State]) {
    let p = bank(s);
    let mut log=log(d,&format!("source-{s}"),"id owner votes outcomes native reset sticky one_vote oracle_vote oracle_free sufficient_subsets");
    for (i, &root) in xs.iter().enumerate() {
        let b = Board::new(&p);
        let x = root.min(reflect(root));
        let c = b.get(x, NONE);
        let mut outcomes = 0usize;
        for u in 0..N {
            if b.win(x, |z, _, a| if z == x { u } else { a.j }) {
                outcomes |= 1 << u
            }
        }
        let native = outcomes >> c.j & 1 != 0;
        let sticky = b.win(x, |_, k, a| if k == NONE { a.j } else { k });
        let one = outcomes & c.candidates() != 0;
        let vote = one || b.possible(x, NONE, false, &mut HashMap::new());
        let free = vote || outcomes != 0 || b.possible(x, NONE, true, &mut HashMap::new());
        let mut wins = 0u32;
        for mask in 0..32 {
            if b.win(x, |_, _, a| if mask >> a.j & 1 != 0 { a.j } else { NONE }) {
                wins |= 1 << mask
            }
        }
        assert_eq!(native, wins >> 31 == 1);
        assert_eq!(
            native,
            stamp(root, |z, k| {
                let flip = root > reflect(root);
                let a = b.get(if flip { reflect(z) } else { z }, k);
                (if flip { 6 - a.m } else { a.m }, a.j)
            })
        );
        writeln!(
            log,
            "{i} {} {} {outcomes} {} {} {} {} {} {} {wins}",
            c.j,
            c.votes,
            u8::from(native),
            wins & 1,
            u8::from(sticky),
            u8::from(one),
            u8::from(vote),
            u8::from(free)
        )
        .unwrap();
    }
}

const WIDTH: usize = 32 * N;
type Counts = [[i32; N]; WIDTH];
fn address(c: Choice) -> usize {
    c.votes * N + c.j
}
fn decide(row: &[i32; N], c: Choice, method: &str, k: usize) -> usize {
    let allow = match method {
        "frame" => return c.j,
        "reset" => return NONE,
        "sticky" => return if k == NONE { c.j } else { k },
        "vote" => c.candidates(),
        "discard" => (1 << c.j) | (1 << NONE),
        "learn" => c.candidates() | (1 << NONE),
        _ => panic!("unknown routing rule"),
    };
    let mut best = c.j;
    for j in 0..N {
        if allow >> j & 1 != 0 && row[j] > row[best] {
            best = j
        }
    }
    best
}
pub(super) struct Router {
    p: Shared,
    base: Plan,
    stats: Counts,
}
impl Router {
    pub fn new(s: u64) -> Self {
        Self {
            p: bank(s),
            base: ab(),
            stats: [[0; N]; WIDTH],
        }
    }
    pub fn load(d: &Dirs, s: u64, g: usize) -> Self {
        let mut v = Self::new(s);
        let data = fs::read_to_string(format!("{}/rules/source-{s}-{g}.txt", d.out)).unwrap();
        assert_eq!(data.lines().count(), WIDTH);
        for (line, row) in data.lines().zip(&mut v.stats) {
            *row = line
                .split_whitespace()
                .map(|v| v.parse().unwrap())
                .collect::<Vec<_>>()
                .try_into()
                .unwrap();
        }
        v
    }
    pub fn act(&self, name: &str, x: State, k: usize) -> Move {
        if name == "ab" {
            return self.base.act(&self.p.options(x, k));
        }
        let flip = name != "shared" && if k < N { x > reflect(x) } else { k >= 2 * N };
        let y = if flip { reflect(x) } else { x };
        let c = choice(&self.p, &self.base, y, k % N);
        if name == "shared" {
            return (c.m, c.j);
        }
        let j = decide(&self.stats[address(c)], c, name, k % N);
        (
            if flip { 6 - c.m } else { c.m },
            j + N * (1 + usize::from(flip)),
        )
    }
}
pub(super) fn train(d: &Dirs, s: u64) {
    let mut v = Router::new(s);
    let mut mask = HashSet::new();
    let roots: Vec<_> = sharing::lessons(&previous(), s, "tied")
        .into_iter()
        .map(|(x, _)| canonical(x))
        .filter(|x| C4.ply(x) >= 17)
        .collect();
    let mut f = log(
        d,
        &format!("routing-{s}"),
        "generation trials informative corrected broken switches resets",
    );
    let mut seen = HashSet::new();
    for g in 1..=500 {
        let mut rng = Rng::of(s, 242005, g);
        let mut delta = [[0; N]; WIDTH];
        let mut n = [0usize; 6];
        for _ in 0..12 {
            let x = roots[rng.below(roots.len())];
            let b = Board::new(&v.p);
            let next = |a: Choice, k| decide(&v.stats[address(a)], a, "learn", k);
            // One round of on-policy self-play, then test both successive decisions.
            let first = b.get(x, NONE);
            let j = next(first, NONE);
            let mut visits = vec![(x, NONE)];
            let after = C4.play(&x, first.m);
            if C4.outcome(&after).is_none() {
                let reply = b.get(after, NONE);
                let y = C4.play(&after, reply.m);
                if C4.outcome(&y).is_none() {
                    visits.push((y, j))
                }
            }
            for (y, k) in visits {
                if !seen.insert((y, k)) {
                    continue;
                }
                let c = b.get(y, k);
                let chosen = next(c, k);
                let eligible = c.candidates() | (1 << NONE);
                let mut successes = 0;
                for u in 0..N {
                    if eligible >> u & 1 == 0 {
                        continue;
                    }
                    let act = |z, i| {
                        let a = b.get(z, i);
                        (a.m, if z == y { u } else { next(a, i) })
                    };
                    if prove(y, k, &mut 5_000_000, &act).unwrap() {
                        successes |= 1 << u
                    }
                }
                let native = successes >> c.j & 1;
                let deployed = successes >> chosen & 1;
                for (u, change) in delta[address(c)].iter_mut().enumerate() {
                    if eligible >> u & 1 != 0 {
                        *change += ((successes >> u) & 1) as i32 - native as i32
                    }
                }
                for (t, flag) in n.iter_mut().zip([
                    true,
                    successes != 0 && successes != eligible,
                    deployed > native,
                    native > deployed,
                    chosen != c.j,
                    chosen == NONE,
                ]) {
                    *t += usize::from(flag)
                }
            }
            mask.extend(b.actions.into_inner().keys().map(|&(x, _)| canonical(x)));
        }
        for (row, changes) in v.stats.iter_mut().zip(delta) {
            for (a, b) in row.iter_mut().zip(changes) {
                *a += b
            }
        }
        writeln!(f, "{g} {}", n.map(|v| v.to_string()).join(" ")).unwrap();
        if matches!(g, 25 | 100 | 250 | 500) {
            let mut out = BufWriter::new(
                fs::File::create(format!("{}/rules/source-{s}-{g}.txt", d.out)).unwrap(),
            );
            for row in v.stats {
                writeln!(out, "{}", row.map(|x| x.to_string()).join(" ")).unwrap()
            }
        }
    }
    let mut xs = mask.into_iter().collect::<Vec<_>>();
    xs.sort_unstable();
    let mut f = BufWriter::new(fs::File::create(format!("{}/consulted-{s}", d.work)).unwrap());
    for x in xs {
        writeln!(f, "{} {}", x.mine, x.theirs).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn controller_contract_respects_support_and_ties() {
        let c = Choice {
            m: 4,
            j: 2,
            votes: 5,
        };
        assert_eq!(decide(&[0; 6], c, "learn", 0), 2);
        let scores = [3, 9, 0, 5, 6, 4];
        assert_eq!(decide(&scores, c, "learn", 0), NONE);
        assert_eq!(decide(&scores, c, "discard", 0), NONE);
        assert_eq!(decide(&scores, c, "vote", 0), 0);
        assert_eq!(decide(&scores, c, "sticky", 1), 1);
        assert_eq!(decide(&scores, c, "sticky", NONE), 2);
    }
    #[test]
    fn fixed_frame_carries_orientation_even_if_identity_is_discarded() {
        let mut p = Router::new(102);
        let q = sharing::Player::load(&previous(), 102);
        p.stats.fill([3, 5, 4, 8, 1, 10]);
        let mut rng = Rng::of(242111, 1, 1);
        let mut x = C4.start();
        while C4.outcome(&x).is_none() {
            for k in [NONE, 0, N, N + NONE, 2 * N, 2 * N + NONE] {
                let (m, j) = p.act("frame", x, k);
                assert_eq!((m, j), q.act("frame", x, k));
                for name in ["reset", "sticky", "learn", "vote", "discard"] {
                    let (n, u) = p.act(name, x, k);
                    assert_eq!((n, u / N), (m, j / N));
                }
            }
            let ms = C4.moves(&x);
            x = C4.play(&x, ms.as_slice()[rng.below(ms.as_slice().len())])
        }
    }
}
