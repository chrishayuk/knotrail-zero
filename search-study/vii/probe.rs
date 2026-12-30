// Read-only instrumentation. Examine every candidate before each coordinate
// decision, without passing source certificates or test results to the fitter.
fn trace_menu(
    x: &[&V],
    terms: &[Term],
    sizes: &[i32],
    bank: &[Vec<u8>],
    curv: &[f32],
    grad: &[f32],
) {
    let merits: Vec<f32> = bank
        .iter()
        .zip(curv)
        .map(|(z, c)| {
            let slope = z
                .iter()
                .zip(grad)
                .map(|(&a, &b)| f32::from(a) * b)
                .sum::<f32>();
            slope * slope / c
        })
        .collect();
    let best = merits.iter().copied().fold(-1.0f32, f32::max);
    for (j, t) in terms.iter().enumerate() {
        let mut counts = [0; 6];
        let mut start = 0;
        for (row, &len) in x[1].iter().enumerate() {
            let stop = start + len as usize;
            let mut active = false;
            let mut first = None;
            let mut variable = false;
            let mut novel = false;
            for i in start..stop {
                let raw = count(&x[0][12 * i..12 * i + 12], t.left, t.right);
                let gated = if t.gate < 0 || x[8 + t.gate as usize][i] > 0 {
                    raw
                } else {
                    0
                };
                if i < bank[j].len() {
                    assert_eq!(gated, bank[j][i] as i32);
                }
                active |= gated > 0;
                let (v, loss) = *first.get_or_insert((gated, raw - gated));
                variable |= gated != v;
                novel |= raw - gated != loss;
            }
            let q = if row < sizes.len() { 0 } else { 3 };
            counts[q] += usize::from(active);
            counts[q + 1] += usize::from(variable);
            counts[q + 2] += usize::from(novel);
            start = stop;
        }
        let rank = merits
            .iter()
            .enumerate()
            .filter(|&(i, &v)| v > merits[j] || (v == merits[j] && i < j))
            .count()
            + 1;
        eprintln!(
            "scan {} {} {} {rank} {} {} {} {} {} {} {} {}",
            t.left,
            t.right,
            t.gate,
            merits[j],
            best,
            counts[0],
            counts[1],
            counts[2],
            counts[3],
            counts[4],
            counts[5]
        );
    }
}

// Hypothetical one-column changes to the initial scorer. The returned
// values only go to a diagnostic stream. They never enter the graph.
fn solo(x: &[&V], terms: &[Term], sizes: &[i32], grad: &[f32]) {
    let n = grad.len();
    let uniform: Vec<_> = sizes
        .iter()
        .flat_map(|&d| std::iter::repeat_n(1. / d as f32, d as usize))
        .collect();
    for t in terms.iter().filter(|t| t.gate >= 0) {
        for g in [t.gate, -1] {
            let z: Vec<_> = x[0]
                .as_chunks::<12>()
                .0
                .iter()
                .enumerate()
                .map(|(j, r)| {
                    if g < 0 || x[8 + g as usize][j] > 0 {
                        count(r, t.left, t.right)
                    } else {
                        0
                    }
                })
                .collect();
            let slope = z.iter().zip(grad).map(|(&a, &b)| a as f32 * b).sum::<f32>();
            let curv = z
                .iter()
                .zip(&uniform)
                .map(|(&v, &p)| p * (v as f32).powi(2))
                .sum::<f32>()
                + 192.;
            let w = (0.85 * slope / curv).clamp(-0.125, 0.125);
            let fixed = (f64::from(w) * FIX).round() as i32;
            let loss = |rate: i32| {
                let a = fixed * rate / 2;
                let logits: Vec<_> = x[2][n..]
                    .iter()
                    .zip(&z[n..])
                    .map(|(&b, &v)| f64::from(b + v * a) / FIX)
                    .collect();
                let (_, ce) = derivative(&logits, &x[3][n..], &x[1][sizes.len()..]);
                (ce * 1e12).round() as i64
            };
            eprintln!(
                "solo {} {} {g} {fixed} {} {} {} {}",
                t.left,
                t.right,
                loss(0),
                loss(2),
                loss(1),
                loss(3)
            );
        }
    }
}
