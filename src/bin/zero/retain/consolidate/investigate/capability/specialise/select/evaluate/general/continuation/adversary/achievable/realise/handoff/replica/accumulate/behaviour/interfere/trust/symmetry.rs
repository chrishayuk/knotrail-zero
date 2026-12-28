//! SYMMETRY. Reuse only frozen players. Spent positions are diagnostic.
use super::*;
mod compare;
mod diagnose;
mod discover;
mod equivalence;
mod learn;
fn trust_dir() -> Dirs {
    Dirs {
        out: "results/trust".into(),
        work: "work/trust".into(),
    }
}
fn panels(d: &Dirs, seen: &mut HashSet<State>, threads: usize) -> Vec<State> {
    let keys = fs::read_to_string(format!("{}/streams.txt", d.out)).unwrap();
    let mut xs = Vec::new();
    for key in keys.split_whitespace() {
        xs.extend(draw(seen, key.parse().unwrap(), threads));
    }
    assert_eq!(xs.len(), 2400);
    xs
}
fn prepare(d: &Dirs, threads: usize) {
    let old = trust_dir();
    let mut seen = blocked(&old);
    assert_eq!(seen.len(), 7_112_754);
    let xs = panels(&old, &mut seen, threads);
    assert_eq!(seen.len(), 7_115_154);
    let mut spent = BufWriter::new(fs::File::create_new(format!("{}/spent", d.work)).unwrap());
    for x in xs {
        writeln!(spent, "{} {}", x.mine, x.theirs).unwrap()
    }
    let mut sorted = seen.into_iter().collect::<Vec<_>>();
    sorted.sort_unstable();
    let mut mask = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in sorted {
        mask.write_all(&x.mine.to_le_bytes()).unwrap();
        mask.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
}
// Eligibility at a fixed depth does not depend on how a failed proof is pruned.
fn exposure(d: &Dirs, threads: usize) {
    let s = 102;
    let mut out=log(d,"exposure","wave source roots address leaf changed eligible_through_two changed_through_two visited_in_proofs gains losses opening_gains");
    for w in 0..2 {
        let xs = read_states(&format!("{}/wave-{w}", trust_dir().work));
        assert_eq!(xs.len(), 2 * WAVE);
        for (a, part) in xs.as_chunks::<WAVE>().0.iter().enumerate() {
            let chunks = part.chunks(256).collect::<Vec<_>>();
            let stats = par::map(&chunks, threads, |_, chunk| {
                let st = Study::new(s);
                assert_eq!(st.labels[323], (1055, 1));
                let mut n = [0usize; 9];
                for &x in *chunk {
                    st.memo.borrow_mut().clear();
                    let address = st.p.options(x, NONE).key == 1055;
                    let first = st.action(x, NONE);
                    let fires = first.id == Some(323);
                    let changes = fires && first.edit != first.base;
                    // Every reply to the same A+B first decision.
                    let t = C4.play(&x, first.base.0);
                    if C4.outcome(&t).is_none() {
                        for &m in C4.moves(&t).as_slice() {
                            let y = C4.play(&t, m);
                            if C4.outcome(&y).is_none() {
                                st.action(y, first.base.1);
                            }
                        }
                    }
                    let hit = || {
                        st.memo
                            .borrow()
                            .values()
                            .any(|a| a.id == Some(323) && a.edit != a.base)
                    };
                    let eligible = st.memo.borrow().values().any(|a| a.id == Some(323));
                    let changed = hit();
                    st.memo.borrow_mut().clear();
                    let b = st.win(x, |_| false);
                    let v = st.win(x, |i| i == 323);
                    for (z, f) in n.iter_mut().zip([
                        address,
                        fires,
                        changes,
                        eligible,
                        changed,
                        hit(),
                        v && !b,
                        b && !v,
                        v && !b && changes,
                    ]) {
                        *z += usize::from(f)
                    }
                }
                n
            });
            let total: [usize; 9] = std::array::from_fn(|i| stats.iter().map(|n| n[i]).sum());
            writeln!(
                out,
                "{w} {a} {WAVE} {}",
                total.map(|v| v.to_string()).join(" ")
            )
            .unwrap()
        }
    }
}
pub(super) fn run(d: &Dirs, threads: usize, action: &str, args: &[String]) {
    match action {
        a if a.starts_with("eq-") => equivalence::run(d, threads, &a[3..], args),
        "diagnose" => {
            let xs = read_states(&format!("{}/spent", d.work));
            assert_eq!(xs.len(), 2400);
            par::map(&ALL, threads, |_, &s| diagnose::run(d, s, &xs));
        }
        "play" => compare::play(d, threads, arg(args, "key", 240100u64)),
        "seal" => compare::seal(d, threads),
        "move" => compare::recommend(d, args),
        "train" => {
            discover::run(d);
            discover::verify(d);
            par::map(&ALL, threads, |_, &s| learn::train(d, s));
        }
        "prepare" => prepare(d, threads),
        "exposure" => exposure(d, threads),
        _ => panic!("unknown SYMMETRY stage"),
    }
}
