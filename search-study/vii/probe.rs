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
