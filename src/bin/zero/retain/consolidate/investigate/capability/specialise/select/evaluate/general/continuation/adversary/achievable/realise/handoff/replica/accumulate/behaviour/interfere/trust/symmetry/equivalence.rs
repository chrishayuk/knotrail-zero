//! SYMMETRY 009–016. Diagnostic and prospective experience are disjoint.
use super::*;
mod assess;
mod context;
mod cost;
mod forensic;
mod prospective;
mod sharing;
mod tournament;
fn parent_study() -> Dirs {
    Dirs {
        out: "results/symmetry".into(),
        work: "work/symmetry".into(),
    }
}
fn prepare(d: &Dirs, threads: usize) {
    let old = parent_study();
    let mut seen = blocked(&old);
    assert_eq!(seen.len(), 7_115_154);
    let xs = panels(&old, &mut seen, threads);
    assert_eq!(seen.len(), 7_117_554);
    let mut spent = BufWriter::new(fs::File::create_new(format!("{}/spent", d.work)).unwrap());
    for x in xs {
        writeln!(spent, "{} {}", x.mine, x.theirs).unwrap()
    }
    let mut sorted = seen.into_iter().collect::<Vec<_>>();
    sorted.sort_unstable();
    let mut mask = BufWriter::new(fs::File::create_new(format!("{}/base-mask", d.work)).unwrap());
    for x in sorted {
        mask.write_all(&x.mine.to_le_bytes()).unwrap();
        mask.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
}
fn shared(p: &Shared, x: State, k: usize) -> Options {
    p.options_with(x, k, false, Some(diagnose::pooled(p, x)))
}
fn ladder(d: &Dirs, threads: usize, key: u64) {
    discover::verify(&parent_study());
    let openings = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("ladder-{key}"),
        "simulations history player wins draws losses calls cpu_us",
    );
    for sims in [30, 50, 100, 300, 1000] {
        for s in ALL {
            let p = bank(s);
            let base = ab();
            for name in ["ab", "shared"] {
                let scores = games_at(&openings, threads, key, sims, |x, k| {
                    let c = if name == "shared" {
                        shared(&p, x, k)
                    } else {
                        p.options(x, k)
                    };
                    let (m, j) = base.act(&c);
                    (m, j, j == NONE)
                });
                let sum = |i: usize| scores.iter().map(|v| v.0[i]).sum::<usize>();
                writeln!(
                    out,
                    "{sims} {s} {name} {} {} {} {} {:.3}",
                    sum(0),
                    sum(1),
                    sum(2),
                    sum(3),
                    scores.iter().map(|r| r.1).sum::<f64>() * 1e6
                )
                .unwrap();
            }
            out.flush().unwrap()
        }
    }
}
pub(super) fn run(d: &Dirs, threads: usize, action: &str, args: &[String]) {
    match action {
        "prospective" => {
            discover::verify(&parent_study());
            par::map(&ALL, threads, |_, &s| prospective::train(d, s));
        }
        "forensic" => {
            let xs = read_states(&format!("{}/spent", d.work));
            assert_eq!(xs.len(), 2400);
            par::map(&ALL, threads, |_, &s| forensic::run(d, s, &xs));
        }
        "fit" => {
            par::map(&ALL, threads, |_, &s| sharing::fit(d, s));
            sharing::exclude(d);
        }
        "spent" | "exam" => assess::evaluate(d, threads, action),
        "play" => assess::play(d, threads, arg(args, "key", 241110u64)),
        "cost" => cost::run(d),
        t if t.starts_with("ctx-") => context::run(d, threads, &t[4..]),
        t if t.starts_with("cup-") => tournament::run(d, threads, &t[4..], args),
        "prepare" => prepare(d, threads),
        "ladder" => ladder(d, threads, arg(args, "key", 241100u64)),
        _ => panic!("unknown equivalence stage"),
    }
}
