//! CAPABILITY. Train from play, then compare estimates with three distinct
//! references in a separate process. The training mask contains no labels.
use super::*;
fn previous_study() -> Dirs {
    Dirs {
        work: "work/adversary".into(),
        out: "results/adversary".into(),
    }
}
fn prepare(d: &Dirs, threads: usize) {
    // Reconstruct the exact draw order before extending the exclusions.
    let mut seen = exclusion();
    let p = previous_study();
    for i in 0..2 {
        let n = seen.len();
        seen.extend(old_boards(&format!("{}/prior-{i}", p.work)));
        assert_eq!(seen.len(), n + 600)
    }
    for s in ALL {
        for name in METHODS.into_iter().chain(["pilot"]) {
            seen.extend(old_boards(&format!("{}/{name}-{s}", p.work)))
        }
    }
    let keys = fs::read_to_string(format!("{}/streams.txt", p.out)).unwrap();
    assert_eq!(keys.split_whitespace().count(), 2);
    for key in keys.split_whitespace() {
        draw(&mut seen, key.parse().unwrap(), threads);
        println!("spent panel excluded, {} positions", seen.len());
    }
    for s in ALL {
        for id in ["calibration", "holdout"] {
            seen.extend(old_boards(&format!("work/early-exit/{id}-{s}")))
        }
    }
    let mut sorted: Vec<_> = seen.into_iter().collect();
    sorted.sort_unstable();
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in &sorted {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap();
    }
    f.flush().unwrap();
    println!("{} unique canonical positions blocked", sorted.len())
}

pub(super) fn run(threads: usize, action: &str, args: &[String]) {
    let d = Dirs {
        work: arg(args, "scratch", String::from("work/achievable")),
        out: arg(args, "results", String::from("results/achievable")),
    };
    fs::create_dir_all(&d.work).unwrap();
    fs::create_dir_all(&d.out).unwrap();
    match action {
        a if a.starts_with("acc-") => {
            realise::handoff::replica::accumulate::run(&d, threads, &a[4..], args)
        }
        "replica-sealed" => realise::handoff::replica::sealed(&d, threads),
        "replica-play" => realise::handoff::replica::play(&d, threads, arg(args, "key", 235010u64)),
        "replica-past" => realise::handoff::replica::past(&d, threads),
        "replica-fit" => realise::handoff::replica::fit(&d, threads),
        "prepare" => prepare(&d, threads),
        "past" => realise::past(&d, threads),
        "handoff-past" => realise::handoff::past(&d, threads),
        "handoff-play" => realise::handoff::play(&d, threads, arg(args, "key", 234010u64)),
        "handoff-sealed" => realise::handoff::sealed(&d, threads),
        "handoff-fit" => realise::handoff::fit(&d, threads),
        "extension-sealed" => realise::sealed(&d, threads),
        "extension-play" => realise::play(&d, threads, arg(args, "key", 233010u64)),
        "extension-fit" => realise::fit(&d, threads),
        "sealed" => exam::run(&d, threads),
        "matches" => rollout::matches(&d, threads, arg(args, "key", 232201u64)),
        "allocate" => rollout::calibrate(&d, threads),
        "budget" => rollout::budget::run(&d, threads, arg(args, "key", 232301u64)),
        "sixth" => extension::run(&d, threads),
        "fit" => fit::run(&d, threads, arg(args, "steps", 1000)),
        _ => panic!("unknown CAPABILITY stage"),
    }
}

mod exam;
mod extension;
mod fit;
mod metrics;
mod realise;
mod rollout;

