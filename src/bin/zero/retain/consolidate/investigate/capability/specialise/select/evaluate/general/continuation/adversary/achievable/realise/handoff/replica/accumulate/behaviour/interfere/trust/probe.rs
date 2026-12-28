//! Post-freeze diagnostic. Neither proposes a model nor reads exam positions.
//! Test every surviving exception alone and against its qualified siblings.
use super::*;
pub(super) fn run(d: &Dirs, threads: usize) {
    let mut out=log(d,"probe","history wave source leaf alone_gains alone_losses without_gains without_losses necessary_for_gains sufficient_for_gains");
    for s in ALL {
        let adaptive = Model::read(&rules(d, s, "adaptive"));
        if adaptive.rules == Model::empty().rules {
            continue;
        }
        let keep: Vec<_> = fs::read_to_string(format!("{}/support-{s}.txt", d.out))
            .unwrap()
            .lines()
            .skip(1)
            .map(|l| l.ends_with(" 1"))
            .collect();
        let st = Study::new(s);
        assert_eq!(st.labels.len(), keep.len());
        assert_eq!(st.filter(&keep).rules, adaptive.rules);
        let ids: Vec<_> = (0..keep.len()).filter(|&i| keep[i]).collect();
        for w in 0..2 {
            let xs = read_states(&format!("{}/wave-{w}", d.work));
            assert_eq!(xs.len(), 2 * WAVE);
            for (a, part) in xs.as_chunks::<WAVE>().0.iter().enumerate() {
                let jobs: Vec<_> = part.chunks(256).collect();
                let results = par::map(&jobs, threads, |_, chunk| {
                    let st = Study::new(s);
                    let mut n = vec![[0usize; 6]; ids.len()];
                    let mut check = [0usize; 2];
                    for &x in *chunk {
                        st.memo.borrow_mut().clear();
                        let b = st.win(x, |_| false);
                        let v = st.win(x, |j| keep[j]);
                        check[0] += usize::from(v && !b);
                        check[1] += usize::from(!v && b);
                        // If neither proof queried a changed action, either intervention
                        // must leave the result fixed. Take the union before intervening.
                        let used: BTreeSet<_> = st
                            .memo
                            .borrow()
                            .values()
                            .filter(|a| a.base != a.edit)
                            .filter_map(|a| a.id)
                            .collect();
                        for (row, &i) in n.iter_mut().zip(&ids) {
                            let (single, minus) = if used.contains(&i) {
                                (st.win(x, |j| j == i), st.win(x, |j| keep[j] && j != i))
                            } else {
                                (b, v)
                            };
                            for (t, yes) in row.iter_mut().zip([
                                single && !b,
                                b && !single,
                                minus && !b,
                                b && !minus,
                                v && !b && !minus,
                                v && !b && single,
                            ]) {
                                *t += usize::from(yes)
                            }
                        }
                    }
                    (check, n)
                });
                let expected = fs::read_to_string(format!("{}/scores-{s}.txt", d.out)).unwrap();
                let row = expected
                    .lines()
                    .find(|l| l.starts_with(&format!("wave{w} {a} adaptive ")))
                    .unwrap();
                for k in 0..2 {
                    assert_eq!(
                        results.iter().map(|r| r.0[k]).sum::<usize>(),
                        row.split_whitespace()
                            .nth(5 + k)
                            .unwrap()
                            .parse::<usize>()
                            .unwrap()
                    )
                }
                for (i, &id) in ids.iter().enumerate() {
                    let counts: [usize; 6] =
                        std::array::from_fn(|k| results.iter().map(|r| r.1[i][k]).sum());
                    writeln!(
                        out,
                        "{s} {w} {a} {id} {}",
                        counts.map(|v| v.to_string()).join(" ")
                    )
                    .unwrap()
                }
                out.flush().unwrap()
            }
        }
    }
}
