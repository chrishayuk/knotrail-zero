use super::*;
const PLIES: usize = 128;
const PROBES: usize = 384;
type Start = (State, usize);
struct Example {
    x: State,
    k: usize,
    choices: Vec<Choice>,
    chosen: usize,
    y: f64,
}
// Only completed self-play contributes outcomes. Store the winner's
// intermediate positions without actions, controller state or labels.
fn experience(
    a: &Suite,
    model: &Learned,
    arm: &str,
    g: usize,
    pool: &mut VecDeque<Vec<State>>,
    rng: &mut Rng,
) -> (Vec<Example>, usize, usize) {
    let mut samples = vec![];
    let (mut remaining, mut restarts, mut distance) = (PLIES, 0, 0);
    let random = starts(&C4, Kind::Random, &[], PLIES, rng.draw());
    for initial in random {
        let mut x = initial;
        let mut mem = [NONE; 2];
        if arm != "random" && !pool.is_empty() && remaining <= PLIES / 2 {
            let path = &pool[rng.below(pool.len())];
            let depth = if arm == "reverse" {
                1 + (path.len() - 1) * (g - 1) / 999
            } else {
                1 + rng.below(path.len())
            };
            x = path[path.len() - depth];
            restarts += 1;
            distance += depth;
        }
        let mut path = vec![];
        let mut trace = vec![];
        loop {
            let side = path.len() % 2;
            let k = mem[side];
            let choices = a.bank.choices(x);
            let old = a.bank.old.select(&a.bank.dict, &C4, &x);
            let (m, _) = model.pick(&a.rules[4], &choices, old, k, FULL);
            let chosen = if rng.below(5) == 0 {
                rng.below(choices.len())
            } else {
                choices.iter().position(|c| c.m == m).unwrap()
            };
            let mv = choices[chosen].m;
            mem[side] = model.next(&choices[chosen], k, old, FULL);
            if choices.len() > 1 {
                trace.push((
                    side,
                    Example {
                        x,
                        k,
                        choices,
                        chosen,
                        y: 0.,
                    },
                ))
            }
            path.push(x);
            x = C4.play(&x, mv);
            remaining -= 1;
            if let Some(z) = C4.outcome(&x) {
                for (p, mut ex) in trace {
                    ex.y = if z == 0. { 0.5 } else { f64::from(p == side) };
                    samples.push(ex)
                }
                if z < 0. {
                    let trail: Vec<_> = path.into_iter().skip(side).step_by(2).skip(1).collect();
                    if trail.len() > 1 {
                        if pool.len() == 512 {
                            pool.pop_front();
                        }
                        pool.push_back(trail)
                    }
                }
                break;
            }
            if remaining == 0 {
                break;
            }
        }
        if remaining == 0 {
            break;
        }
    }
    assert_eq!(remaining, 0);
    (samples, restarts, distance)
}
// One random legal defence, then both sides use the current selector.
// On fixed probes only the proposing side commits to expert j.
fn rollout(
    a: &Suite,
    l: &Learned,
    initial: Start,
    m: u8,
    j: usize,
    left: &mut usize,
    rng: &mut Rng,
) -> Option<bool> {
    let (mut x, mut owner) = initial;
    let mut opponent = NONE;
    let mut action = m;
    let mut first = true;
    loop {
        *left = left.checked_sub(1)?;
        x = C4.play(&x, action);
        if let Some(z) = C4.outcome(&x) {
            return Some(z < 0.);
        }
        *left = left.checked_sub(1)?;
        let reply = if first {
            let moves = C4.moves(&x);
            first = false;
            moves.m[rng.below(moves.n as usize)]
        } else {
            let (r, k) = l.act(a, x, opponent, FULL);
            opponent = k;
            r
        };
        x = C4.play(&x, reply);
        if C4.outcome(&x).is_some() {
            return Some(false);
        }
        if *left == 0 {
            return None;
        }
        if j == NONE {
            (action, owner) = l.act(a, x, owner, FULL)
        } else {
            action = a.bank.dict.choose(&C4, &x, j)
        }
    }
}
struct Protection {
    roots: Vec<(State, bool)>,
    cache: RefCell<HashMap<State, (Vec<Choice>, usize)>>,
}
impl Protection {
    fn score(&self, a: &Suite, l: &Learned) -> (usize, usize) {
        let mut wins = 0;
        let mut retained = 0;
        for &(x, yes) in &self.roots {
            if prove(x, NONE, &mut 8192, &|s, k| {
                let mut cache = self.cache.borrow_mut();
                let (choices, old) = cache.entry(s).or_insert_with(|| {
                    (a.bank.choices(s), a.bank.old.select(&a.bank.dict, &C4, &s))
                });
                l.pick(&a.rules[4], choices, *old, k, FULL)
            }) == Some(true)
            {
                wins += 1;
                retained += usize::from(yes)
            }
        }
        (wins, retained)
    }
}
pub(super) fn train(d: &Dirs, seed: u64, arm: &str) {
    let a = Suite::new(&previous(), seed);
    let b = &a.bank;
    let (panel, blocked) = learn::panel(b, seed);
    let roots: Vec<_> = panel
        .iter()
        .map(|&(x, _)| {
            (
                x,
                prove(x, NONE, &mut 5_000_000, &|s, k| a.play(4, s, k)).unwrap(),
            )
        })
        .collect();
    let protected = roots.iter().filter(|x| x.1).count();
    let gate = Protection {
        roots,
        cache: RefCell::new(HashMap::new()),
    };
    let mut pool = VecDeque::new();
    let mut fit = Learned::new(b.width());
    let mut active = fit.clone();
    let mut best = (protected, protected);
    let mut rev = 0;
    let mut history=log(d,&format!("train-{arm}-{seed}"),"g restarts distance examples probe_plies completions fixed v_error c_error protected kept total revision gain");
    let mut boards = BufWriter::new(fs::File::create(format!("{}/{arm}-{seed}", d.work)).unwrap());
    for g in 1..=1000 {
        let mut rng = Rng::of(1830001, seed, g as u64);
        let (mut rows, n, dist) = experience(&a, &active, arm, g, &mut pool, &mut rng);
        rows.retain(|ex| !blocked.contains(&canonical(ex.x)));
        let mut ve = 0.;
        for ex in &rows {
            writeln!(boards, "{} {}", ex.x.mine, ex.x.theirs).unwrap();
            ve += fit.heads[0].update(&ex.choices[ex.chosen], b.width(), plan(ex.k), ex.y);
        }
        let (mut left, mut c, mut f, mut ce) = (PROBES, 0, 0, 0.);
        while left > 0 && !rows.is_empty() {
            let ex = &rows[rng.below(rows.len())];
            let choice = &ex.choices[rng.below(ex.choices.len())];
            let old = b.old.select(&b.dict, &C4, &ex.x);
            let next = active.next(choice, ex.k, old, FULL);
            let j = if rng.below(2) == 0 {
                NONE
            } else {
                rng.below(5)
            };
            if let Some(ok) = rollout(&a, &active, (ex.x, next), choice.m, j, &mut left, &mut rng) {
                if j == NONE {
                    ce += fit.heads[1].update(choice, b.width(), plan(ex.k), f64::from(ok));
                    c += 1
                } else {
                    fit.heads[2 + j].update(choice, b.width(), NONE, f64::from(ok));
                    f += 1
                }
            }
        }
        assert_eq!(left, 0);
        if g % 50 == 0 {
            for gain in [0.25, 0.75, 1.5] {
                fit.gain = gain;
                let trial = gate.score(&a, &fit);
                if trial.1 * 100 >= protected * 95 && trial > best {
                    best = trial;
                    active = fit.clone();
                    rev = g;
                }
            }
            if g % 250 == 0 {
                active.save(&path(d, arm, seed, g))
            }
        }
        writeln!(
            history,
            "{g} {n} {dist} {} {} {c} {f} {ve:.6} {ce:.6} {protected} {} {} {rev} {}",
            rows.len(),
            PROBES - left,
            best.1,
            best.0,
            active.gain
        )
        .unwrap();
    }
}
