//! A shared self-play stream supplies all comparisons. Training never asks
//! whether ideal moves or unrestricted switching can force a win.
use super::super::train::Fit;
use super::*;
const SAMPLES: usize = 32;
const BUDGET: usize = 1024;
const SCALES: [f64; 3] = [0.5, 1.5, 4.0];
struct Estimate {
    online: Fit,
    model: Rule,
}
impl Estimate {
    fn new(n: usize) -> Self {
        Self {
            online: Fit::new(n),
            model: Rule {
                weights: vec![0.; n],
                margin: 0.,
                carry: 0.,
            },
        }
    }
    fn smooth(&mut self, g: u32) {
        let a = 1. / f64::from(g.min(50));
        for (w, &v) in self.model.weights.iter_mut().zip(&self.online.w) {
            *w += a * (v - *w)
        }
    }
}
// Does this fixed continuation win? One failed line refutes it, and
// unfinished attempts do not count as losses. The first move is forced.
fn attempt(
    x: State,
    action: (u8, usize),
    play: impl Fn(State, usize) -> (u8, usize),
    stats: &mut [usize; 10],
) -> Option<bool> {
    let mut budget = BUDGET;
    let outcome = prove(x, NONE, &mut budget, &|s, k| {
        if s == x {
            action
        } else {
            play(s, k)
        }
    });
    stats[7] += BUDGET - budget;
    outcome
}
fn union(outcomes: &[Option<bool>]) -> Option<bool> {
    if outcomes.contains(&Some(true)) {
        Some(true)
    } else if outcomes.contains(&None) {
        None
    } else {
        Some(false)
    }
}
fn game(x: State, m: u8, mut rng: Rng, stats: &mut [usize; 10]) -> bool {
    // Independent unrestricted play, with the same RNG stream across
    // proposals. No search scores or proposed moves are given to a model.
    let mut pos = C4.play(&x, m);
    let mut opponent = true;
    loop {
        if let Some(z) = C4.outcome(&pos) {
            return z != 0. && opponent;
        }
        let col = Player::rollout(64).choose(&C4, &pos, &mut rng);
        stats[8] += 1;
        pos = C4.play(&pos, col);
        opponent = !opponent;
    }
}
fn observe(a: &Agent, x: State, menu: &Menu, heads: &mut [Estimate; 5], stats: &mut [usize; 10]) {
    for c in &menu.options {
        let g = game(x, c.action.0, Rng::of(221910, x.mine, x.theirs), stats);
        let e = attempt(x, c.action, |s, j| a.entry.act(&a.b, s, j), stats);
        let mut w = [e; 6];
        for (i, verdict) in w.iter_mut().enumerate().take(5) {
            *verdict = attempt(x, c.action, |s, _| (a.b.dict.choose(&C4, &s, i), i), stats)
        }
        let p = union(&w);
        stats[1] += 1;
        stats[2] += usize::from(g);
        stats[3] += usize::from(p == Some(true));
        stats[4] += usize::from(e == Some(true));
        stats[5] += usize::from(p.is_none());
        stats[6] += usize::from(e.is_none());
        // Conditional risk on the subset won by the unrestricted player.
        // Failure here concerns six tried continuations, not the oracle.
        let gap = if g { p.map(|v| !v) } else { None };
        for (i, t) in [Some(g), p, e, gap, e].into_iter().enumerate() {
            if let Some(win) = t {
                heads[i].online.update(
                    c.inputs(if i == 4 { SIMPLE } else { FULL_ROW }),
                    f64::from(win),
                );
            }
        }
    }
}
struct Gate {
    panel: Vec<(State, bool)>,
    cache: RefCell<HashMap<(State, usize), Menu>>,
}
impl Gate {
    fn new(a: &Agent, s: u64) -> Self {
        let (panel, _) = learn::panel(&a.b, s);
        let panel = panel
            .into_iter()
            .map(|(x, _)| {
                let kept = prove(x, NONE, &mut 5_000_000, &|r, j| a.entry.act(&a.b, r, j)).unwrap();
                (x, kept)
            })
            .collect();
        Self {
            panel,
            cache: RefCell::new(HashMap::new()),
        }
    }
    fn qualify(&self, a: &Agent, model: &Rule) -> (usize, usize) {
        let mut success = (0, 0);
        for &(root, old) in &self.panel {
            if prove(root, NONE, &mut 8192, &|s, k| {
                self.cache
                    .borrow_mut()
                    .entry((s, k))
                    .or_insert_with(|| a.menu(s, k))
                    .select(model)
            }) == Some(true)
            {
                success.0 += 1;
                success.1 += usize::from(old)
            }
        }
        success
    }
}
fn one(d: &Dirs, s: u64, blocked: &HashSet<State>, steps: u32) {
    let a = Agent::new(s);
    let gate = Gate::new(&a, s);
    let n = gate.panel.iter().filter(|r| r.1).count();
    let mut best = [(n, n); 4];
    let mut selected = ROUTES.map(|_| Rule::base());
    let mut heads = HEADS.map(|name| Estimate::new(a.width(name)));
    let mut used = HashSet::new();
    let mut ledger=log(d,&format!("learn-{s}"),"step plies proposals game portfolio execution unknown_portfolio unknown_execution proof_nodes search_moves games");
    let mut trials = log(
        d,
        &format!("gate-{s}"),
        "step method protected total retained scale",
    );
    for g in 1..=steps {
        let mut stats = [0; 10];
        let mut rng = Rng::of(221911, s, g.into());
        let mut remaining = SAMPLES;
        for mut x in starts(&C4, Kind::Random, &[], 128, rng.draw()) {
            stats[9] += 1;
            let mut owners = [NONE; 2];
            for j in (0..42).map(|i| i % 2) {
                let menu = a.menu(x, owners[j]);
                let mut action = menu.select(&selected[2]);
                if menu.options.len() > 1
                    && !blocked.contains(&canonical(x))
                    && used.insert(canonical(x))
                {
                    observe(&a, x, &menu, &mut heads, &mut stats);
                    remaining -= 1;
                    if rng.below(5) == 0 {
                        action = menu.options[rng.below(menu.options.len())].action
                    }
                }
                owners[j] = action.1;
                x = C4.play(&x, action.0);
                stats[0] += 1;
                if remaining == 0 || C4.outcome(&x).is_some() {
                    break;
                }
            }
            if remaining == 0 {
                break;
            }
        }
        assert_eq!(remaining, 0);
        for head in &mut heads {
            head.smooth(g)
        }
        writeln!(ledger, "{g} {}", stats.map(|v| v.to_string()).join(" ")).unwrap();
        if g % 50 == 0 {
            for (i, id) in ROUTES.iter().enumerate() {
                let h = HEADS.iter().position(|v| v == id).unwrap();
                for scale in SCALES {
                    let mut candidate = heads[h].model.clone();
                    candidate.margin = scale;
                    let score = gate.qualify(&a, &candidate);
                    if score.1 * 100 >= 95 * n && score > best[i] {
                        best[i] = score;
                        selected[i] = candidate
                    }
                }
                writeln!(
                    trials,
                    "{g} {id} {n} {} {} {}",
                    best[i].0, best[i].1, selected[i].margin
                )
                .unwrap()
            }
            ledger.flush().unwrap();
            trials.flush().unwrap();
            println!("history {s} step {g} gate {n} -> {:?}", best);
        }
        if CHECKPOINTS.contains(&g) || g == steps {
            for (id, h) in HEADS.into_iter().zip(&heads) {
                fs::write(file(d, s, g, id), h.model.text()).unwrap();
            }
            for (id, r) in ROUTES.into_iter().zip(&selected) {
                fs::write(file(d, s, g, &format!("{id}-route")), r.text()).unwrap();
            }
        }
    }
    let mut xs: Vec<_> = used.into_iter().collect();
    xs.sort_unstable();
    let mut f = BufWriter::new(fs::File::create(format!("{}/fit-{s}", d.work)).unwrap());
    for x in xs {
        writeln!(f, "{} {}", x.mine, x.theirs).unwrap()
    }
    for id in ROUTES {
        assert!(!a.load(d, s, steps, id, false).weights.is_empty());
        a.load(d, s, steps, id, true);
    }
}
pub(super) fn run(d: &Dirs, threads: usize, steps: u32) {
    fs::create_dir(format!("{}/rules", d.out)).unwrap();
    let mask = blocked(d);
    par::map(&ALL, threads, |_, &s| one(d, s, &mask, steps));
}
#[test]
fn incomplete_attempts_do_not_teach_a_loss() {
    assert_eq!(union(&[Some(false), None]), None);
    assert_eq!(union(&[Some(true), None]), Some(true));
    assert_eq!(union(&[Some(false); 6]), Some(false));
}
