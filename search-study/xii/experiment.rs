use rng::Rng;
use std::{
    collections::HashSet,
    io::{self, BufRead},
};
#[cfg(c)]
const END: u32 = 36;
#[cfg(o)]
const END: u32 = 54;
#[cfg(c)]
struct Panel {
    off: CompiledPolicy,
    on: CompiledPolicy,
    group: CompiledPolicy,
    legacy: policy::regions::Regions,
}
#[cfg(c)]
impl Panel {
    fn load(_: &str) -> Self {
        let read = |name: &str| {
            policy::regions::Plan::decode(
                &fs::read_to_string(format!("results/route/players/101-100-{name}.zero")).unwrap(),
            )
            .unwrap()
        };
        let on = read("joint").base;
        let mut p = on.clone();
        p.terms[176].weight = 0.;
        let off = read("off").base;
        assert_eq!(p, off);
        p.terms.truncate(p.terms.len() / 2);
        Self {
            off: off.compile(&ENV),
            on: on.compile(&ENV),
            group: p.compile(&ENV),
            legacy: read("term").compile(&ENV),
        }
    }
}
struct Row {
    m: u8,
    off: f64,
    on: f64,
    group: f64,
}
struct Decision {
    rows: Vec<Row>,
    a: usize,
    b: usize,
    features: Vec<f64>,
}
fn winner(rows: &[Row], alpha: f64) -> usize {
    let mut best = f64::NEG_INFINITY;
    let mut idx = 0;
    for (i, r) in rows.iter().enumerate() {
        let v = if alpha == 1. {
            r.on
        } else {
            r.off + (r.on - r.off) * alpha
        };
        if v > best {
            best = v;
            idx = i
        }
    }
    idx
}
fn decide(p: &Panel, s: State) -> Decision {
    #[cfg(o)]
    let mark = p.marked(s);
    let mut rows = vec![];
    for &m in ENV.moves(&s).as_slice() {
        #[cfg(c)]
        let (off, on, group) = {
            let cell = ENV.landing(&s, m);
            (
                p.off.raw(&s, cell),
                p.on.raw(&s, cell),
                p.group.raw(&s, cell),
            )
        };
        #[cfg(o)]
        let (off, on, group) = {
            if m == 64 {
                (0., 0., 0.)
            } else {
                let mut z = Vec::new();
                p.scores(s, mark, m, &mut z);
                (z[0] as f64 / 1e6, z[1] as f64 / 1e6, z[2] as f64 / 1e6)
            }
        };
        rows.push(Row { m, off, on, group });
    }
    let a = winner(&rows, 0.);
    let b = winner(&rows, 1.);
    let mut features = vec![];
    if a != b {
        let x = &rows[a];
        let y = &rows[b];
        let gap = x.off - y.off;
        let over = y.on - x.on;
        let first = x.group - y.group;
        let second = gap - first;
        features = vec![
            ENV.ply(&s) as f64,
            rows.len() as f64,
            rows.iter().filter(|r| r.off != r.on).count() as f64,
            gap,
            over,
            gap / (gap + over),
            x.on - x.off,
            y.on - y.off,
            first,
            second,
            first.abs() + second.abs(),
            x.group,
            y.group,
            x.off - x.group,
            y.off - y.group,
        ];
    }
    Decision {
        rows,
        a,
        b,
        features,
    }
}
fn canonical(s: State) -> State {
    fn perm(mut a: u64, k: u8) -> u64 {
        let mut v = 0;
        while a != 0 {
            let n = a.trailing_zeros();
            a &= a - 1;
            let (mut x, mut y) = (n % 8, n / 8);
            if k & 1 != 0 {
                x = ENV.w as u32 - 1 - x
            }
            if k & 2 != 0 {
                y = 7 - y
            }
            if k & 4 != 0 {
                std::mem::swap(&mut x, &mut y)
            }
            v |= 1 << (8 * y + x);
        }
        v
    }
    (0..if cfg!(o) { 8 } else { 2 })
        .map(|k| State {
            mine: perm(s.mine, k),
            theirs: perm(s.theirs, k),
        })
        .min()
        .unwrap()
}
fn read_states(f: &str) -> Vec<State> {
    fs::read_to_string(f)
        .unwrap()
        .lines()
        .map(|l| {
            let mut z = l.split_whitespace().map(|v| v.parse().unwrap());
            State {
                mine: z.next().unwrap(),
                theirs: z.next().unwrap(),
            }
        })
        .collect()
}
fn rollout(
    p: &Panel,
    root: State,
    m: u8,
    kind: u32,
    seed: u64,
    seen: &mut HashSet<State>,
    blocked: &HashSet<State>,
) -> Option<i32> {
    let mut rng = Rng::new(seed);
    let mut s = ENV.play(&root, m);
    let mut sign = -1;
    loop {
        let key = canonical(s);
        if blocked.contains(&key) {
            return None;
        }
        seen.insert(key);
        if let Some(z) = ENV.outcome(&s) {
            return Some(sign * z as i32);
        }
        let moves = ENV.moves(&s);
        let choice = if kind >= 2 || moves.n == 1 {
            moves.m[rng.below(moves.n as usize)]
        } else {
            let d = decide(p, s);
            d.rows[if kind == 0 { d.a } else { d.b }].m
        };
        s = ENV.play(&s, choice);
        sign = -sign;
    }
}
fn generate(p: &Panel, args: &[String]) {
    let mut rng = Rng::new(args[3].parse().unwrap());
    let n: usize = args[4].parse().unwrap();
    let blocked: HashSet<_> = read_states(&args[5]).into_iter().map(canonical).collect();
    let mut seen = HashSet::new();
    let kind = &args[1];
    let mut count = 0;
    let mut examined = 0usize;
    for _ in 0..10_000_000 {
        if count == n {
            break;
        }
        let mut s = ENV.start();
        let mut path = String::new();
        let mut candidates = vec![];
        let depth = match kind.as_str() {
            "train" => END + 5,
            "games" => {
                if count % 2 == 0 {
                    if cfg!(o) {
                        16
                    } else {
                        8
                    }
                } else if cfg!(o) {
                    24
                } else {
                    12
                }
            }
            _ => END,
        };
        while ENV.outcome(&s).is_none() {
            let moves = ENV.moves(&s);
            let ply = ENV.ply(&s);
            if moves.n > 1 && (ply == depth || (kind == "train" && ply >= 8)) {
                candidates.push((s, path.len()));
            }
            if ply >= depth {
                break;
            }
            let m = moves.m[rng.below(moves.n as usize)];
            s = ENV.play(&s, m);
            path.push_str(&format!("{m:02x}"));
        }
        while !candidates.is_empty() {
            let i = rng.below(candidates.len());
            let (root, k) = candidates.swap_remove(i);
            let key = canonical(root);
            if blocked.contains(&key) || seen.contains(&key) {
                continue;
            }
            examined += 1;
            if kind != "train" && kind != "challenge" {
                println!("{} {} {}", root.mine, root.theirs, &path[..k]);
                seen.insert(key);
                count += 1;
                break;
            }
            let d = decide(p, root);
            if d.a == d.b {
                continue;
            }
            let (x, y) = (d.rows[d.a].m, d.rows[d.b].m);
            let mut z = vec![];
            if kind == "train" {
                for j in 0..6 {
                    let seed = rng.draw();
                    for m in [x, y] {
                        if let Some(q) = rollout(p, root, m, j, seed, &mut seen, &blocked) {
                            z.push(q)
                        }
                    }
                }
                if z.len() != 12 {
                    continue;
                }
            }
            println!(
                "{} {} {} {} {} {:?} {:?}",
                root.mine,
                root.theirs,
                &path[..k],
                x,
                y,
                d.features,
                z
            );
            seen.insert(key);
            count += 1;
            break;
        }
    }
    eprintln!("{} scanned {examined} found {count}", kind);
    assert_eq!(count, n);
    let mut list: Vec<_> = seen.into_iter().collect();
    list.sort();
    fs::write(
        &args[6],
        list.iter()
            .map(|v| format!("{} {}\n", v.mine, v.theirs))
            .collect::<String>(),
    )
    .unwrap();
}
enum Tree {
    Leaf(f64),
    Split(usize, f64, Box<Tree>, Box<Tree>),
}
impl Tree {
    fn parse(z: &mut std::str::SplitWhitespace<'_>) -> Self {
        let f: i32 = z.next().unwrap().parse().unwrap();
        let v = z.next().unwrap().parse().unwrap();
        if f < 0 {
            Self::Leaf(v)
        } else {
            Self::Split(
                f as usize,
                v,
                Box::new(Self::parse(z)),
                Box::new(Self::parse(z)),
            )
        }
    }
    fn get(&self, x: &[f64]) -> f64 {
        match self {
            Self::Leaf(v) => *v,
            Self::Split(f, t, l, r) => {
                if x[*f] <= *t {
                    l.get(x)
                } else {
                    r.get(x)
                }
            }
        }
    }
}
struct Model {
    trees: Vec<Tree>,
    vote: bool,
}
impl Model {
    fn parse(s: &str) -> Self {
        let mut z = s.split_whitespace();
        let vote = z.next().unwrap() == "vote";
        let n: usize = z.next().unwrap().parse().unwrap();
        let trees = (0..n).map(|_| Tree::parse(&mut z)).collect();
        assert!(z.next().is_none());
        Self { trees, vote }
    }
    fn alpha(&self, f: &[f64]) -> f64 {
        let a = self.trees.iter().map(|t| t.get(f)).sum::<f64>() / self.trees.len() as f64;
        if self.vote {
            if a >= 0.5 {
                1.
            } else {
                0.
            }
        } else {
            a
        }
    }
}
fn choices(p: &Panel, s: State, models: &[Model]) -> Vec<u8> {
    let moves = ENV.moves(&s);
    if moves.n == 1 {
        return vec![moves.m[0]; models.len()];
    }
    let d = decide(p, s);
    if d.a == d.b {
        return vec![d.rows[d.a].m; models.len()];
    }
    models
        .iter()
        .map(|t| d.rows[winner(&d.rows, t.alpha(&d.features))].m)
        .collect()
}
type Cache = HashMap<State, Vec<u8>>;
struct Trial<'a> {
    p: &'a Panel,
    models: &'a [Model],
    memo: Cache,
}
impl Trial<'_> {
    fn pick(&mut self, s: State, i: usize) -> u8 {
        self.memo
            .entry(s)
            .or_insert_with(|| choices(self.p, s, self.models))[i]
    }
    fn guarantee(&mut self, s: State, i: usize) -> bool {
        if let Some(z) = ENV.outcome(&s) {
            return z > 0.;
        }
        let a = self.pick(s, i);
        let next = ENV.play(&s, a);
        if let Some(z) = ENV.outcome(&next) {
            return z < 0.;
        }
        ENV.moves(&next)
            .as_slice()
            .iter()
            .all(|&m| self.guarantee(ENV.play(&next, m), i))
    }
    // Hindsight assessment only. At every policy node either endpoint is allowed.
    fn possible(&mut self, s: State) -> bool {
        if let Some(z) = ENV.outcome(&s) {
            return z > 0.;
        }
        let a = self.pick(s, 0);
        let b = self.pick(s, 1);
        [a, b]
            .into_iter()
            .take(if a == b { 1 } else { 2 })
            .any(|m| {
                let next = ENV.play(&s, m);
                if let Some(z) = ENV.outcome(&next) {
                    return z < 0.;
                }
                ENV.moves(&next)
                    .as_slice()
                    .iter()
                    .all(|&r| self.possible(ENV.play(&next, r)))
            })
    }
    fn game(&mut self, mut s: State, i: usize, mut us: bool) -> i32 {
        loop {
            if let Some(z) = ENV.outcome(&s) {
                return 1 + if us { z as i32 } else { -(z as i32) };
            }
            let m = self.pick(s, if us { i } else { 0 });
            s = ENV.play(&s, m);
            us = !us;
        }
    }
}
fn exact(s: State, low: i32, high: i32) -> i32 {
    if let Some(z) = ENV.outcome(&s) {
        return z as i32;
    }
    let mut best = -2;
    for &m in ENV.moves(&s).as_slice() {
        best = best.max(-exact(ENV.play(&s, m), -high, -low.max(best)));
        if best >= high {
            break;
        }
    }
    best
}
fn evaluate(p: &Panel, args: &[String]) {
    let models: Vec<_> = fs::read_to_string(&args[3])
        .unwrap()
        .lines()
        .map(Model::parse)
        .collect();
    let mut t = Trial {
        p,
        models: &models,
        memo: HashMap::new(),
    };
    for line in io::stdin().lock().lines() {
        let l = line.unwrap();
        let mut fields = l.split_whitespace();
        let s = State {
            mine: fields.next().unwrap().parse().unwrap(),
            theirs: fields.next().unwrap().parse().unwrap(),
        };
        t.memo.clear();
        match args[1].as_str() {
            "play" => {
                let v: Vec<_> = (0..models.len())
                    .map(|i| t.game(s, i, true) + t.game(s, i, false))
                    .collect();
                println!("{v:?}")
            }
            "oracle" => println!("{}", u8::from(t.possible(s))),
            "inspect" => {
                let d = decide(p, s);
                let mm = choices(p, s, &models);
                let alpha: Vec<_> = if d.a == d.b {
                    vec![]
                } else {
                    models.iter().map(|z| z.alpha(&d.features)).collect()
                };
                print!("[{:?},{mm:?},{alpha:?}", d.features);
                for r in d.rows {
                    print!(",[{}, {}, {}, {}]", r.m, r.off, r.on, r.group)
                }
                println!("]");
            }
            "history" => {
                #[allow(unused_mut)]
                let mut wins: Vec<_> = (0..models.len()).map(|i| t.guarantee(s, i)).collect();
                #[cfg(c)]
                {
                    fn check(p: &Panel, s: State) -> bool {
                        if let Some(z) = ENV.outcome(&s) {
                            return z > 0.;
                        }
                        let a = p.legacy.choose(&ENV, &s);
                        let t = ENV.play(&s, a);
                        if let Some(z) = ENV.outcome(&t) {
                            return z < 0.;
                        }
                        ENV.moves(&t)
                            .as_slice()
                            .iter()
                            .all(|&m| check(p, ENV.play(&t, m)))
                    }
                    wins.push(check(p, s));
                }
                println!(
                    "{}",
                    wins.iter()
                        .map(|&v| if v { "1" } else { "0" })
                        .collect::<String>()
                )
            }
            "proof" => {
                assert_eq!(ENV.ply(&s), END);
                let mut table = [-2; 65];
                let mut best = -2;
                for &m in ENV.moves(&s).as_slice() {
                    let v = -exact(ENV.play(&s, m), -2, 2);
                    table[m as usize] = v;
                    best = best.max(v);
                }
                let rows: Vec<_> = (0..models.len())
                    .map(|i| {
                        let m = t.pick(s, i);
                        (m, table[m as usize], u8::from(t.guarantee(s, i)))
                    })
                    .collect();
                print!("[{best}");
                for (m, v, w) in rows {
                    print!(",[{m},{v},{w}]")
                }
                println!("]");
            }
            _ => panic!(),
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let p = Panel::load(&args[2]);
    match args[1].as_str() {
        "train" | "challenge" | "games" | "roots" => generate(&p, &args),
        _ => evaluate(&p, &args),
    }
}
