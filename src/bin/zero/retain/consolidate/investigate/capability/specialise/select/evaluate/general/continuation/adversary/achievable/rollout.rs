//! CAPABILITY-006. Compare one rollout on exactly half of a common batch,
//! then play whole games with thresholds fixed without any match outcome.
use super::*;
const ROWS: usize = 8192;
const PRIORITIES: [&str; 5] = ["random", "prior", "uncertain", "risk", "alternative"];
struct Decision {
    x: State,
    k: usize,
    best: (u8, usize),
    other: (u8, usize),
    priority: [f64; 5],
}
struct Budget {
    a: Agent,
    execution: Rule,
    gap: Rule,
    prior: Rule,
}
impl Budget {
    fn load(d: &Dirs, s: u64) -> Self {
        let a = Agent::new(s);
        let path = file(&previous_study(), s, 1000, "gate");
        let prior = Rule::parse(&fs::read_to_string(path).unwrap(), 2 * a.b.width()).unwrap();
        Self {
            execution: a.load(d, s, 1000, "execution", false),
            gap: a.load(d, s, 1000, "gap", false),
            prior,
            a,
        }
    }
    fn offer(&self, x: State, k: usize) -> Result<Decision, (u8, usize)> {
        let menu = self.a.menu(x, k);
        let main = &menu.options[menu.best];
        let Some(alt) = menu.options.iter().find(|o| o.action.0 != main.action.0) else {
            return Err(main.action);
        };
        // Restore exactly the mask and templates used by the prior pilot.
        let score = |c: &Offer, start: usize| {
            let w = &self.prior.weights[start..];
            let mut q = w[c.row[1]];
            for &j in &c.row[c.common..] {
                q += w[j - BINS]
            }
            q
        };
        let p = main.probability(&self.execution.weights);
        Ok(Decision {
            x,
            k,
            best: main.action,
            other: alt.action,
            priority: [
                Rng::of(232100 + k as u64, x.mine, x.theirs).unit(),
                score(main, 0) + score(alt, self.a.b.width()),
                -(p - 0.5).abs(),
                main.probability(&self.gap.weights),
                alt.probability(&self.execution.weights) - p,
            ],
        })
    }
    fn change(&self, r: &Decision) -> bool {
        self.rollout(r).0
    }
    fn rollout(&self, r: &Decision) -> (bool, usize) {
        let mut t = C4.play(&r.x, r.best.0);
        let mut owners = [r.best.1, NONE];
        let mut j = 1;
        let mut rng = Rng::of(1923001 + r.k as u64, r.x.mine, r.x.theirs);
        loop {
            if let Some(z) = C4.outcome(&t) {
                return (z != 0. && j == 0, (C4.ply(&t) - C4.ply(&r.x)) as usize);
            }
            let (m, k) = if j == 1 && rng.below(5) == 0 {
                let moves = C4.moves(&t);
                (moves.m[rng.below(moves.n as usize)], NONE)
            } else {
                self.a.entry.act(&self.a.b, t, owners[j])
            };
            owners[j] = k;
            t = C4.play(&t, m);
            j ^= 1;
        }
    }
    // Opponent always moves next. The test rollout has a different RNG
    // from the real MCTS opponent in this held-out paired comparison.
    fn finish(&self, r: &Decision, action: (u8, usize), mut rng: Rng) -> usize {
        let mut t = C4.play(&r.x, action.0);
        let mut k = action.1;
        let mut enemy = true;
        loop {
            if let Some(z) = C4.outcome(&t) {
                return if z == 0. { 1 } else { 2 * usize::from(enemy) };
            }
            let m = if enemy {
                Player::rollout(100).choose(&C4, &t, &mut rng)
            } else {
                let (m, j) = self.a.entry.act(&self.a.b, t, k);
                k = j;
                m
            };
            t = C4.play(&t, m);
            enemy = !enemy;
        }
    }
}
fn allocation(d: &Dirs, s: u64, mask: &HashSet<State>) {
    let b = Budget::load(d, s);
    let mut used = HashSet::new();
    let mut rows = vec![];
    let mut roots = BufWriter::new(fs::File::create(format!("{}/allocation-{s}", d.work)).unwrap());
    for x in starts(&C4, Kind::Random, &[], 150_000, 232101 + s) {
        let id = canonical(x);
        if !mask.contains(&id) && used.insert(id) {
            if let Ok(r) = b.offer(x, NONE) {
                writeln!(roots, "{} {}", x.mine, x.theirs).unwrap();
                rows.push(r);
                if rows.len() == ROWS {
                    break;
                }
            }
        }
    }
    assert_eq!(rows.len(), ROWS);
    let mut flags = vec![[false; 5]; ROWS];
    let mut thresholds = log(d, &format!("threshold-{s}"), "priority median");
    for (i, name) in PRIORITIES.iter().enumerate() {
        let mut ids: Vec<_> = (0..ROWS).collect();
        ids.sort_by(|&j, &k| rows[k].priority[i].total_cmp(&rows[j].priority[i]));
        for &j in &ids[..ROWS / 2] {
            flags[j][i] = true
        }
        writeln!(thresholds, "{name} {}", rows[ids[ROWS / 2 - 1]].priority[i]).unwrap()
    }
    let mut hist = std::collections::BTreeMap::new();
    for (r, mask) in rows.iter().zip(flags) {
        let rng = Rng::of(232102 + s, r.x.mine, r.x.theirs);
        let base = b.finish(r, r.best, rng.clone());
        let switch = b.change(r);
        let guided = if switch {
            b.finish(r, r.other, rng)
        } else {
            base
        };
        let code = mask
            .iter()
            .enumerate()
            .fold(0, |bits, (i, &v)| bits | (usize::from(v) << i));
        *hist
            .entry((base, guided, usize::from(switch), code))
            .or_insert(0usize) += 1;
    }
    let mut out = log(
        d,
        &format!("allocation-{s}"),
        "direct_points_twice guided_points_twice switched allocation_mask count",
    );
    for ((p, q, changed, code), n) in hist {
        writeln!(out, "{p} {q} {changed} {code} {n}").unwrap()
    }
}
pub(super) fn calibrate(d: &Dirs, threads: usize) {
    let mut mask = blocked(d);
    for s in ALL {
        for name in ["fit", "sixth"] {
            mask.extend(old_boards(&format!("{}/{name}-{s}", d.work)))
        }
    }
    par::map(&ALL, threads, |_, &s| allocation(d, s, &mask));
}

