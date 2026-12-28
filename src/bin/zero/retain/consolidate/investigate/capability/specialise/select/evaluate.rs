use super::*;
pub(super) mod general;
use knotrail_zero::arena::shuffled_openings;
const NAMES: [&str; 8] = [
    "old",
    "now",
    "uniform",
    "single",
    "set",
    "reset",
    "unanchored",
    "guard",
];
fn read_rule(d: &Dirs, s: u64, g: u32, name: &str, b: &Bank) -> Rule {
    if matches!(name, "old" | "now") {
        return Rule::base();
    }
    let id = if matches!(name, "reset" | "unanchored") {
        "guard"
    } else {
        name
    };
    let path = file(d, s, g, id);
    let mut r = Rule::parse(&fs::read_to_string(path).unwrap(), b.width()).unwrap();
    if name == "reset" {
        r.carry = 0.
    }
    if name == "unanchored" {
        r.margin = 0.
    }
    r
}
fn act(b: &Bank, rule: &Rule, current: bool, x: State, j: usize) -> (u8, usize) {
    if current {
        let k = b.now.select(&b.dict, &C4, &x);
        (b.dict.choose(&C4, &x, k), k)
    } else {
        rule.act(b, x, j)
    }
}
pub(super) fn play(d: &Dirs, args: &[String]) {
    let s = arg(args, "seed", 101);
    let g = arg(args, "step", 500);
    let name = arg(args, "method", String::from("guard"));
    assert!(NAMES.contains(&name.as_str()));
    let b = bank(s);
    let r = read_rule(d, s, g, &name, &b);
    let mut x = C4.start();
    for m in arg(args, "moves", String::new()).bytes() {
        assert!(
            (b'1'..=b'7').contains(&m)
                && C4.outcome(&x).is_none()
                && C4.moves(&x).as_slice().contains(&(m - b'1'))
        );
        x = C4.play(&x, m - b'1')
    }
    assert!(C4.outcome(&x).is_none());
    let j = arg(args, "owner", NONE);
    assert!(j <= NONE);
    let (m, k) = act(&b, &r, name == "now", x, j);
    println!(
        "column {}, specialist {} from step {}, zero simulations",
        m + 1,
        k,
        [0, 100, 200, 300, 500][k]
    );
}
pub(super) fn matches(d: &Dirs, threads: usize) {
    let key = 1500004;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(
        d,
        "matches",
        "seed method stream wins draws losses cpu_us changes transitions",
    );
    for seed in ALL {
        let b = bank(seed);
        for name in NAMES {
            let rule = read_rule(d, seed, 500, name, &b);
            let results = games(&openings, threads, key, |s, last| {
                let (m, k) = act(&b, &rule, name == "now", s, last);
                (m, k, false)
            });
            let sum = |j: usize| results.iter().map(|r| r.0[j]).sum::<usize>();
            writeln!(
                out,
                "{seed} {name} {key} {} {} {} {:.4} {} {}",
                sum(0),
                sum(1),
                sum(2),
                1e6 * results.iter().map(|r| r.1).sum::<f64>() / sum(3) as f64,
                sum(4),
                sum(5)
            )
            .unwrap();
            out.flush().unwrap()
        }
    }
}
// Independent reverse traversal, ordinary separately compiled experts,
// fresh vote masks, and the controlling specialist in the transposition key.
struct Cross<'a> {
    b: &'a Bank,
    rules: &'a Rule,
    current: bool,
    plain: &'a [Player],
}
impl Cross<'_> {
    fn test(&self, s: State, last: usize, seen: &mut HashMap<(State, usize), bool>) -> bool {
        backward(s, last, seen, &|x, j| self.decision(x, j))
    }
    fn decision(&self, s: State, last: usize) -> (u8, usize) {
        let old = self.b.old.select(&self.b.dict, &C4, &s);
        let (m, owner) = if self.rules.weights.is_empty() {
            let i = if self.current {
                self.b.now.select(&self.b.dict, &C4, &s)
            } else {
                old
            };
            (pick(&self.plain[i], s), i)
        } else {
            let mut masks = [0usize; 7];
            for (i, p) in self.plain.iter().enumerate() {
                masks[pick(p, s) as usize] |= 1 << i
            }
            let mut high = f64::NEG_INFINITY;
            let mut result = (0, 0);
            for (m, &group) in masks.iter().enumerate().filter(|(_, v)| **v > 0) {
                let w = &self.rules.weights;
                let mut score = w[group];
                for side in 0..2 {
                    let pos = if side == 0 { s } else { s.turned() };
                    self.b
                        .dict
                        .active_at(&C4, &pos, m as u8, |i| score += w[32 + 2 * i + side])
                }
                let anchor = group & (1 << old) != 0;
                let keep = group & (1 << last) != 0;
                if anchor {
                    score += self.rules.margin
                }
                if keep {
                    score += self.rules.carry
                }
                if score > high || score == high && anchor {
                    high = score;
                    result = (
                        m as u8,
                        if keep {
                            last
                        } else if anchor {
                            old
                        } else {
                            group.trailing_zeros() as usize
                        },
                    );
                }
            }
            result
        };
        (m, owner)
    }
}
fn backward(
    s: State,
    last: usize,
    seen: &mut HashMap<(State, usize), bool>,
    decide: &impl Fn(State, usize) -> (u8, usize),
) -> bool {
    if let Some(&v) = seen.get(&(s, last)) {
        return v;
    }
    let (m, owner) = decide(s, last);
    let four = |x: u64| {
        [1, 7, 8, 9]
            .into_iter()
            .any(|i| x & (x >> i) & (x >> (2 * i)) & (x >> (3 * i)) != 0)
    };
    let land = |b: u64, c: u8| (0..6).map(|y| 1u64 << (8 * y + c)).find(|&v| v & b == 0);
    let mine = s.mine | land(s.mine | s.theirs, m).unwrap();
    let ok = four(mine)
        || ((mine | s.theirs).count_ones() < 42
            && (0..7).rev().all(|c| {
                let Some(bit) = land(mine | s.theirs, c) else {
                    return true;
                };
                let theirs = s.theirs | bit;
                !four(theirs)
                    && (mine | theirs).count_ones() < 42
                    && backward(State { mine, theirs }, owner, seen, decide)
            }));
    seen.insert((s, last), ok);
    ok
}
fn run(d: &Dirs, roots: &[State], threads: usize, out: &mut impl Write) {
    writeln!(out,"seed step method old now whole possible kept lost gained total common_now outside_bank continuous").unwrap();
    for s in ALL {
        let b = bank(s);
        let plain: Vec<_> = b.ps.iter().map(direct).collect();
        let upper = par::map(roots, threads, |_, &x| oracle::ceiling(&b.dict, x));
        let mut old = vec![];
        let mut now = vec![];
        let mut sustained = vec![];
        for g in [100, 200, 300, 400, 500] {
            for name in NAMES {
                if g != 500 && name != "guard" && !(g == 100 && matches!(name, "old" | "now")) {
                    continue;
                }
                let rule = read_rule(d, s, g, name, &b);
                let cross = Cross {
                    b: &b,
                    rules: &rule,
                    current: name == "now",
                    plain: &plain,
                };
                let wins = par::map(roots, threads, |i, &r| {
                    let ok = prove(r, NONE, &mut 5_000_000, &|x, j| {
                        act(&b, &rule, name == "now", x, j)
                    })
                    .unwrap();
                    assert_eq!(ok, cross.test(r, NONE, &mut HashMap::new()));
                    assert!(!ok || upper[i].1);
                    ok
                });
                match name {
                    "old" => {
                        old = wins.clone();
                        if g == 100 {
                            sustained = old.clone();
                            continue;
                        }
                    }
                    "now" => {
                        now = wins.clone();
                        if g == 100 {
                            continue;
                        }
                    }
                    _ => (),
                }
                let mut n = [0; 11];
                for i in 0..roots.len() {
                    if name == "guard" {
                        sustained[i] &= wins[i]
                    }
                    let (a, b, v) = (old[i], now[i], wins[i]);
                    let (fixed, free) = upper[i];
                    for (j, x) in [
                        a,
                        b,
                        fixed != 0,
                        free,
                        a && v,
                        a && !v,
                        !a && v,
                        v,
                        b && v,
                        v && fixed == 0,
                        name == "guard" && sustained[i],
                    ]
                    .into_iter()
                    .enumerate()
                    {
                        n[j] += usize::from(x)
                    }
                }
                writeln!(out, "{s} {g} {name} {}", n.map(|v| v.to_string()).join(" ")).unwrap();
            }
        }
        out.flush().unwrap()
    }
}
pub(super) fn qualify(d: &Dirs, threads: usize, key: u64) {
    let (mut seen, roots) = original(threads);
    let prior: HashSet<_> = roots.iter().copied().map(canonical).collect();
    for s in ALL {
        for row in fs::read_to_string(format!("{}/boards-{s}", d.work))
            .unwrap()
            .lines()
        {
            let (a, b) = row.split_once(' ').unwrap();
            let x = canonical(State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            });
            assert!(!prior.contains(&x));
            seen.insert(x);
        }
    }
    if key == 0 {
        let mut out = fs::File::create(format!("{}/historical.txt", d.out)).unwrap();
        run(d, &roots, threads, &mut out);
    } else {
        assert!(key > 10_000_000);
        let mut out = fs::File::create_new(format!("{}/fresh.txt", d.out))
            .expect("refusing to overwrite fresh qualification");
        let fresh = draw(&mut seen, key, threads);
        run(d, &fresh, threads, &mut out);
    }
}

