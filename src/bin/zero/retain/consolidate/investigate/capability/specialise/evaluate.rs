use super::*;
pub(super) fn methods(d: &Dirs, s: u64, g: u32) -> Vec<(&'static str, Player)> {
    let mut out = vec![];
    for arm in ["teacher", "phase"] {
        let (ps, rule) = load(d, s, g, arm);
        let dict = Arc::new(Dictionary::new(&C4, &ps));
        out.push((arm, routed(&dict, rule)));
        if arm == "teacher" {
            for (name, r) in [
                ("first", Selector::Expert(0)),
                ("latest", Selector::Expert(ps.len() - 1)),
                ("equal", Selector::Phases),
                ("mid", Selector::Midpoint),
                ("random", Selector::Random(1500005)),
            ] {
                out.push((name, routed(&dict, r)))
            }
        }
    }
    let slow = read(&pairs(&archive(), s), g, "slow").policy;
    out.push(("sleep", direct(&slow)));
    out
}
pub(super) fn matches(d: &Dirs, threads: usize) {
    let mut out = log(
        d,
        "matches",
        "seed step method stream wins draws losses cpu_us",
    );
    for s in ALL {
        for g in [100, 500] {
            for (name, p) in methods(d, s, g) {
                let stream = 1500004;
                let z = play_match(&C4, &p, &Player::rollout(100), 2401, 4, stream, threads);
                writeln!(
                    out,
                    "{s} {g} {name} {stream} {} {} {} {:.4}",
                    z.wins,
                    z.draws,
                    z.losses,
                    1e6 * z.cpu[0] / z.moves[0] as f64
                )
                .unwrap()
            }
            out.flush().unwrap()
        }
    }
}
pub(super) fn proof(d: &Dirs, threads: usize) {
    let roots = open_roots();
    let mut out = log(d, "proof", "seed step method wins");
    let mut upper = log(d, "ceiling", "seed step index fixed_mask flexible");
    let mut usage = log(d, "usage", "seed step counts_at_root");
    for s in ALL {
        for g in (100..=500).step_by(100) {
            let (ps, rule) = load(d, s, g, "teacher");
            let dict = Dictionary::new(&C4, &ps);
            let ceiling = par::map(&roots, threads, |_, &r| oracle::ceiling(&dict, r));
            let mut n = vec![0; ps.len()];
            for (i, &(fixed, free)) in ceiling.iter().enumerate() {
                n[rule.select(&dict, &C4, &roots[i])] += 1;
                writeln!(upper, "{s} {g} {i} {fixed:x} {}", u8::from(free)).unwrap()
            }
            writeln!(
                usage,
                "{s} {g} {}",
                n.iter().map(usize::to_string).collect::<Vec<_>>().join(",")
            )
            .unwrap();
            for (name, p) in methods(d, s, g) {
                let status: String = par::map(&roots, threads, |i, &r| {
                    let z = check(&p, r).0;
                    if !matches!(name, "phase" | "sleep") {
                        assert!(z == 'F' || ceiling[i].1);
                    }
                    z
                })
                .into_iter()
                .collect();
                writeln!(out, "{s} {g} {name} {status}").unwrap()
            }
            out.flush().unwrap()
        }
    }
}
