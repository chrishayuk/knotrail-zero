//! Equal rollout counts even after different decisions change the game.
//! Couple only the number of slots, never the decisions or outcomes.
use super::*;
const METHODS: [&str; 3] = ["random", "prior", "uncertain"];
#[derive(Clone)]
struct GameState {
    x: State,
    k: usize,
    opponent: Rng,
    outcome: Option<usize>,
}
impl GameState {
    fn step(&mut self, m: u8, own: bool) {
        self.x = C4.play(&self.x, m);
        if let Some(z) = C4.outcome(&self.x) {
            self.outcome = Some(if z == 0. { 1 } else { 2 * usize::from(own) })
        }
    }
    fn reply(&mut self) {
        if self.outcome.is_none() {
            let m = Player::rollout(100).choose(&C4, &self.x, &mut self.opponent);
            self.step(m, false)
        }
    }
}
struct Batch {
    games: Vec<GameState>,
    offers: Vec<(usize, Decision, u64)>,
    calls: usize,
    plies: usize,
    changes: usize,
    time: f64,
}
// All three schedules pay for the identical set of input features.
impl Batch {
    fn collect(&mut self, b: &Budget, key: u64, turn: usize, i: usize) {
        let start = cpu();
        self.offers.clear();
        let mut rng = Rng::of(key, 5500, turn as u64);
        for (j, game) in self.games.iter_mut().enumerate() {
            let tie = rng.draw();
            if game.outcome.is_some() {
                continue;
            }
            self.calls += 1;
            match b.offer(game.x, game.k) {
                Err((m, k)) => {
                    game.step(m, true);
                    game.k = k;
                }
                Ok(d) => self.offers.push((j, d, tie)),
            }
        }
        self.offers.sort_unstable_by(|a, z| {
            if i == 0 {
                return z.2.cmp(&a.2);
            }
            z.1.priority[i]
                .total_cmp(&a.1.priority[i])
                .then_with(|| z.2.cmp(&a.2))
        });
        self.time += cpu() - start
    }
    fn act(&mut self, b: &Budget, slots: usize) {
        let t = cpu();
        for (j, (index, r, _)) in self.offers.iter().enumerate() {
            let (m, k) = if j < slots {
                let (change, plies) = b.rollout(r);
                self.plies += plies;
                self.changes += usize::from(change);
                if change {
                    r.other
                } else {
                    r.best
                }
            } else {
                r.best
            };
            let state = &mut self.games[*index];
            state.step(m, true);
            state.k = k;
        }
        self.time += cpu() - t;
        for g in &mut self.games {
            g.reply()
        }
    }
}
fn starts_for(key: u64) -> Vec<GameState> {
    let mut games = vec![];
    for (j, moves) in knotrail_zero::arena::openings(&C4, 4)
        .into_iter()
        .enumerate()
    {
        let x = moves.into_iter().fold(C4.start(), |s, m| C4.play(&s, m));
        for i in 0..2 {
            let mut g = GameState {
                x,
                k: NONE,
                opponent: Rng::of(key, 2, (j * 2 + i) as u64),
                outcome: None,
            };
            if i == 1 {
                g.reply()
            }
            games.push(g)
        }
    }
    assert_eq!(games.len(), 4802);
    games
}
fn run_one(b: &Budget, key: u64, denom: usize, starts: &[GameState]) -> (Vec<String>, Vec<String>) {
    let mut batches = METHODS.map(|_| Batch {
        games: starts.to_vec(),
        offers: vec![],
        calls: 0,
        plies: 0,
        changes: 0,
        time: 0.,
    });
    let mut record = vec![];
    let mut paid = 0;
    for turn in 0..19 {
        for (i, batch) in batches.iter_mut().enumerate() {
            batch.collect(b, key, turn, i)
        }
        let opportunities = batches.each_ref().map(|v| v.offers.len());
        let slots = opportunities.into_iter().min().unwrap() / denom;
        paid += slots;
        let [r, p, u] = opportunities;
        record.push(format!("{denom} {turn} {r} {p} {u} {slots}"));
        for batch in &mut batches {
            batch.act(b, slots)
        }
        if batches
            .iter()
            .all(|a| a.games.iter().all(|g| g.outcome.is_some()))
        {
            break;
        }
    }
    let mut scores = vec![];
    for (name, batch) in METHODS.into_iter().zip(batches) {
        let mut result = [0; 3];
        for g in batch.games {
            result[g.outcome.unwrap()] += 1
        }
        let [l, d, w] = result;
        scores.push(format!(
            "{denom} {name} {w} {d} {l} {} {paid} {} {} {:.3}",
            batch.calls,
            batch.plies,
            batch.changes,
            batch.time * 1e6
        ))
    }
    (record, scores)
}
pub(in super::super) fn run(d: &Dirs, threads: usize, key: u64) {
    let starts = starts_for(key);
    let jobs: Vec<_> = ALL
        .into_iter()
        .flat_map(|s| [6, 3, 2].map(|n| (s, n)))
        .collect();
    let results = par::map(&jobs, threads, |_, &(s, n)| {
        run_one(&Budget::load(d, s), key, n, &starts)
    });
    let mut usage = log(
        d,
        &format!("slots-{key}"),
        "history denominator turn random prior uncertain paid_per_method",
    );
    let mut totals = log(
        d,
        &format!("budget-{key}"),
        "history denominator name wins draws losses calls paid simulated_plies switches cpu_us",
    );
    for ((s, _), (steps, scores)) in jobs.into_iter().zip(results) {
        for line in steps {
            writeln!(usage, "{s} {line}").unwrap()
        }
        for line in scores {
            writeln!(totals, "{s} {line}").unwrap()
        }
    }
}
