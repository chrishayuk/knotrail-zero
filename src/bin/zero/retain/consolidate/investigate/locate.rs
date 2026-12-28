//! No solver calls. A counterexample is a legal line against a frozen player.
use super::*;
pub(super) struct Failure {
    pub root: State,
    pub own: Vec<State>,
    pub line: String,
    pub first: usize,
    pub group: usize,
}
pub(super) fn failure(a: &Anchor, old: &Player, p: &Player) -> Option<Failure> {
    let (status, _, line) = check(p, a.root);
    if status == 'W' {
        return None;
    }
    let mut own = vec![];
    let mut s = a.root;
    for (i, c) in line.bytes().enumerate() {
        if i % 2 == 0 {
            own.push(s)
        }
        s = C4.play(&s, c - b'1');
    }
    let first = own
        .iter()
        .position(|&t| pick(old, t) != pick(p, t))
        .unwrap();
    let group =
        usize::from(first > 0) + 2 * usize::from(own.len() >= 4) + 4 * usize::from(a.calls > 32);
    Some(Failure {
        root: a.root,
        own,
        line,
        first,
        group,
    })
}
// Intervene on one move then hand all replies back to the old policy.
// Loss of even one covered reply makes this a fragile transition.
fn fragile(f: &Failure, old: &Player, p: &Player) -> Option<usize> {
    for (i, &s) in f.own.iter().enumerate().skip(f.first) {
        if pick(old, s) == pick(p, s) {
            continue;
        }
        if verify_with_limit(s, |_, t| pick(old, t), 4096).0 != 'W' {
            continue;
        }
        let trial = verify_with_limit(
            s,
            |prev, t| {
                if prev.is_none() {
                    pick(p, t)
                } else {
                    pick(old, t)
                }
            },
            4096,
        );
        match trial.0 {
            'F' => return Some(i),
            '?' => return None,
            _ => {}
        }
    }
    None
}
// A certificate of minimality is restricted to old-move overrides on
// the recorded witness. Re-run every defence, including off-witness ones.
fn minimum(f: &Failure, old: &Player, p: &Player) -> (&'static str, Vec<usize>, usize) {
    let changes: Vec<_> = f
        .own
        .iter()
        .enumerate()
        .filter_map(|(i, &s)| (pick(old, s) != pick(p, s)).then_some(i))
        .collect();
    let mut trials = 0;
    for size in 1..=changes.len() {
        let mut unknown = false;
        for mask in 1usize..(1 << changes.len()) {
            if mask.count_ones() as usize != size {
                continue;
            }
            if trials == 128 {
                return ("limit", vec![], trials);
            }
            let ids: Vec<_> = changes
                .iter()
                .enumerate()
                .filter_map(|(j, &i)| (mask & (1 << j) != 0).then_some(i))
                .collect();
            let choose = |_: Option<State>, t: State| {
                if ids.iter().any(|&i| f.own[i] == t) {
                    pick(old, t)
                } else {
                    pick(p, t)
                }
            };
            trials += 1;
            match verify_with_limit(f.root, choose, 4096).0 {
                'W' => return ("proved", ids, trials),
                '?' => unknown = true,
                _ => {}
            }
        }
        if unknown {
            return ("limit", vec![], trials);
        }
    }
    ("none", vec![], trials)
}
pub(super) fn single(d: &Dirs, seed: u64) {
    let path = dir(d, seed);
    let m = read(&path, 100, "slow");
    let old = direct(&read(&path, 0, "slow").policy);
    let p = direct(&m.policy);
    let mut book = Evaluator::create(Path::new(&format!("{path}/private.knotrail")), &C4).unwrap();
    book.install_mind(&m, "before repair").unwrap();
    let bank = anchors(d, seed);
    let mut cases = log(
        d,
        &format!("cases-{seed}"),
        "mine theirs old calls split current witness first random fragile minimum ids trials",
    );
    let mut pools: [Vec<State>; 6] = Default::default();
    let mut excluded = HashSet::new();
    let mut r = Rng::of(seed, 1200002, 0);
    let start = cpu();
    for a in &bank {
        let s = a.root;
        write!(
            cases,
            "{} {} {} {} {} ",
            s.mine,
            s.theirs,
            u8::from(a.old),
            a.calls,
            a.slot
        )
        .unwrap();
        if a.slot >= 2 || !a.old {
            writeln!(cases, "{} - - - - - - 0", check(&p, s).0).unwrap();
            continue;
        }
        pools[0].push(s);
        let Some(f) = failure(a, &old, &p) else {
            writeln!(cases, "W - - - - - - 0").unwrap();
            continue;
        };
        let random = r.below(f.own.len());
        let frag = fragile(&f, &old, &p);
        let (cert, ids, trials) = minimum(&f, &old, &p);
        let chosen = if ids.is_empty() {
            f.first
        } else {
            ids[r.below(ids.len())]
        };
        let ix = |i: usize| i.to_string();
        let list = if ids.is_empty() {
            "-".to_string()
        } else {
            ids.iter().copied().map(ix).collect::<Vec<_>>().join(",")
        };
        writeln!(
            cases,
            "F {} {} {random} {} {cert} {list} {trials}",
            f.line,
            f.first,
            frag.map_or("-".to_string(), ix)
        )
        .unwrap();
        for (pool, i) in
            pools[1..]
                .iter_mut()
                .zip([0, random, f.first, frag.unwrap_or(f.first), chosen])
        {
            pool.push(f.own[i])
        }
        excluded.extend(f.own.into_iter().map(canonical));
    }
    println!(
        "seed {seed} {} failures, {:.2}s locating",
        pools[1].len(),
        cpu() - start
    );
    assert!(!pools[1].is_empty());
    let panel = |j| {
        bank.iter()
            .copied()
            .filter(|a| a.slot == j && !excluded.contains(&canonical(a.root)))
            .collect::<Vec<_>>()
    };
    let gate = panel(2);
    let check = panel(3);
    let previous = status(&m, &check);
    let baseline = status(&m, &gate);
    let mut out = log(
        d,
        &format!("single-{seed}"),
        "method pct retained lost added lost_new net cpu_s trial",
    );
    for (name, pool) in [
        "uniform",
        "root",
        "random",
        "first",
        "fragile",
        "minimum",
        "qualified",
    ]
    .into_iter()
    .zip(pools.iter().chain([&pools[3]]))
    {
        let t = cpu();
        let raw = rehearsal(&m, pool, seed);
        let (candidate, pct) = if name == "qualified" {
            let (q, rate, _) = qualify(&mut book, &m, &raw, &gate, &baseline);
            (q, rate)
        } else {
            (raw, 100)
        };
        let pin = private(&mut book, &candidate);
        let cost = cpu() - t;
        let c = delta(&check, &previous, &status(&candidate, &check));
        writeln!(
            out,
            "{name} {pct} {} {} {} {} {} {cost:.6} {pin}",
            c.kept,
            c.lost,
            c.added,
            c.lost_new,
            c.added as i32 - c.lost as i32
        )
        .unwrap();
        save(&path, 100, name, &candidate);
    }
}

