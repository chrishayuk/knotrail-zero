//! Paired distillation from frozen winning demonstrations. Target a legal
//! action, never assume the same owner can supply it after reflection.
use super::*;
type Row = (Vec<u32>, u8);
fn label(c: &Options, want: Move) -> Option<u8> {
    let base = ab().act(c);
    if base.0 == want.0 {
        return Some(DEFAULT);
    }
    (0..10)
        .find(|&i| pick(c, i) == want)
        .or_else(|| (0..10).find(|&i| pick(c, i).0 == want.0))
}
pub(super) fn train(d: &Dirs, s: u64) {
    let st = Study::new(s);
    let mut sites = BTreeSet::new();
    let mut wins = 0;
    for x in fit::roots(&st.p.a.b, s) {
        let visited = RefCell::new(vec![]);
        st.memo.borrow_mut().clear();
        if stamp(x, |y, k| {
            visited.borrow_mut().push((y, k));
            st.action(y, k).edit
        }) {
            wins += 1;
            sites.extend(visited.into_inner());
        }
    }
    let mut data = [
        vec![Vec::<Row>::new(); CELLS],
        vec![Vec::<Row>::new(); CELLS],
    ];
    let mut count = [0usize; 4];
    for &(x, k) in &sites {
        let make = |x| Node {
            x,
            k,
            c: st.p.options(x, k),
        };
        let a = make(x);
        let b = make(reflect(x));
        let mv = st.action(x, k).edit;
        let target = (6 - mv.0, mv.1);
        let Some(other) = label(&b.c, target) else {
            count[0] += 1;
            continue;
        };
        let one = label(&a.c, mv).unwrap();
        let left = (context::active(&st.p, a), one);
        let right = (context::active(&st.p, b), other);
        count[1] += usize::from(one != DEFAULT);
        count[2] += usize::from(other != DEFAULT);
        count[3] += usize::from(
            !std::iter::once(ab().act(&b.c))
                .chain((0..10).map(|i| pick(&b.c, i)))
                .any(|v| v == target),
        );
        data[0][a.c.key].push(left.clone());
        data[0][a.c.key].push(left.clone());
        data[1][a.c.key].push(left);
        data[1][b.c.key].push(right);
    }
    let mut out=log(d,&format!("fit-{s}"),"method wins sites unavailable original_exceptions reflected_exceptions owner_unavailable rows bytes");
    for (name, cells) in ["repeat", "augment"].into_iter().zip(data) {
        let mut m = Model::empty();
        let mut rows = 0;
        for (t, cell) in m.rules.iter_mut().zip(cells) {
            rows += cell.len();
            if cell.is_empty() {
                continue;
            }
            let samples: Vec<_> = cell.iter().map(|(bits, v)| (bits.as_slice(), *v)).collect();
            *t = context::grow(&samples, 4, false, 1);
        }
        assert_eq!(rows, 2 * (sites.len() - count[0]));
        save(d, s, name, &m);
        writeln!(
            out,
            "{name} {wins} {} {} {rows} {}",
            sites.len(),
            count.map(|v| v.to_string()).join(" "),
            m.text().len()
        )
        .unwrap();
    }
}
