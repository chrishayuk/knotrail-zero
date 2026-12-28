//! GENERALISE. Conditional early exit and one small imitation policy.
//! Only self-play labels enter either fit.
mod continuation;
mod early;
mod panels;
use super::*;
use knotrail_zero::{
    policy::CompiledPolicy,
    starts::{starts, Kind},
};

fn rank(x: State, score: impl Fn(u8) -> f64) -> (u8, f64) {
    let (mut best, mut next, mut chosen) = (f64::NEG_INFINITY, f64::NEG_INFINITY, 0);
    for &m in C4.moves(&x).as_slice() {
        let v = score(m);
        if v > best {
            next = best;
            best = v;
            chosen = m
        } else if v > next {
            next = v
        }
    }
    (chosen, best - next)
}
fn fast(p: &CompiledPolicy, x: State) -> (u8, f64) {
    rank(x, |m| p.raw(&x, C4.landing(&x, m)))
}
fn student_path(d: &Dirs, s: u64) -> String {
    format!("{}/rules/{s}-small.policy", d.out)
}
fn threshold_path(d: &Dirs, s: u64) -> String {
    format!("{}/rules/{s}-threshold.txt", d.out)
}
// Widest coverage meeting a 99% agreement constraint in a separate
// calibration sample. Never split a group of tied margins.
fn calibrate(rows: &mut [(f64, bool)]) -> (f64, usize, usize) {
    rows.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut result = (f64::MAX, 0, 0);
    let mut errors = 0;
    for (i, &(gap, ok)) in rows.iter().enumerate() {
        errors += usize::from(!ok);
        if errors * 100 <= i + 1 && (i + 1 == rows.len() || rows[i + 1].0 < gap) {
            result = (gap, i + 1, errors);
        }
    }
    result
}
fn fit(d: &Dirs, seed: u64) {
    let b = bank(seed);
    let teacher = read_rule(d, seed, 1000, "guard", &b);
    let mut ledger = log(
        d,
        &format!("fit-{seed}"),
        "training calibration skipped errors threshold bank_bytes student_bytes terms",
    );
    let mut boards = BufWriter::new(fs::File::create(format!("{}/fit-{seed}", d.work)).unwrap());
    let mut seen = HashSet::new();
    let mut samples = vec![];
    let mut calibration = vec![];
    let plain: Vec<_> = b.ps.iter().map(|p| p.compile(&C4)).collect();
    let mut rng = Rng::of(1711000, seed, 1);
    for (i, mut x) in starts(&C4, Kind::Random, &[], 6000, rng.draw())
        .into_iter()
        .enumerate()
    {
        let mut owners = [NONE; 2];
        for j in 0..16 {
            let last = &mut owners[j % 2];
            let (mut m, k) = teacher.act(&b, x, *last);
            if seen.insert(canonical(x)) {
                writeln!(boards, "{} {}", x.mine, x.theirs).unwrap();
                if i < 5000 {
                    samples.push((x, m));
                } else {
                    let id = b.old.select(&b.dict, &C4, &x);
                    let (proposal, gap) = fast(&plain[id], x);
                    calibration.push((gap, proposal == m));
                }
            }
            *last = k;
            if rng.below(5) == 0 {
                let moves = C4.moves(&x);
                m = moves.m[rng.below(moves.n as usize)];
                *last = NONE
            }
            x = C4.play(&x, m);
            if C4.outcome(&x).is_some() {
                break;
            }
        }
    }
    let (threshold, n, errors) = calibrate(&mut calibration);
    fs::write(threshold_path(d, seed), threshold.to_string()).unwrap();
    // Online multiclass perceptron, then average the final pass and
    // retain the largest 128 absolute coefficients in dictionary order.
    let mut student = b.ps[4].clone();
    let mut w = vec![0.; student.terms.len()];
    let mut sum = w.clone();
    for epoch in 0..3 {
        for &(x, y) in &samples {
            let (m, _) = rank(x, |mv| {
                let mut v = 0.;
                b.dict.active_at(&C4, &x, mv, |i| v += w[i]);
                v
            });
            if m != y {
                b.dict.active_at(&C4, &x, y, |i| w[i] += 1.);
                b.dict.active_at(&C4, &x, m, |i| w[i] -= 1.);
            }
            if epoch == 2 {
                for (a, c) in sum.iter_mut().zip(&w) {
                    *a += *c
                }
            }
        }
    }
    let mut ids: Vec<_> = (0..w.len()).collect();
    ids.sort_by(|&i, &j| f64::abs(sum[j]).total_cmp(&f64::abs(sum[i])));
    ids.truncate(128);
    ids.sort_unstable();
    student.terms = ids
        .into_iter()
        .map(|i| {
            let mut t = student.terms[i].clone();
            t.weight = sum[i] / samples.len() as f64;
            t
        })
        .collect();
    fs::write(student_path(d, seed), student.to_text()).unwrap();
    writeln!(
        ledger,
        "{} {} {n} {errors} {threshold} {} {} {}",
        samples.len(),
        calibration.len(),
        b.dict.bytes(),
        student.compile(&C4).bytes(),
        student.terms.len()
    )
    .unwrap();
}
struct Suite {
    bank: Bank,
    rules: Vec<Rule>,
    threshold: f64,
    small: Policy,
    compact: CompiledPolicy,
}
const METHODS: [&str; 10] = [
    "old", "250", "500", "750", "1000", "random", "priority", "skip", "small", "now",
];
impl Suite {
    fn new(d: &Dirs, s: u64) -> Self {
        let bank = bank(s);
        let small = Policy::from_text(&fs::read_to_string(student_path(d, s)).unwrap()).unwrap();
        let rules = METHODS
            .iter()
            .map(|&id| {
                let name = match id {
                    "old" | "now" | "priority" => id,
                    "random" => "set",
                    _ => "guard",
                };
                read_rule(d, s, id.parse().unwrap_or(1000), name, &bank)
            })
            .collect();
        let threshold = fs::read_to_string(threshold_path(d, s))
            .unwrap()
            .parse()
            .unwrap();
        Self {
            bank,
            rules,
            threshold,
            compact: small.compile(&C4),
            small,
        }
    }
    fn decision(&self, i: usize, x: State, last: usize) -> (u8, usize, bool) {
        let b = &self.bank;
        let id = METHODS[i];
        if id == "small" {
            return (fast(&self.compact, x).0, NONE, false);
        }
        if id == "skip" {
            let j = b.old.select(&b.dict, &C4, &x);
            let (m, gap) = rank(x, |mv| {
                let mut v = 0.;
                b.dict.active_at(&C4, &x, mv, |a| {
                    if let Some(t) = b.ps[j].terms.get(a) {
                        v += t.weight
                    }
                });
                v
            });
            if gap >= self.threshold {
                return (m, j, true);
            }
            // As published, for the timing of the original shortcut.
            let (m, j) = self.rules[i].reference(b, x, last);
            return (m, j, false);
        }
        let (m, j) = act(b, &self.rules[i], id == "now", x, last);
        (m, j, false)
    }
    fn play(&self, i: usize, x: State, last: usize) -> (u8, usize) {
        let (m, j, _) = self.decision(i, x, last);
        (m, j)
    }
}
pub(in super::super) fn run(d: &Dirs, threads: usize, stage: &str, args: &[String]) {
    match stage {
        s if s.starts_with("continue-") => continuation::run(d, threads, s, args),
        s if s.starts_with("early-") => early::run(d, threads, s, args),
        "general-panels" => panels::run(d, threads, arg(args, "key", 0u64)),
        "general-games" => matches(d, threads),
        "general-fit" => {
            par::map(&ALL, threads, |_, &s| fit(d, s));
        }
        "general-play" => {
            let a = Suite::new(d, arg(args, "seed", 101));
            let id = arg(args, "method", String::from("1000"));
            let i = METHODS.iter().position(|&n| n == id).unwrap();
            let mut x = C4.start();
            for c in arg(args, "moves", String::new()).bytes() {
                assert!(
                    (b'1'..=b'7').contains(&c) && C4.moves(&x).as_slice().contains(&(c - b'1'))
                );
                x = C4.play(&x, c - b'1');
                assert!(C4.outcome(&x).is_none())
            }
            let last = arg(args, "owner", NONE);
            assert!(last <= NONE);
            let (m, k, skip) = a.decision(i, x, last);
            println!("column {} owner {k} skipped {skip}", m + 1);
        }
        _ => panic!("unknown GENERALISE stage"),
    }
}