// Any successful superset of a refuted patch must change at least one
// still-unmodified own decision on this particular refutation. Breadth-first
// expansion therefore proves minimum cardinality within the override class.
fn across(root: State, old: &Player, p: &Player) -> (Option<Vec<State>>, usize) {
    search_overrides(root, |s| pick(old, s), |s| pick(p, s))
}
fn search_overrides(
    root: State,
    old: impl Fn(State) -> u8,
    now: impl Fn(State) -> u8,
) -> (Option<Vec<State>>, usize) {
    bounded(root, old, now, 4, 512, 4096)
}
pub(super) fn bounded(
    root: State,
    old: impl Fn(State) -> u8,
    now: impl Fn(State) -> u8,
    depth: usize,
    budget: usize,
    calls: usize,
) -> (Option<Vec<State>>, usize) {
    let mut queue = VecDeque::from([Vec::<State>::new()]);
    let mut seen = HashSet::new();
    let mut tried = 0;
    while let Some(patch) = queue.pop_front() {
        if tried == budget || patch.len() > depth {
            return (None, tried);
        }
        let choose = |_: Option<State>, s: State| if patch.contains(&s) { old(s) } else { now(s) };
        tried += 1;
        let (result, _, line) = verify_with_limit(root, choose, calls);
        if result == 'W' {
            return (Some(patch), tried);
        }
        if result == '?' {
            return (None, tried);
        }
        let mut t = root;
        for (j, c) in line.bytes().enumerate() {
            if j % 2 == 0 && !patch.contains(&t) && old(t) != now(t) {
                let mut next = patch.clone();
                next.push(t);
                next.sort_unstable();
                if seen.insert(next.clone()) {
                    queue.push_back(next)
                }
            }
            t = C4.play(&t, c - b'1');
        }
    }
    unreachable!("the historical policy itself wins")
}
pub(super) fn branches(d: &Dirs, seed: u64) {
    let path = dir(d, seed);
    let old = direct(&read(&path, 0, "slow").policy);
    let m = read(&path, 100, "slow");
    let p = direct(&m.policy);
    let mut pool = vec![];
    let mut out = log(
        d,
        &format!("branches-{seed}"),
        "mine theirs trials size chosen_mine chosen_theirs overrides",
    );
    let mut r = Rng::of(seed, 1200009, 0);
    let start = cpu();
    for a in anchors(d, seed).iter().filter(|a| a.old && a.slot < 2) {
        if let Some(f) = failure(a, &old, &p) {
            let (set, trials) = across(f.root, &old, &p);
            let patch = set.unwrap_or_default();
            let t = if patch.is_empty() {
                f.own[f.first]
            } else {
                patch[r.below(patch.len())]
            };
            pool.push(t);
            let pairs: Vec<_> = patch
                .iter()
                .map(|s| format!("{},{}", s.mine, s.theirs))
                .collect();
            writeln!(
                out,
                "{} {} {trials} {} {} {} {}",
                f.root.mine,
                f.root.theirs,
                patch.len(),
                t.mine,
                t.theirs,
                if pairs.is_empty() {
                    "-".into()
                } else {
                    pairs.join("/")
                }
            )
            .unwrap();
        }
    }
    println!("seed {seed} across replies {:.4}s", cpu() - start);
    let candidate = rehearsal(&m, &pool, seed);
    let mut book = Evaluator::open(Path::new(&format!("{path}/private.knotrail"))).unwrap();
    assert_eq!(book.mind(book.tip).unwrap(), m);
    let pin = private(&mut book, &candidate);
    save(&path, 100, "branches", &candidate);
    fs::write(format!("{}/branch-trial-{seed}.txt", d.out), pin + "\n").unwrap();
}

