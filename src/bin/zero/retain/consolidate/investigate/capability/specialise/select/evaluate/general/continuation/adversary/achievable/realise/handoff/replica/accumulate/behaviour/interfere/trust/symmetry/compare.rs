//! A locked player stores one orientation bit alongside the normal owner.
//! Control codes below STRIDE indicate that no frame has been chosen.
use super::*;
const STRIDE: usize = NONE + 1;
const METHODS: [&str; 12] = [
    "entry",
    "ab",
    "full",
    "reverse",
    "aligned",
    "reset",
    "repeat",
    "augment",
    "canonical",
    "locked",
    "opposite",
    "shared",
];
struct Player {
    p: Shared,
    base: Plan,
    full: Model,
    repeat: Model,
    augment: Model,
}
impl Player {
    fn new(d: &Dirs, s: u64) -> Self {
        Self {
            p: bank(s),
            base: ab(),
            full: Model::read(&rules(&prior(), s, "lock10")),
            repeat: Model::read(&rules(d, s, "repeat")),
            augment: Model::read(&rules(d, s, "augment")),
        }
    }
    fn decide(
        &self,
        method: &str,
        x: State,
        k: usize,
        get: impl Fn(State, usize) -> Options,
    ) -> Move {
        let node = || Node { x, k, c: get(x, k) };
        match method {
            "entry" => get(x, k).actions[0],
            "ab" => self.base.act(&get(x, k)),
            "full" => self.full.direct(&self.p, node()),
            "repeat" => self.repeat.direct(&self.p, node()),
            "augment" => self.augment.direct(&self.p, node()),
            "reset" => self.base.act(&get(x, NONE)),
            "reverse" | "aligned" => {
                let reverse = method == "reverse" || x > reflect(x);
                self.base.act(&self.p.options_with(x, k, reverse, None))
            }
            "canonical" | "locked" | "opposite" => {
                let (v, j, flip) = frame(method, x, k);
                let (m, u) = self.base.act(&get(v, j));
                (
                    if flip { 6 - m } else { m },
                    if method == "canonical" {
                        u
                    } else {
                        u + (1 + usize::from(flip)) * STRIDE
                    },
                )
            }
            "shared" => self.base.act(&self.p.options_with(
                x,
                k,
                false,
                Some(diagnose::pooled(&self.p, x)),
            )),
            _ => panic!("unknown direct policy"),
        }
    }
    fn direct(&self, m: &str, x: State, k: usize) -> Move {
        self.decide(m, x, k, |y, j| self.p.options(y, j))
    }
}
fn frame(method: &str, x: State, k: usize) -> (State, usize, bool) {
    let flip = if method == "canonical" || k < STRIDE {
        (x > reflect(x)) ^ (method == "opposite")
    } else {
        k >= 2 * STRIDE
    };
    (if flip { reflect(x) } else { x }, k % STRIDE, flip)
}
type Vector = [bool; METHODS.len()];
struct Row {
    original: Vector,
    mirror: Vector,
    first: Vector,
    component: bool,
    old: bool,
    history: bool,
}
fn evaluate(p: &Player, x: State) -> Row {
    let memo = RefCell::new(HashMap::new());
    let options = |x, k| {
        *memo
            .borrow_mut()
            .entry((x, k))
            .or_insert_with(|| p.p.options(x, k))
    };
    let y = reflect(x);
    let mut r = Row {
        original: [false; 12],
        mirror: [false; 12],
        first: [false; 12],
        component: false,
        old: false,
        history: false,
    };
    for (i, name) in METHODS.iter().enumerate() {
        let act = |z, k| p.decide(name, z, k, options);
        r.first[i] = act(x, NONE).0 == 6 - act(y, NONE).0;
        r.original[i] = stamp(x, act);
        r.mirror[i] = stamp(y, act);
    }
    for (j, m) in METHODS
        .iter()
        .enumerate()
        .filter(|(_, m)| matches!(**m, "locked" | "opposite"))
    {
        let flip = frame(m, x, NONE).2;
        assert_eq!(
            r.original[j],
            if flip { r.mirror[1] } else { r.original[1] }
        );
        if x != y {
            assert_eq!(r.original[j], r.mirror[j]);
            assert!(r.first[j])
        }
    }
    if !r.original[0] && r.original.iter().any(|v| *v) {
        r.component = (1..=4).any(|i| stamp(x, |y, k| options(y, k).actions[i]))
            || (0..5).any(|i| stamp(x, |y, k| options(y, k).solos[i]));
        r.old = r.component || r.original[1] || r.original[2];
    }
    r
}
fn provenance(s: u64, p: &Player, xs: &[State], rows: &mut [Row]) {
    let mut check = |local: bool, act: &dyn Fn(State, usize) -> Move| {
        for (&x, r) in xs.iter().zip(rows.iter_mut()) {
            if r.original[0] || !r.original.iter().any(|v| *v) {
                continue;
            }
            let known = if local { &mut r.history } else { &mut r.old };
            if !*known {
                *known = stamp(x, act)
            }
        }
    };
    inventory::visit(s, &mut |_, _, _, f| check(true, f));
    outside(s, |_, f| check(false, f));
    let mut past = super::super::super::super::qualify::previous_tables(s);
    for (_, _, plan) in tables(&prior_run(), s) {
        if !past.iter().any(|u| u.0 == plan.0) {
            past.push(plan)
        }
    }
    for plan in past {
        check(false, &|x, k| plan.act(&p.p.options(x, k)))
    }
    let trees = examine::models(&prior(), s).1;
    for m in trees
        .iter()
        .chain(super::super::roster(&trust_dir(), s).1.iter())
    {
        check(false, &|x, k| {
            m.direct(
                &p.p,
                Node {
                    x,
                    k,
                    c: p.p.options(x, k),
                },
            )
        })
    }
}
fn one(d: &Dirs, s: u64, xs: &[State]) -> Vec<Vector> {
    let p = Player::new(d, s);
    let mut rows: Vec<_> = xs.iter().map(|&x| evaluate(&p, x)).collect();
    provenance(s, &p, xs, &mut rows);
    let mut out=log(d,&format!("exam-{s}"),"method panel wins mirrored both same_first kept_ab gain loss beyond_ab_pair kept_entry add_entry lost_entry local896 recovery discovery composition mirrored_ab_gain mirrored_ab_loss");
    for (panel, block) in rows.as_chunks::<600>().0.iter().enumerate() {
        for (i, name) in METHODS.iter().enumerate() {
            let mut n = [0usize; 17];
            for r in block {
                let (w, z) = (r.original[i], r.mirror[i]);
                let (b, m, e) = (r.original[1], r.mirror[1], r.original[0]);
                let g = w && !e;
                let old = r.old || r.history;
                let flags = [
                    w,
                    z,
                    w && z,
                    r.first[i],
                    b && w,
                    w && !b,
                    b && !w,
                    w && !b && !m,
                    w && e,
                    g,
                    e && !w,
                    g && r.history,
                    g && old,
                    g && !old,
                    g && !r.component,
                    z && !m,
                    m && !z,
                ];
                for (a, v) in n.iter_mut().zip(flags) {
                    *a += usize::from(v)
                }
            }
            writeln!(out, "{name} {panel} {}", n.map(|x| x.to_string()).join(" ")).unwrap()
        }
    }
    println!("examined {s}");
    rows.into_iter().map(|r| r.original).collect()
}
pub(super) fn seal(d: &Dirs, threads: usize) {
    discover::verify(d);
    let mut seen = blocked(d);
    assert_eq!(seen.len(), 7_115_154);
    let xs = panels(d, &mut seen, threads);
    assert_eq!(seen.len(), 7_117_554);
    drop(seen);
    let mut ledger = log(d, "draws", "panel roots symmetric excluded_after");
    for (i, v) in xs.as_chunks::<600>().0.iter().enumerate() {
        writeln!(
            ledger,
            "{i} 600 {} {}",
            v.iter().filter(|&&x| x == reflect(x)).count(),
            7_115_754 + i * 600
        )
        .unwrap()
    }
    drop(ledger);
    let scores = par::map(&ALL, threads, |_, &s| one(d, s, &xs));
    let mut clusters = log(d, "clusters", &format!("panel {} count", METHODS.join(" ")));
    for panel in 0..4 {
        let mut hist = BTreeMap::new();
        for i in panel * 600..(panel + 1) * 600 {
            let total: [usize; 12] =
                std::array::from_fn(|m| scores.iter().filter(|s| s[i][m]).count());
            *hist.entry(total).or_insert(0usize) += 1;
        }
        for (row, n) in hist {
            writeln!(
                clusters,
                "{panel} {} {n}",
                row.map(|z| z.to_string()).join(" ")
            )
            .unwrap()
        }
    }
}
pub(super) fn play(d: &Dirs, threads: usize, key: u64) {
    discover::verify(d);
    let starts = knotrail_zero::arena::openings(&C4, 4);
    let mut out = log(
        d,
        &format!("play-{key}"),
        "history method wins draws losses calls cpu_us",
    );
    for s in ALL {
        let p = Player::new(d, s);
        for name in METHODS {
            let scores = games(&starts, threads, key, |x, k| {
                let (a, j) = p.direct(name, x, k);
                (a, j, j % STRIDE == NONE)
            });
            let sum = |i: usize| scores.iter().map(|v| v.0[i]).sum::<usize>();
            writeln!(
                out,
                "{s} {name} {} {} {} {} {:.3}",
                sum(0),
                sum(1),
                sum(2),
                sum(3),
                scores.iter().map(|r| r.1).sum::<f64>() * 1e6
            )
            .unwrap()
        }
        out.flush().unwrap()
    }
}
pub(super) fn recommend(d: &Dirs, args: &[String]) {
    let p = Player::new(d, arg(args, "history", 102u64));
    let method = arg(args, "arm", String::from("locked"));
    let mut x = C4.start();
    for c in arg(args, "start", String::new()).bytes() {
        x = portable::apply(x, portable::column(c))
    }
    let mut k = NONE;
    for c in arg(args, "replies", String::new()).bytes() {
        let (a, j) = p.direct(&method, x, k);
        x = portable::apply(portable::apply(x, a), portable::column(c));
        k = j;
    }
    assert!(C4.outcome(&x).is_none());
    let (a, j) = p.direct(&method, x, k);
    println!(
        "move {} owner {} orientation_code {}",
        a + 1,
        j % STRIDE,
        j / STRIDE
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn locked_frame_survives_turns_even_when_the_owner_resets() {
        let mut x = C4.start();
        for m in [5, 3, 1, 2, 4, 5] {
            x = C4.play(&x, m)
        }
        let y = reflect(x);
        assert_ne!(x, y);
        assert_eq!(frame("locked", x, NONE).0, frame("locked", y, NONE).0);
        for k in 0..STRIDE {
            assert_eq!(frame("locked", x, k + STRIDE), (x, k, false));
            assert_eq!(frame("locked", x, k + 2 * STRIDE), (y, k, true));
            assert_ne!(frame("locked", x, k).2, frame("opposite", x, k).2);
        }
    }
    #[test]
    fn frozen_tie_control_and_shared_scores_on_legal_games() {
        let p = bank(102);
        let mut r = Rng::of(240002, 5, 0);
        for _ in 0..12 {
            let mut x = C4.start();
            while C4.outcome(&x).is_none() {
                let y = reflect(x);
                let legal = C4.moves(&x);
                let a = diagnose::pooled(&p, x);
                let b = diagnose::pooled(&p, y);
                for (j, m) in a.into_iter().enumerate() {
                    assert!(legal.as_slice().contains(&m));
                    if x != y {
                        assert_eq!(m, 6 - b[j])
                    }
                }
                let k = r.below(STRIDE);
                let c = p.options(x, k);
                assert_eq!(c.actions[0], p.a.entry.act(&p.a.b, x, k));
                for (j, q) in p.a.b.ps.iter().enumerate() {
                    let mut best = f64::NEG_INFINITY;
                    let mut v = 0;
                    for &m in legal.as_slice().iter().rev() {
                        let score = q.raw(&C4, &x, m);
                        if score > best {
                            best = score;
                            v = m
                        }
                    }
                    assert_eq!(v, p.options_with(x, k, true, None).solos[j].0)
                }
                x = C4.play(&x, legal.as_slice()[r.below(legal.as_slice().len())])
            }
        }
    }
}