fn matches(d: &Dirs, threads: usize) {
    let key = 1712001;
    let openings = shuffled_openings(&C4, 4, key);
    let mut ledger = log(
        d,
        "games",
        "seed method wins draws losses moves skips cpu_us",
    );
    for seed in ALL {
        let a = Suite::new(d, seed);
        for i in [2, 4, 7, 8] {
            let data = games(&openings, threads, key, |x, last| a.decision(i, x, last));
            let total = |j: usize| data.iter().map(|x| x.0[j]).sum::<usize>();
            writeln!(
                ledger,
                "{seed} {} {} {} {} {} {} {:.5}",
                METHODS[i],
                total(0),
                total(1),
                total(2),
                total(3),
                total(6),
                data.iter().map(|x| x.1).sum::<f64>() * 1e6 / total(3) as f64
            )
            .unwrap();
            ledger.flush().unwrap()
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn tied_margins_cannot_be_split() {
        let mut examples = vec![(4., true); 100];
        examples.extend([(2., true), (2., false), (2., false)]);
        assert_eq!(calibrate(&mut examples), (4., 100, 0));
        assert_eq!(calibrate(&mut [(0., false)]).1, 0);
    }
    /// The default against its definition, for every kind of saved rule in
    /// every history, on boards from play as well as random ones.
    #[test]
    fn the_default_decides_as_the_definition_does() {
        let d = Dirs {
            work: "work/generalise".into(),
            out: "results/generalise".into(),
        };
        let mut disputed = 0;
        for seed in ALL {
            let a = Suite::new(&d, seed);
            for (i, rule) in a.rules.iter().enumerate() {
                for mut x in starts(&C4, Kind::Random, &[], 60, 1907001 + i as u64) {
                    let mut owners = [NONE; 2];
                    for turn in 0..42 {
                        let last = owners[turn % 2];
                        for k in 0..=NONE {
                            let want = rule.reference(&a.bank, x, k);
                            assert_eq!(rule.act(&a.bank, x, k), want);
                        }
                        disputed += usize::from(a.bank.choices(x).len() > 1);
                        let (m, k) = rule.act(&a.bank, x, last);
                        owners[turn % 2] = k;
                        x = C4.play(&x, m);
                        if C4.outcome(&x).is_some() {
                            break;
                        }
                    }
                }
            }
        }
        assert!(disputed > 1000, "{disputed}");
    }
    #[test]
    fn tied_proposals_have_no_gap() {
        assert_eq!(rank(C4.start(), |_| 1.).1, 0.);
    }
}