// Post-qualification follow-up only. No training code reads these results.
pub(super) fn extend(d: &Dirs, seed: u64) {
    let path = dir(d, seed);
    let old = direct(&read(&path, 0, "slow").policy);
    let now = direct(&read(&path, 100, "slow").policy);
    let mut out = log(
        d,
        &format!("extended-{seed}"),
        "mine theirs trials size overrides",
    );
    let cached = |p: Player| {
        let table = std::cell::RefCell::new(std::collections::HashMap::new());
        move |s| *table.borrow_mut().entry(s).or_insert_with(|| pick(&p, s))
    };
    let first = cached(old);
    let last = cached(now);
    for row in fs::read_to_string(format!("{}/branches-{seed}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let fields: Vec<_> = row.split_whitespace().collect();
        if fields[3] != "0" {
            continue;
        }
        let s = State {
            mine: fields[0].parse().unwrap(),
            theirs: fields[1].parse().unwrap(),
        };
        let (patch, trials) = bounded(s, &first, &last, 48, 100_000, 65_536);
        let set = patch.unwrap_or_default();
        let pairs: Vec<_> = set
            .iter()
            .map(|s| format!("{},{}", s.mine, s.theirs))
            .collect();
        writeln!(
            out,
            "{} {} {trials} {} {}",
            s.mine,
            s.theirs,
            set.len(),
            if pairs.is_empty() {
                "-".into()
            } else {
                pairs.join("/")
            }
        )
        .unwrap();
        out.flush().unwrap();
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn fixing_the_first_witness_exposes_a_second_defence() {
        let root = [1, 6, 2, 6]
            .into_iter()
            .fold(C4.start(), |s, m| C4.play(&s, m));
        let ready = C4.play(&root, 3);
        let a = C4.play(&ready, 0);
        let b = C4.play(&ready, 6);
        let old = |s: State| {
            if s == root {
                3
            } else if C4.ply(&s) == 6 {
                if s.theirs & 1 == 0 {
                    0
                } else {
                    4
                }
            } else {
                *C4.moves(&s).as_slice().last().unwrap()
            }
        };
        let now = |s| if s == a || s == b { 5 } else { old(s) };
        assert_eq!(verify(root, |_, s| old(s)).0, 'W');
        for single in [a, b] {
            assert_eq!(
                verify(root, |_, s| if s == single { old(s) } else { now(s) }).0,
                'F'
            )
        }
        let mut expected = vec![a, b];
        expected.sort_unstable();
        assert_eq!(search_overrides(root, old, now).0, Some(expected));
    }
}
