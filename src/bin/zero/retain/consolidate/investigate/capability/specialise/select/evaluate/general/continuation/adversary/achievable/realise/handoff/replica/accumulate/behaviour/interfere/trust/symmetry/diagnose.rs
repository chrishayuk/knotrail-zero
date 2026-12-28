use super::*;
type Scores = [[f64; 5]; 7];
pub(super) fn scores(p: &Shared, x: State) -> Scores {
    let mut rows = [[f64::NEG_INFINITY; 5]; 7];
    let b = &p.a.b;
    for &a in C4.moves(&x).as_slice() {
        let r = &mut rows[a as usize];
        *r = [0.; 5];
        b.dict.active_at(&C4, &x, a, |i| {
            for (u, w) in r.iter_mut().zip(b.weights[i]) {
                *u += w
            }
        })
    }
    rows
}
fn mask(r: &Scores, j: usize) -> u8 {
    let max = r.iter().map(|v| v[j]).fold(f64::NEG_INFINITY, f64::max);
    r.iter()
        .enumerate()
        .filter(|(_, v)| v[j] == max)
        .fold(0, |v, (i, _)| v | 1 << i)
}
// Both orientations activate the same frozen weights, with equal weight.
pub(super) fn pooled(p: &Shared, x: State) -> [u8; 5] {
    let y = reflect(x);
    let (mut a, b) = (scores(p, x), scores(p, y));
    for (r, v) in a.iter_mut().zip(b.into_iter().rev()) {
        for (n, w) in r.iter_mut().zip(v) {
            *n += w
        }
    }
    std::array::from_fn(|i| {
        let choices = mask(&a, i);
        if x <= y {
            choices.trailing_zeros() as u8
        } else {
            7 - choices.leading_zeros() as u8
        }
    })
}
fn record<const N: usize>(n: &mut [usize; N], v: [bool; N]) {
    for (t, b) in n.iter_mut().zip(v) {
        *t += usize::from(b)
    }
}
fn line(st: &Study, x: State) -> (State, usize, usize, usize, usize) {
    // Start in the reflected (losing) orientation and follow the first
    // refutation. The winning original must diverge before the terminal.
    let (mut y, mut k, mut j) = (reflect(x), NONE, NONE);
    let mut changed = 0;
    for ply in 1..=22 {
        let (a, u) = st.action(y, k).base;
        let (b, v) = st.action(reflect(y), j).base;
        if a != 6 - b {
            return (y, k, j, ply, changed);
        }
        if u != v {
            changed += 1
        }
        let t = C4.play(&y, a);
        assert!(C4.outcome(&t).is_none());
        y = C4
            .moves(&t)
            .as_slice()
            .iter()
            .map(|&m| C4.play(&t, m))
            .find(|&z| {
                assert!(C4.outcome(&z).is_none());
                !prove(z, u, &mut 5_000_000, &|w, c| st.action(w, c).base).unwrap()
            })
            .unwrap();
        k = u;
        j = v;
    }
    unreachable!()
}
pub(super) fn run(d: &Dirs, s: u64, xs: &[State]) {
    let st = Study::new(s);
    let mut solo = [[0usize; 12]; 5];
    let mut rates = [0usize; 17];
    let mut traces=log(d,&format!("breaks-{s}"),"root decision earlier_owner_change original_owner reflected_owner address reflected_address five_offer any_offer tied ordering_fixes owner_fixes single_fixes");
    for (i, &x) in xs.iter().enumerate() {
        st.memo.borrow_mut().clear();
        let y = reflect(x);
        let a = st.p.options(x, NONE);
        let b = st.p.options(y, NONE);
        let (left, right) = (scores(&st.p, x), scores(&st.p, y));
        let (l, r) = (pooled(&st.p, x), pooled(&st.p, y));
        for (j, n) in solo.iter_mut().enumerate() {
            let a1 = mask(&left, j);
            let b1 = mask(&right, j);
            assert_eq!(a1.trailing_zeros() as u8, a.solos[j].0);
            assert_eq!(b1.trailing_zeros() as u8, b.solos[j].0);
            let mb = b1.reverse_bits() >> 1;
            let same = a.solos[j].0 == 6 - b.solos[j].0;
            let eval = |z| stamp(z, |u, _| (st.p.a.b.dict.choose(&C4, &u, j), j));
            let (win, mirror) = (eval(x), eval(y));
            record(
                n,
                [
                    true,
                    same,
                    a1 == mb,
                    a1 & mb == 0,
                    a1.count_ones() > 1 || mb.count_ones() > 1,
                    !same && a1.count_ones() == 1 && mb.count_ones() == 1,
                    !same && a1 & mb != 0,
                    !same && a1.trailing_zeros() == mb.trailing_zeros(),
                    l[j] == 6 - r[j],
                    win,
                    mirror,
                    win && mirror,
                ],
            );
        }
        let (a0, b0) = (st.action(x, NONE), st.action(y, NONE));
        let orig = a0.base;
        let other = b0.base;
        let fixed = st.base.act(&st.p.options_with(y, NONE, true, None));
        let same = orig.0 == 6 - other.0;
        let same_votes = (0..5).all(|j| a.solos[j].0 == 6 - b.solos[j].0);
        let same_bits = context::active(&st.p, Node { x, k: NONE, c: a })
            == context::active(
                &st.p,
                Node {
                    x: y,
                    k: NONE,
                    c: b,
                },
            );
        let (w, z) = (st.win(x, |_| false), st.win(y, |_| false));
        record(
            &mut rates,
            [
                true,
                x == y,
                same_votes,
                a.key == b.key,
                same_bits,
                same,
                orig.1 == other.1,
                same && orig.1 == other.1,
                !same && orig.0 == 6 - fixed.0,
                a0.id.is_some(),
                a0.id.is_some() && a0.id == b0.id,
                a0.edit != orig,
                a0.edit != orig && b0.edit != other,
                a0.edit.0 == 6 - b0.edit.0,
                w,
                z,
                w && z,
            ],
        );
        if !w || z {
            continue;
        }
        let (v, k, j, depth, changed) = line(&st, x);
        let n = st.p.options(v, k);
        let o = st.p.options(reflect(v), j);
        let (m, owner) = st.base.act(&o);
        let target = 6 - m;
        let five = n.solos.iter().any(|a| a.0 == target);
        let any = five || n.actions.iter().any(|a| a.0 == target);
        let values = scores(&st.p, v);
        let tie = (0..5).any(|u| mask(&values, u).count_ones() > 1);
        let order = st.base.act(&st.p.options_with(v, k, true, None)).0 == target;
        let reset = st.action(v, j).base.0 == target;
        let repair = stamp(y, |p, q| {
            if (p, q) == (v, k) {
                (target, owner)
            } else {
                st.action(p, q).base
            }
        });
        writeln!(
            traces,
            "{i} {depth} {changed} {j} {k} {} {} {}",
            o.key,
            n.key,
            [five, any, tie, order, reset, repair]
                .map(|v| usize::from(v).to_string())
                .join(" ")
        )
        .unwrap()
    }
    let mut file=log(d,&format!("specialists-{s}"),"specialist roots same_move same_max_set disjoint_max tied unique_disagreement overlap_disagreement reversed_order_rescue pooled_same wins reflected both");
    for (i, v) in solo.iter().enumerate() {
        writeln!(file, "{i} {}", v.map(|x| x.to_string()).join(" ")).unwrap()
    }
    let mut file=log(d,&format!("route-{s}"),"roots symmetric same_proposals same_address same_context same_move same_owner same_move_owner order_rescue active same_leaf changed also_changed contextual_same wins mirrored both");
    writeln!(file, "{}", rates.map(|v| v.to_string()).join(" ")).unwrap()
}