fn blocked(d: &Dirs) -> HashSet<State> {
    let data = fs::read(format!("{}/mask", d.work)).unwrap();
    assert!(!data.is_empty() && data.len().is_multiple_of(16));
    data.as_chunks::<16>()
        .0
        .iter()
        .map(|row| State {
            mine: u64::from_le_bytes(row[..8].try_into().unwrap()),
            theirs: u64::from_le_bytes(row[8..].try_into().unwrap()),
        })
        .collect()
}
const HEADS: [&str; 5] = ["game", "portfolio", "execution", "gap", "simple"];
const ROUTES: [&str; 4] = ["game", "portfolio", "execution", "simple"];
const CHECKPOINTS: [u32; 4] = [250, 500, 750, 1000];
const BINS: usize = 256;
const SIMPLE: usize = 0;
const FULL_ROW: usize = 1;
struct Offer {
    action: (u8, usize),
    prior: f64,
    row: Vec<usize>,
    common: usize,
}
impl Offer {
    fn inputs(&self, kind: usize) -> &[usize] {
        if kind == SIMPLE {
            &self.row[..self.common]
        } else {
            &self.row
        }
    }
    fn total(&self, w: &[f64]) -> f64 {
        self.inputs(usize::from(w.len() != BINS))
            .iter()
            .map(|&j| w[j])
            .sum()
    }
    fn probability(&self, w: &[f64]) -> f64 {
        1. / (1. + (-self.total(w)).exp())
    }
}
struct Menu {
    options: Vec<Offer>,
    best: usize,
}
impl Menu {
    fn new(b: &Bank, rule: &Rule, x: State, last: usize) -> Self {
        let choices = b.choices(x);
        let old = b.old.select(&b.dict, &C4, &x);
        let chosen = rule.pick(&choices, old, last);
        let best = choices.iter().position(|c| c.m == chosen.0).unwrap();
        let score = |c: &Choice| {
            c.score(&rule.weights)
                + if c.supporters & (1 << old) != 0 {
                    rule.margin
                } else {
                    0.
                }
                + if c.supporters & (1 << last) != 0 {
                    rule.carry
                } else {
                    0.
                }
        };
        let high = score(&choices[best]);
        let phase = C4.ply(&x) as usize / 6;
        let n = choices.len();
        let options = choices
            .into_iter()
            .enumerate()
            .map(|(i, c)| {
                let prior = score(&c);
                let action = rule.pick(std::slice::from_ref(&c), old, last);
                let mask = c.supporters;
                let bucket = ((high - prior) * 4.).min(20.) as usize;
                // The small control sees vote, margin, clock and owner only.
                let mut row = vec![
                    0,
                    mask,
                    32 + phase,
                    40 + n,
                    48 + old,
                    54 + last,
                    60 + action.1,
                    66 + usize::from(i == best),
                    68 + bucket,
                    90 + mask.count_ones() as usize,
                ];
                let common = row.len();
                // All other inputs come from the frozen computations. At
                // consensus there is no choice. Only disagreements are fitted.
                row.extend(c.features.iter().skip(1).map(|j| BINS + j));
                Offer {
                    action,
                    prior,
                    row,
                    common,
                }
            })
            .collect();
        Self { options, best }
    }
    fn select(&self, r: &Rule) -> (u8, usize) {
        if self.options.len() == 1 || r.weights.is_empty() {
            return self.options[self.best].action;
        }
        let value = |i: usize| {
            let c = &self.options[i];
            c.prior + r.margin * c.probability(&r.weights)
        };
        let mut best = self.best;
        let mut high = value(best);
        for i in 0..self.options.len() {
            if i != self.best {
                let v = value(i);
                if v > high {
                    best = i;
                    high = v
                }
            }
        }
        self.options[best].action
    }
}
struct Agent {
    b: Bank,
    entry: Rule,
}
impl Agent {
    fn new(s: u64) -> Self {
        let b = bank(s);
        let entry = read_rule(&previous_study(), s, 1000, "uniform", &b);
        Self { b, entry }
    }
    fn menu(&self, x: State, k: usize) -> Menu {
        Menu::new(&self.b, &self.entry, x, k)
    }
    fn act(&self, r: &Rule, x: State, k: usize) -> (u8, usize) {
        if r.weights.is_empty() {
            self.entry.act(&self.b, x, k)
        } else {
            self.menu(x, k).select(r)
        }
    }
    fn width(&self, id: &str) -> usize {
        if id == "simple" {
            BINS
        } else {
            BINS + self.b.width()
        }
    }
    fn load(&self, d: &Dirs, s: u64, g: u32, id: &str, route: bool) -> Rule {
        let name = if route {
            format!("{id}-route")
        } else {
            id.to_string()
        };
        let v = fs::read_to_string(file(d, s, g, &name)).unwrap();
        let r = Rule::parse(&v, self.width(id)).unwrap();
        assert!(route || !r.weights.is_empty());
        r
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn empty_correction_follows_one_pass_including_control() {
        for s in ALL {
            let a = Agent::new(s);
            let saved = a.b.ps.clone();
            for x in starts(&C4, Kind::Random, &[], 100, 202601 + s) {
                for k in 0..=NONE {
                    let menu = a.menu(x, k);
                    let pair = a.entry.act(&a.b, x, k);
                    assert_eq!(menu.select(&Rule::base()), pair);
                    assert_eq!(menu.options[menu.best].action, pair);
                    for c in &menu.options {
                        assert!(c.row.iter().all(|&j| j < a.width("execution")));
                        assert!(c.inputs(SIMPLE).iter().all(|&j| j < BINS));
                        let (m, i) = c.action;
                        assert_eq!(a.b.dict.choose(&C4, &x, i), m)
                    }
                }
            }
            assert!(saved == a.b.ps)
        }
    }
}
