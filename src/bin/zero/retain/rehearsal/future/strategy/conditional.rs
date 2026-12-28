//! A computation spans an earlier choice, the observed reply and a move
//! currently available. Only the previous own-turn board is carried forward.
use super::*;
use knotrail_zero::model::Template;
const PAST: usize = 24;
const NOW: usize = 64;
const KEEP: usize = 32;
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Mode {
    Base,
    Replay,
    Reply,
    Sequence,
    Shuffled,
}
use Mode::*;
fn active(t: &Template, s: State, b: u64) -> bool {
    let (x, y) = cell_of(&C4, b);
    fits(&C4, t, &s, x, y)
}
fn history(s: State, t: State) -> (u64, State, u64) {
    let mine = t.mine ^ s.mine;
    let theirs = t.theirs ^ s.theirs;
    assert_eq!((mine.count_ones(), theirs.count_ones()), (1, 1));
    (
        mine,
        State {
            mine: s.theirs,
            theirs: t.mine,
        },
        theirs,
    )
}
struct Row {
    old: Vec<bool>,
    reply: Vec<bool>, // template responses at actual actions
    moves: Vec<u8>,   // one mask of legal move indices per template
    logits: Vec<f64>,
    target: Vec<f64>,
}
fn row(p: &Policy, c: &CompiledPolicy, old: State, l: &Lesson) -> Row {
    let s = l.s;
    let (a, middle, b) = history(old, s);
    let mv = C4.moves(&s);
    let land: Vec<_> = mv.as_slice().iter().map(|&m| C4.landing(&s, m)).collect();
    let mut r = Row {
        old: vec![],
        reply: vec![],
        moves: vec![],
        logits: land.iter().map(|&m| c.raw(&s, m)).collect(),
        target: l.share.clone(),
    };
    for t in &p.terms {
        let t = &t.template;
        r.old.push(active(t, old, a));
        r.reply.push(active(t, middle, b));
        let mask = land.iter().enumerate().fold(0u8, |bits, (i, &loc)| {
            bits | ((active(t, s, loc) as u8) << i)
        });
        r.moves.push(if mask == (1u8 << land.len()) - 1 {
            0
        } else {
            mask
        });
    }
    r
}
#[derive(Clone, Copy, Debug)]
struct Rule {
    own: Option<usize>,
    response: Option<usize>,
    now: usize,
    w: f64,
}
impl Rule {
    fn mask(&self, r: &Row, past: &Row) -> u8 {
        if self.own.is_some_and(|i| !past.old[i]) || self.response.is_some_and(|i| !past.reply[i]) {
            0
        } else {
            r.moves[self.now]
        }
    }
}
fn top(rows: &[Row], n: usize, what: impl Fn(&Row, usize) -> bool, binary: bool) -> Vec<usize> {
    let mut ids: Vec<_> = (0..rows[0].moves.len()).collect();
    ids.sort_by_cached_key(|&i| {
        let count = rows.iter().filter(|r| what(r, i)).count();
        std::cmp::Reverse(if binary {
            count * (rows.len() - count)
        } else {
            count
        })
    });
    ids.truncate(n);
    ids
}
fn indices(n: usize, mode: Mode, key: u64) -> Vec<usize> {
    let mut ids: Vec<_> = (0..n).collect();
    if mode == Shuffled {
        shuffle(&mut ids, key)
    }
    ids
}
fn discover(rows: &[Row], mode: Mode, key: u64) -> Vec<Rule> {
    if mode == Base {
        return vec![];
    }
    let old = top(rows, PAST, |r, i| r.old[i], true);
    let reply = top(rows, PAST, |r, i| r.reply[i], true);
    let now = top(rows, NOW, |r, i| r.moves[i] != 0, false);
    let own = if matches!(mode, Replay | Reply) {
        vec![None]
    } else {
        old.into_iter().map(Some).collect()
    };
    let opponent = if mode == Replay {
        vec![None]
    } else {
        reply.into_iter().map(Some).collect()
    };
    let order = indices(rows.len(), mode, key);
    let mut scores = vec![(0., 0., 0usize); own.len() * opponent.len() * now.len()];
    for (r, &j) in rows.iter().zip(&order) {
        let past = &rows[j];
        let mut prob = r.logits.clone();
        softmax(&mut prob);
        let mut changes = vec![];
        for (k, &i) in now.iter().enumerate() {
            let mask = r.moves[i];
            if mask == 0 {
                continue;
            }
            let (mut mass, mut delta) = (0., 0.);
            for (v, (&q, &y)) in prob.iter().zip(&r.target).enumerate() {
                if mask & (1 << v) != 0 {
                    mass += q;
                    delta += y - q
                }
            }
            changes.push((k, delta, mass * (1. - mass)))
        }
        for (a, id) in own.iter().enumerate() {
            if id.is_some_and(|i| !past.old[i]) {
                continue;
            }
            for (b, id) in opponent.iter().enumerate() {
                if id.is_some_and(|i| !past.reply[i]) {
                    continue;
                }
                let off = (a * opponent.len() + b) * now.len();
                for &(k, d, h) in &changes {
                    let row = &mut scores[off + k];
                    row.0 += d;
                    row.1 += h;
                    row.2 += 1;
                }
            }
        }
    }
    let mut ranked = vec![];
    for (i, (d, h, n)) in scores.into_iter().enumerate() {
        if n < 64 {
            continue;
        }
        let t = i / now.len();
        ranked.push((
            d * d / (h + 2.),
            Rule {
                own: own[t / opponent.len()],
                response: opponent[t % opponent.len()],
                now: now[i % now.len()],
                w: 0.,
            },
        ));
    }
    ranked.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut rules: Vec<_> = ranked.into_iter().take(KEEP).map(|x| x.1).collect();
    assert_eq!(rules.len(), KEEP);
    // Jointly fit residual logit coefficients on the same trajectory lessons.
    let masks: Vec<[u8; KEEP]> = rows
        .iter()
        .zip(order)
        .map(|(r, j)| std::array::from_fn(|i| rules[i].mask(r, &rows[j])))
        .collect();
    for _ in 0..60 {
        let mut grad = [0.; KEEP];
        let mut diag = [0.; KEEP];
        for (r, ms) in rows.iter().zip(&masks) {
            let mut prob = r.logits.clone();
            for (rule, &mask) in rules.iter().zip(ms) {
                if mask != 0 {
                    for (v, x) in prob.iter_mut().enumerate() {
                        if mask & (1 << v) != 0 {
                            *x += rule.w
                        }
                    }
                }
            }
            softmax(&mut prob);
            for (i, &mask) in ms.iter().enumerate() {
                if mask == 0 {
                    continue;
                }
                let mut mass = 0.;
                for (v, (&x, &y)) in prob.iter().zip(&r.target).enumerate() {
                    if mask & (1 << v) != 0 {
                        mass += x;
                        grad[i] += y - x
                    }
                }
                diag[i] += mass * (1. - mass)
            }
        }
        for (i, rule) in rules.iter_mut().enumerate() {
            rule.w += 0.05 * (grad[i] - 2. * rule.w) / (diag[i] + 2.);
        }
    }
    rules
}
struct Strategy {
    name: String,
    policy: Policy,
    compiled: CompiledPolicy,
    rules: Vec<Rule>,
}
impl Strategy {
    fn choose(&self, old: Option<State>, s: State) -> u8 {
        self.without(old, s, None)
    }
    fn without(&self, old: Option<State>, s: State, skip: Option<usize>) -> u8 {
        let mv = C4.moves(&s);
        let mut scores = [0.; 7];
        let ts = &self.policy.terms;
        let prev = old.map(|a| (a, history(a, s)));
        let mut corrections = vec![];
        if let Some((a, (mine, middle, theirs))) = prev {
            for (i, r) in self.rules.iter().enumerate() {
                if Some(i) == skip {
                    continue;
                }
                if r.own.is_some_and(|i| !active(&ts[i].template, a, mine))
                    || r.response
                        .is_some_and(|i| !active(&ts[i].template, middle, theirs))
                {
                    continue;
                }
                corrections.push(r)
            }
        }
        for (i, &m) in mv.as_slice().iter().enumerate() {
            let loc = C4.landing(&s, m);
            scores[i] = self.compiled.raw(&s, loc);
            for rule in &corrections {
                if active(&ts[rule.now].template, s, loc) {
                    scores[i] += rule.w
                }
            }
        }
        mv.m[first(&scores[..mv.n as usize])]
    }
}
fn fit_models(dir: &ConfigDir, seed: u64, seen: &mut HashSet<State>) -> Vec<Strategy> {
    let p = crate::args::load_policy(&format!("results/future/average-{seed}.policy"));
    let cp = p.compile(&C4);
    let mut rng = Rng::of(991_017, seed, 0);
    let mut rows = vec![];
    while rows.len() < 8192 {
        let path = game(&cp, rng.draw());
        for e in &path {
            seen.insert(canonical(e.l.s));
        }
        for seq in path.windows(3) {
            if seq[2].l.share.len() > 1 {
                rows.push(row(&p, &cp, seq[0].l.s, &seq[2].l))
            }
        }
    }
    let mut f = assess::writer(
        &dir.out,
        &format!("rules-{seed}"),
        "method own_term response_term current_term coefficient",
    );
    let mut models = vec![];
    for (name, n, mode) in [
        ("Base", 8192, Base),
        ("Replay", 8192, Replay),
        ("Reply", 8192, Reply),
        ("Half", 4096, Sequence),
        ("Sequence", 8192, Sequence),
        ("Shuffled", 8192, Shuffled),
    ] {
        let rules = discover(&rows[..n], mode, seed * 100);
        for r in &rules {
            let id = |x: Option<usize>| x.map(|i| i.to_string()).unwrap_or_else(|| "-".into());
            writeln!(
                f,
                "{name} {} {} {} {}",
                id(r.own),
                id(r.response),
                r.now,
                r.w
            )
            .unwrap()
        }
        let model = Strategy {
            name: name.into(),
            policy: p.clone(),
            compiled: p.compile(&C4),
            rules,
        };
        models.push(model)
    }
    models
}
// The initial action is common to every variant. Try every legal reply,
// then finish with the same direct opponent and the actual observed history.
fn finish(old: State, after: State, model: &Strategy, opponent: &Player) -> i8 {
    let mut s = after;
    let mut who = true;
    let mut prev = old;
    let mut rng = Rng::new(0);
    while C4.outcome(&s).is_none() {
        let m = if who {
            let m = model.choose(Some(prev), s);
            prev = s;
            m
        } else {
            opponent.choose(&C4, &s, &mut rng)
        };
        s = C4.play(&s, m);
        who = !who;
    }
    (C4.outcome(&s).unwrap() * if who { 1. } else { -1. }) as i8
}
fn replies(dir: &ConfigDir, seed: u64, models: &[Strategy], seen: &mut HashSet<State>) {
    let mut rng = Rng::of(991_019, seed, 0);
    let mut roots = vec![];
    let base = direct(&models[0].policy);
    while roots.len() < 1024 {
        let s = starts(&C4, Kind::Random, &[], 1, rng.draw())[0];
        let first = models[0].choose(None, s);
        let t = C4.play(&s, first);
        if C4.outcome(&t).is_some()
            || C4.moves(&t).n < 2
            || seen.contains(&canonical(s))
            || seen.contains(&canonical(t))
        {
            continue;
        }
        let moves = C4.moves(&t);
        let next: Vec<_> = moves.as_slice().iter().map(|&m| C4.play(&t, m)).collect();
        if next.iter().any(|&p| seen.contains(&canonical(p))) {
            continue;
        }
        seen.insert(canonical(s));
        seen.insert(canonical(t));
        seen.extend(next.into_iter().map(canonical));
        roots.push((s, first, t))
    }
    let data = par::map(&roots, dir.threads, |i, &(s, first, t)| {
        let mut search = Search::new(
            C4,
            t,
            Leaf::Prior(&models[0].compiled),
            Config::new(SIMS),
            Rng::of(991_029, seed, i as u64),
        );
        search.run();
        let best = search.best().0;
        let mut out = String::new();
        for &m in C4.moves(&t).as_slice() {
            let next = C4.play(&t, m);
            let outcomes: String = models
                .iter()
                .map(|q| match finish(s, next, q, &base) {
                    1 => 'W',
                    0 => 'D',
                    _ => 'L',
                })
                .collect();
            let actions: String = models
                .iter()
                .map(|q| {
                    if C4.outcome(&next).is_some() {
                        '-'
                    } else {
                        char::from(b'0' + q.choose(Some(s), next))
                    }
                })
                .collect();
            out.push_str(&format!(
                "{i} {} {} {first} {m} {best} {outcomes} {actions}\n",
                s.mine, s.theirs
            ));
        }
        out
    });
    let mut f=assess::writer(&dir.out,&format!("replies-{seed}"),"root mine theirs first reply most_visited outcomes moves (Base Replay Reply Half Sequence Shuffled)");
    for block in data {
        write!(f, "{block}").unwrap()
    }
}
fn games(dir: &ConfigDir, m: &Strategy) -> [usize; 3] {
    let opponent = Player::rollout(100);
    let openings = knotrail_zero::arena::shuffled_openings(&C4, 4, 991_018);
    let games = par::map(&openings, dir.threads, |i, line| {
        let mut counts = [0; 3];
        for j in 0..2 {
            let mut s = line.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
            let mut mine = j == 0;
            let mut prev = None;
            let mut rng = Rng::of(991_018, 2, (i * 2 + j) as u64);
            while C4.outcome(&s).is_none() {
                let mv = if mine {
                    let v = m.choose(prev, s);
                    prev = Some(s);
                    v
                } else {
                    opponent.choose(&C4, &s, &mut rng)
                };
                s = C4.play(&s, mv);
                mine = !mine;
            }
            let z = C4.outcome(&s).unwrap() * if mine { 1. } else { -1. };
            counts[(1. - z) as usize] += 1
        }
        counts
    });
    games
        .into_iter()
        .fold([0; 3], |a, b| std::array::from_fn(|i| a[i] + b[i]))
}
pub fn conditional(args: &[String]) {
    let dir = dirs(args);
    let mut seen = HashSet::new();
    let mut trained = vec![];
    for seed in 1..=3 {
        let models = fit_models(&dir, seed, &mut seen);
        trained.push(models);
        println!("seed {seed} fitted");
    }
    for (i, models) in trained.iter().enumerate() {
        replies(&dir, i as u64 + 1, models, &mut seen)
    }
    let questions = battery(dir.threads, seen, 991_021);
    let tasks: Vec<_> = questions
        .tasks
        .iter()
        .enumerate()
        .filter(|(_, t)| t.level == knotrail_zero::tactics::Level::Force)
        .collect();
    let mut log = assess::writer(
        &dir.out,
        "conditional",
        "seed method wins draws losses force gained lost",
    );
    let mut ledger = assess::writer(
        &dir.out,
        "continuations",
        "seed task mine theirs outcomes decision_counts",
    );
    for (i, models) in trained.iter().enumerate() {
        let seed = i + 1;
        let results = par::map(&tasks, dir.threads, |_, &(idx, t)| {
            let mut paths: Vec<(Vec<(State, u8)>, bool)> = vec![];
            let mut answers = vec![];
            for m in models {
                let mut result = None;
                for (line, win) in &paths {
                    let mut prev = None;
                    if line.iter().all(|&(s, mv)| {
                        let v = m.choose(prev, s);
                        prev = Some(s);
                        v == mv
                    }) {
                        result = Some((*win, line.len()));
                        break;
                    }
                }
                answers.push(result.unwrap_or_else(|| {
                    let mut line = vec![];
                    let mut prev = None;
                    let win = knotrail_zero::tactics::trace_force(
                        &C4,
                        &t.s,
                        32 * crate::direct::LIMIT,
                        idx,
                        |s| {
                            let v = m.choose(prev, *s);
                            prev = Some(*s);
                            line.push((*s, v));
                            v
                        },
                    )
                    .expect("unresolved");
                    let n = line.len();
                    paths.push((line, win));
                    (win, n)
                }))
            }
            answers
        });
        for ((idx, t), row) in tasks.iter().zip(&results) {
            let bits: String = row.iter().map(|p| if p.0 { '1' } else { '0' }).collect();
            let lens = row
                .iter()
                .map(|p| p.1.to_string())
                .collect::<Vec<_>>()
                .join(" ");
            writeln!(
                ledger,
                "{seed} {idx} {} {} {bits} {lens}",
                t.s.mine, t.s.theirs
            )
            .unwrap()
        }
        for (j, m) in models.iter().enumerate() {
            let [w, d, l] = games(&dir, m);
            let n = results.iter().filter(|x| x[j].0).count();
            let gain = results.iter().filter(|x| !x[0].0 && x[j].0).count();
            let lost = results.iter().filter(|x| x[0].0 && !x[j].0).count();
            writeln!(log, "{seed} {} {w} {d} {l} {n} {gain} {lost}", m.name).unwrap();
            log.flush().unwrap()
        }
        println!("seed {seed} assessed")
    }
}
fn replay_line(
    s: State,
    idx: usize,
    mut choose: impl FnMut(Option<State>, State) -> u8,
) -> (bool, Vec<(State, u8)>) {
    let mut prev = None;
    let mut line = vec![];
    let win = knotrail_zero::tactics::trace_force(&C4, &s, 32 * crate::direct::LIMIT, idx, |s| {
        let v = choose(prev, *s);
        prev = Some(*s);
        line.push((*s, v));
        v
    })
    .expect("unresolved");
    (win, line)
}
pub fn trace(args: &[String]) {
    let dir = dirs(args);
    let file = fs::read_to_string(format!("{}/continuations.txt", dir.out)).unwrap();
    let mut log = assess::writer(
        &dir.out,
        "ablations",
        "seed task base sequence outcomes_without_each_term",
    );
    let mut lines = assess::writer(
        &dir.out,
        "changed",
        "seed task version turn mine theirs move",
    );
    for seed in 1..=3 {
        let p = crate::args::load_policy(&format!("results/future/average-{seed}.policy"));
        let rules = fs::read_to_string(format!("{}/rules-{seed}.txt", dir.out)).unwrap();
        let rules = rules
            .lines()
            .filter(|l| l.starts_with("Sequence "))
            .map(|r| {
                let t: Vec<_> = r.split_whitespace().collect();
                Rule {
                    own: Some(t[1].parse().unwrap()),
                    response: Some(t[2].parse().unwrap()),
                    now: t[3].parse().unwrap(),
                    w: t[4].parse().unwrap(),
                }
            })
            .collect::<Vec<_>>();
        assert_eq!(rules.len(), KEEP);
        let model = Strategy {
            name: "Sequence".into(),
            compiled: p.compile(&C4),
            policy: p,
            rules,
        };
        let tasks = file
            .lines()
            .skip(1)
            .map(|l| l.split_whitespace().collect::<Vec<_>>())
            .filter(|r| r[0] == seed.to_string())
            .collect::<Vec<_>>();
        let result = par::map(&tasks, dir.threads, |_, r| {
            let s = State {
                mine: r[2].parse().unwrap(),
                theirs: r[3].parse().unwrap(),
            };
            let idx = r[1].parse().unwrap();
            let (win, full) = replay_line(s, idx, |a, b| model.choose(a, b));
            let base = r[4].as_bytes()[0] == b'1';
            assert_eq!(win, r[4].as_bytes()[4] == b'1');
            let mut paths = String::new();
            let mut add = |key: String, steps: &[(State, u8)]| {
                for (turn, (state, m)) in steps.iter().enumerate() {
                    paths.push_str(&format!(
                        "{seed} {idx} {key} {} {} {} {m}\n",
                        turn + 1,
                        state.mine,
                        state.theirs
                    ))
                }
            };
            if base != win {
                let (check, early) = replay_line(s, idx, |_, t| model.choose(None, t));
                assert_eq!(check, base);
                add("Base".into(), &early);
                add("Sequence".into(), &full)
            }
            let mut answers = String::new();
            for k in 0..KEEP {
                let mut previous = None;
                let same = full.iter().all(|&(state, m)| {
                    let v = model.without(previous, state, Some(k));
                    previous = Some(state);
                    m == v
                });
                let test = if same {
                    win
                } else {
                    let (test, trial) = replay_line(s, idx, |a, b| model.without(a, b, Some(k)));
                    if test != win {
                        add(format!("Without-{k}"), &trial)
                    }
                    test
                };
                answers.push(if test { '1' } else { '0' })
            }
            (idx, base, win, answers, paths)
        });
        for (idx, base, win, answers, paths) in result {
            writeln!(log, "{seed} {idx} {} {} {answers}", base as u8, win as u8).unwrap();
            write!(lines, "{paths}").unwrap()
        }
    }
}
pub(super) mod proof;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn recover_both_actions_without_access_to_future_moves() {
        let s = C4.play(&C4.start(), 4);
        let first = C4.play(&s, 2);
        let current = C4.play(&first, 2);
        let (a, m, b) = history(s, current);
        assert_eq!(m, first);
        assert_eq!((a, b), (C4.landing(&s, 2), C4.landing(&first, 2)));
    }
    #[test]
    fn conditional_logit_requires_the_observed_response() {
        let policy = Policy::from_text("move-term 0.0 1 -1,0,8\nmove-term 0.0 1 -1,0,4\n").unwrap();
        let correction = Rule {
            own: Some(0),
            response: Some(1),
            now: 0,
            w: -1.,
        };
        let m = Strategy {
            name: "fixture".into(),
            compiled: policy.compile(&C4),
            policy,
            rules: vec![correction],
        };
        let root = C4.start();
        let first = C4.play(&root, 2);
        let s = C4.play(&first, 2);
        assert_eq!(m.choose(Some(root), s), 2);
        assert_eq!(m.choose(None, s), 0);
        assert_eq!(m.without(Some(root), s, Some(0)), 0);
        assert_eq!(m.choose(Some(root), C4.play(&first, 3)), 0);
    }
}
