//! Separate pilot. Predict the incremental benefit of testing the direct
//! favourite with one rollout. No solver, gate data or evaluation labels.
use super::*;
use train::Fit;
struct Sample {
    best: (u8, usize),
    other: (u8, usize),
    inputs: Vec<usize>,
}
struct Pilot {
    rule: Rule,
    b: Bank,
    value: Fit,
    copy: Fit,
    threshold: f64,
}
impl Pilot {
    fn sample(&self, x: State, k: usize) -> Result<Sample, (u8, usize)> {
        let choices = self.b.choices(x);
        let old = self.b.old.select(&self.b.dict, &C4, &x);
        let best = self.rule.pick(&choices, old, k);
        if choices.len() < 2 {
            return Err(best);
        }
        let primary = choices.iter().find(|v| v.m == best.0).unwrap();
        let alternative = choices.iter().find(|v| v.m != best.0).unwrap();
        let other = self.rule.pick(std::slice::from_ref(alternative), old, k);
        let mut inputs = primary.features.clone();
        inputs.extend(alternative.features.iter().map(|i| i + self.b.width()));
        Ok(Sample {
            best,
            other,
            inputs,
        })
    }
    fn play(&self, x: State, action: (u8, usize), mut rng: Rng) -> f64 {
        let mut pos = C4.play(&x, action.0);
        let mut owners = [action.1, NONE];
        let mut j = 1;
        loop {
            if let Some(z) = C4.outcome(&pos) {
                return if z == 0. { 0.5 } else { f64::from(j == 1) };
            }
            let (m, next) = if j == 1 && rng.below(5) == 0 {
                let moves = C4.moves(&pos);
                (moves.m[rng.below(moves.n as usize)], NONE)
            } else {
                self.rule.act(&self.b, pos, owners[j])
            };
            pos = C4.play(&pos, m);
            owners[j] = next;
            j ^= 1;
        }
    }
    fn change(&self, x: State, k: usize, best: (u8, usize)) -> bool {
        self.play(x, best, Rng::of(1923001 + k as u64, x.mine, x.theirs)) == 0.
    }
    fn decide(&self, x: State, k: usize, id: &str) -> (u8, usize, bool) {
        let row = match self.sample(x, k) {
            Ok(row) => row,
            Err((m, j)) => return (m, j, false),
        };
        let run = match id {
            "one" => true,
            "gate" => self.value.score(&row.inputs) >= self.threshold,
            "half" => Rng::of(1923003 + k as u64, x.mine, x.theirs).below(2) == 0,
            _ => false,
        };
        let change = if id == "copy" {
            self.copy.score(&row.inputs) > 0.
        } else {
            run && self.change(x, k, row.best)
        };
        let (m, j) = if change { row.other } else { row.best };
        (m, j, run)
    }
}
fn fit(d: &Dirs, s: u64) -> Pilot {
    let b = bank(s);
    let rule = read_rule(d, s, 1000, "replay", &b);
    let (value, copy) = (Fit::new(2 * b.width()), Fit::new(2 * b.width()));
    let mut p = Pilot {
        rule,
        b,
        value,
        copy,
        threshold: 0.,
    };
    let mut boards = BufWriter::new(fs::File::create(format!("{}/pilot-{s}", d.work)).unwrap());
    let mut held = vec![];
    let mut seen = HashSet::new();
    for (i, mut x) in starts(&C4, Kind::Random, &[], 1200, 1923004 + s)
        .into_iter()
        .enumerate()
    {
        let mut owners = [NONE; 2];
        for step in 0..12 {
            let j = step % 2;
            let k = owners[j];
            let (m, next) = match p.sample(x, k) {
                Err(pair) => pair,
                Ok(row) => {
                    if seen.insert(canonical(x)) {
                        writeln!(boards, "{} {}", x.mine, x.theirs).unwrap();
                        if i < 1000 {
                            let change = p.change(x, k, row.best);
                            let rng = Rng::of(1923005, x.mine, x.theirs);
                            let delta = if change {
                                p.play(x, row.other, rng.clone()) - p.play(x, row.best, rng)
                            } else {
                                0.
                            };
                            p.value.update(&row.inputs, 0.5 + delta * 0.5);
                            p.copy.update(&row.inputs, f64::from(change));
                        } else {
                            held.push(p.value.score(&row.inputs))
                        }
                    }
                    row.best
                }
            };
            x = C4.play(&x, m);
            owners[j] = next;
            if C4.outcome(&x).is_some() {
                break;
            }
        }
    }
    held.sort_by(f64::total_cmp);
    p.threshold = held[held.len() / 2];
    for (name, fit) in [("gate", &p.value), ("copy", &p.copy)] {
        let rule = Rule {
            weights: fit.w.clone(),
            margin: p.threshold,
            carry: 0.,
        };
        fs::write(file(d, s, 1000, name), rule.text()).unwrap()
    }
    p
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let pilots = par::map(&ALL, threads, |_, &s| fit(d, s));
    let key = 1923010;
    let openings = shuffled_openings(&C4, 4, key);
    let mut out = log(
        d,
        "pilot",
        "seed method wins draws losses calls searched us",
    );
    for (s, p) in ALL.into_iter().zip(pilots) {
        for id in ["direct", "one", "half", "gate", "copy"] {
            let data = games(&openings[..160], threads, key, |x, k| p.decide(x, k, id));
            let sum = |j: usize| data.iter().map(|r| r.0[j]).sum::<usize>();
            writeln!(
                out,
                "{s} {id} {} {} {} {} {} {:.5}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                sum(6),
                1e6 * data.iter().map(|r| r.1).sum::<f64>() / sum(3) as f64
            )
            .unwrap();
            out.flush().unwrap()
        }
    }
}