fn thresholds(d: &Dirs, s: u64) -> Vec<f64> {
    let text = fs::read_to_string(format!("{}/threshold-{s}.txt", d.out)).unwrap();
    let mut values = vec![];
    for (i, line) in text.lines().skip(1).enumerate() {
        let (id, v) = line.split_once(' ').unwrap();
        assert_eq!(id, PRIORITIES[i]);
        values.push(v.parse().unwrap());
    }
    assert_eq!(values.len(), PRIORITIES.len());
    values
}
pub(super) fn matches(d: &Dirs, threads: usize, key: u64) {
    let lines = knotrail_zero::arena::openings(&C4, 4);
    assert_eq!(lines.len(), 2401);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "seed method wins draws losses calls rollouts cpu_us",
    );
    let mut paired = log(
        d,
        &format!("paired-{key}"),
        "seed method points_twice_by_opening",
    );
    for s in ALL {
        let b = Budget::load(d, s);
        let cutoff = thresholds(d, s);
        let routes = ROUTES.map(|id| b.a.load(d, s, 1000, id, true));
        let mut raw = b.execution.clone();
        raw.margin = 4.;
        for id in ["entry", "unprotected"]
            .into_iter()
            .chain(ROUTES)
            .chain(PRIORITIES)
            .chain(["all"])
        {
            let route = ROUTES.iter().position(|&v| v == id);
            let priority = PRIORITIES.iter().position(|&v| v == id);
            let data = games(&lines, threads, key, |x, k| {
                let (m, j) = if id == "entry" {
                    b.a.entry.act(&b.a.b, x, k)
                } else if id == "unprotected" {
                    b.a.act(&raw, x, k)
                } else if let Some(i) = route {
                    b.a.act(&routes[i], x, k)
                } else {
                    let r = match b.offer(x, k) {
                        Ok(r) => r,
                        Err((m, j)) => return (m, j, false),
                    };
                    let pay = priority.is_none_or(|i| r.priority[i] >= cutoff[i]);
                    let (m, j) = if pay && b.change(&r) { r.other } else { r.best };
                    return (m, j, pay);
                };
                (m, j, false)
            });
            let sum = |i: usize| data.iter().map(|r| r.0[i]).sum::<usize>();
            writeln!(
                out,
                "{s} {id} {} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6),
                data.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap();
            let scores: String = data
                .iter()
                .map(|(r, _)| char::from(b'0' + (r[0] * 2 + r[1]) as u8))
                .collect();
            writeln!(paired, "{s} {id} {scores}").unwrap();
            out.flush().unwrap();
            paired.flush().unwrap();
        }
        println!("{key} history {s} complete");
    }
}

pub(super) mod budget;
