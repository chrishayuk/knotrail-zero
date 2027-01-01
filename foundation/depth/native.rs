// Each row is a horizon then a count of (feature, feature or -1, weight).
fn pick(s: State, terms: &[f64]) -> u8 {
    let legal = ENV.moves(&s);
    let ms = legal.as_slice();
    if ms.is_empty() {
        return 65;
    }
    if ms.len() == 1 {
        return ms[0];
    }
    let a = direct(s.mine, s.theirs, 1);
    if terms.is_empty() {
        return a;
    }
    let b = direct(s.mine, s.theirs, 0);
    let mut top = f64::NEG_INFINITY;
    let mut best = a;
    for &m in ms {
        let mut x = [0i32; 28];
        unsafe { observe(s.mine, s.theirs, m, x.as_mut_ptr()) }
        x[26] = (m == a) as i32;
        x[27] = (m == b) as i32;
        let mut v = 0.0;
        for t in terms.chunks_exact(3) {
            let n = x[t[0] as usize] * if t[1] < 0.0 { 1 } else { x[t[1] as usize] };
            v += t[2] * n as f64;
        }
        if v > top || (v == top && m == a) {
            top = v;
            best = m
        }
    }
    best
}
#[no_mangle]
pub unsafe extern "C" fn pick_mask(mine: u64, theirs: u64, t: *const f64, n: usize) -> u8 {
    let v = if n == 0 {
        &[]
    } else {
        std::slice::from_raw_parts(t, n)
    };
    pick(State { mine, theirs }, v)
}
fn main() {
    let path = std::env::args()
        .nth(1)
        .expect("provide a frozen model text file");
    let text = std::fs::read_to_string(path).unwrap();
    let mut rules = vec![];
    let mut last = 0;
    for row in text.lines() {
        let mut f = row.split_whitespace();
        let horizon: u32 = f.next().unwrap().parse().unwrap();
        assert!(horizon > last && horizon <= ENV.cells() as u32);
        last = horizon;
        let count: usize = f.next().unwrap().parse().unwrap();
        let v = f.map(|x| x.parse::<f64>().unwrap()).collect::<Vec<_>>();
        assert_eq!(v.len(), count * 3);
        for t in v.chunks_exact(3) {
            assert!(
                (0.0..28.0).contains(&t[0])
                    && (-1.0..28.0).contains(&t[1])
                    && t[0].fract() == 0.0
                    && t[1].fract() == 0.0
                    && t[2].is_finite()
            )
        }
        rules.push((horizon, v));
    }
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        assert_eq!(line.len() % 2, 0);
        let mut s = ENV.start();
        for i in (0..line.len()).step_by(2) {
            let m = u8::from_str_radix(&line[i..i + 2], 16).unwrap();
            assert!(ENV.outcome(&s).is_none() && ENV.moves(&s).as_slice().contains(&m));
            s = ENV.play(&s, m);
        }
        let e = ENV.cells() as u32 - (s.mine | s.theirs).count_ones();
        let t = rules
            .iter()
            .find(|(h, _)| e <= *h)
            .map(|(_, v)| v.as_slice())
            .unwrap_or(&[]);
        println!(
            "{}",
            if ENV.outcome(&s).is_some() {
                65
            } else {
                pick(s, t)
            }
        );
    }
}
