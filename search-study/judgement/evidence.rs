// Emit the frozen scores plus a binary firing for each source term in file order.
// The same extractor runs for every arm. The Direct path generates no children.
pub fn evidence(k: usize) {
    use std::io::Write;
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    let policies: Vec<_> = (0..3)
        .map(|i| {
            Policy::from_text(
                &fs::read_to_string(format!("search-study/iv/results/{}/4-1.policy", 671104 + i))
                    .unwrap(),
            )
            .unwrap()
        })
        .collect();
    let terms: Vec<_> = (0..3).map(policy_terms).collect();
    for line in std::io::stdin().lines() {
        let row = line.unwrap();
        let mut t = row.split_whitespace().map(|v| v.parse::<u64>().unwrap());
        let s = State {
            mine: t.next().unwrap(),
            theirs: t.next().unwrap(),
        };
        let full = witness(s, 0, 64);
        let one = witness(s, 0, 1);
        let moves = ENV.moves(&s);
        let actions = moves.as_slice();
        assert!(!actions.is_empty() && actions[0] != 64);
        for &m in actions {
            let mut flags = Vec::with_capacity(320);
            let mut totals = [0.; 3];
            let mut base = 0.;
            let (x, y) = policy::cell_of(&ENV, ENV.landing(&s, m));
            for i in 0..3 {
                let mut total = 0.;
                for a in &policies[i].terms {
                    let on = policy::fits(&ENV, &a.template, &s, x, y);
                    flags.push(u8::from(on && a.weight != 0.));
                    if on {
                        total += a.weight;
                    }
                }
                if i == k {
                    base = total;
                }
                for a in &terms[i] {
                    let value = adjust(s, m, full, std::slice::from_ref(a), 0.);
                    flags.push(u8::from(value != 0.));
                    total += value;
                }
                totals[i] = total;
            }
            let z = totals[k];
            for v in [
                actions.len() as f64,
                m as f64,
                z,
                base,
                z - adjust(s, m, 0, &terms[k], base),
                z - adjust(s, m, one, &terms[k], base),
                totals[(k + 1) % 3],
                totals[(k + 2) % 3],
            ] {
                out.write_all(&v.to_le_bytes()).unwrap();
            }
            out.write_all(&flags).unwrap();
        }
    }
}