fn games(
    openings: &[Vec<u8>],
    threads: usize,
    key: u64,
    decide: impl Fn(State, usize) -> (u8, usize, bool) + Sync,
) -> Vec<([usize; 7], f64)> {
    games_at(openings, threads, key, 100, decide)
}
fn games_at(
    openings: &[Vec<u8>],
    threads: usize,
    key: u64,
    sims: u32,
    decide: impl Fn(State, usize) -> (u8, usize, bool) + Sync,
) -> Vec<([usize; 7], f64)> {
    let results = par::map(openings, threads, |i, line| {
        let mut stats = [0; 7];
        let mut time = 0.;
        for side in 0..2 {
            let mut rng = Rng::of(key, 2, (i * 2 + side) as u64);
            let mut s = line.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
            let mut last = NONE;
            loop {
                let own = C4.ply(&s) as usize % 2 == side;
                if let Some(value) = C4.outcome(&s) {
                    let z = if own { value } else { -value };
                    stats[(1. - z) as usize] += 1;
                    break;
                }
                let m = if own {
                    let start = cpu();
                    let (m, k, skip) = decide(s, last);
                    time += cpu() - start;
                    stats[3] += 1;
                    stats[6] += usize::from(skip);
                    if last != NONE {
                        stats[4] += usize::from(k != last);
                        stats[5] += 1
                    }
                    last = k;
                    m
                } else {
                    Player::rollout(sims).choose(&C4, &s, &mut rng)
                };
                s = C4.play(&s, m);
            }
        }
        (stats, time)
    });
    results
}
