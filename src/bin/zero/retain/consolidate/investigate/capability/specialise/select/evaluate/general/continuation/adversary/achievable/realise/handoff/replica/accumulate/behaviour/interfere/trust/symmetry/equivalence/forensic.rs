//! One legal refutation is a hitting set for any one-decision repair.
//! Preserve the selected source separately from the incoming controller.
use super::*;
#[derive(Clone, Copy)]
struct Decision {
    c: Options,
    m: u8,
    owner: usize,
    route: u8,
}
struct Replay {
    p: Shared,
    base: Plan,
    memo: RefCell<HashMap<(State, usize, bool), Decision>>,
}
impl Replay {
    fn new(s: u64) -> Self {
        Self {
            p: bank(s),
            base: ab(),
            memo: RefCell::new(HashMap::new()),
        }
    }
    fn get(&self, x: State, k: usize, arm: u8) -> Decision {
        let y = if arm == 2 { reflect(x) } else { x };
        let mut d = *self
            .memo
            .borrow_mut()
            .entry((y, k, arm != 0))
            .or_insert_with(|| {
                let c = if arm == 0 {
                    self.p.options(y, k)
                } else {
                    shared(&self.p, y, k)
                };
                let (m, owner) = self.base.act(&c);
                Decision {
                    c,
                    m,
                    owner,
                    route: self.base.0[c.key],
                }
            });
        if arm == 2 {
            d.m = 6 - d.m;
            for v in d.c.actions.iter_mut().chain(d.c.solos.iter_mut()) {
                v.0 = 6 - v.0
            }
        }
        d
    }
    fn act(&self, x: State, k: usize, arm: u8) -> Move {
        let q = self.get(x, k, arm);
        (q.m, q.owner)
    }
    fn wins(&self, x: State, arm: u8) -> bool {
        stamp(x, |y, k| self.act(y, k, arm))
    }
    // Existential choice between direct policies at our turns. Opponent is universal.
    fn oracle(&self, x: State, k: usize, memo: &mut HashMap<(State, usize), bool>) -> bool {
        if let Some(v) = memo.get(&(x, k)) {
            return *v;
        }
        let a = self.act(x, k, 1);
        let b = self.act(x, k, 0);
        let valid = |(m, j): Move, memo: &mut HashMap<_, _>| {
            let t = C4.play(&x, m);
            if let Some(v) = C4.outcome(&t) {
                return v < 0.;
            }
            C4.moves(&t).as_slice().iter().all(|&r| {
                let y = C4.play(&t, r);
                C4.outcome(&y).is_none() && self.oracle(y, j, memo)
            })
        };
        let v = valid(a, memo) || (a != b && valid(b, memo));
        memo.insert((x, k), v);
        v
    }
    fn refutation(&self, x: State, loser: u8) -> Vec<(State, usize)> {
        let mut line = vec![];
        let (mut y, mut k) = (x, NONE);
        loop {
            line.push((y, k));
            let (m, j) = self.act(y, k, loser);
            let t = C4.play(&y, m);
            if let Some(v) = C4.outcome(&t) {
                assert!(v >= 0.);
                break;
            }
            y = C4
                .moves(&t)
                .as_slice()
                .iter()
                .map(|&m| C4.play(&t, m))
                .find(|&u| {
                    C4.outcome(&u).is_some()
                        || !prove(u, j, &mut 5_000_000, &|z, c| self.act(z, c, loser)).unwrap()
                })
                .unwrap();
            if C4.outcome(&y).is_some() {
                break;
            }
            k = j;
        }
        line
    }
    fn explain(&self, x: State, i: usize, kind: &str, out: &mut File) {
        let (bad, good) = match kind {
            "loss" => (1, 0),
            "mirror" => (2, 1),
            _ => (0, 1),
        };
        let line = self.refutation(x, bad);
        // A single override elsewhere cannot affect this losing line.
        let repair = |owner_only: bool| {
            line.iter().any(|&(y, k)| {
                let v = self.act(y, k, good);
                let u = self.act(y, k, bad);
                if u == v || owner_only && u.0 != v.0 {
                    return false;
                }
                stamp(x, |z, j| {
                    if (z, j) == (y, k) {
                        v
                    } else {
                        self.act(z, j, bad)
                    }
                })
            })
        };
        let single = repair(false);
        let identity = single && repair(true);
        let mut j = NONE;
        let mut source_difference = 0;
        for (depth, &(y, k)) in line.iter().enumerate() {
            let l = self.get(y, k, bad);
            let w = self.get(y, j, good);
            if l.m == w.m {
                source_difference += usize::from(l.owner != w.owner);
                j = w.owner;
                continue;
            }
            let same = self.get(y, j, bad);
            let available = |d: Decision| d.c.actions.iter().chain(&d.c.solos).any(|q| q.0 == w.m);
            let native = self.get(y, j, 0);
            let reversed = self.p.options(reflect(y), j);
            let mut imported = false;
            let mut compromise = false;
            let mut retained = false;
            for a in 0..5 {
                if w.c.solos[a].0 != w.m {
                    continue;
                }
                let old = native.c.solos[a].0;
                let flip = 6 - reversed.solos[a].0;
                retained |= w.m == old;
                imported |= w.m != old && w.m == flip;
                compromise |= w.m != old && w.m != flip;
            }
            let direct = stamp(x, |z, u| {
                if (z, u) == (y, k) {
                    (w.m, w.owner)
                } else {
                    self.act(z, u, bad)
                }
            });
            let flags = [
                available(l),
                available(same),
                same.m == w.m,
                same.c.key == w.c.key,
                same.c.solos == w.c.solos,
                same.c.actions[0].0 == w.c.actions[0].0,
                retained,
                imported,
                compromise,
                direct,
                single,
                identity,
            ];
            writeln!(
                out,
                "{kind} {i} {} {} {} {} {} {} {} {k} {j} {} {} {source_difference} {}",
                depth + 1,
                l.c.key,
                w.c.key,
                l.route,
                w.route,
                l.m,
                w.m,
                l.owner,
                w.owner,
                flags.map(|z| usize::from(z).to_string()).join(" ")
            )
            .unwrap();
            return;
        }
        unreachable!("a winning policy followed a refutation")
    }
}
pub(super) fn run(d: &Dirs, s: u64, xs: &[State]) {
    let r = Replay::new(s);
    let mut out=log(d,&format!("cases-{s}"),"kind root decision bad_cell good_cell bad_route good_route bad_move good_move bad_in good_in bad_out good_out owner_drift offered offered_aligned owner_aligns same_cell same_five same_entry native imported compromise direct single owner_only");
    let mut totals = [0usize; 9];
    for (i, &x) in xs.iter().enumerate() {
        r.memo.borrow_mut().clear();
        let a = r.wins(x, 0);
        let b = r.wins(x, 1);
        let m = r.wins(x, 2);
        let y = r.wins(reflect(x), 0);
        let oracle = a || b || r.oracle(x, NONE, &mut HashMap::new());
        for (n, v) in totals.iter_mut().zip([
            a,
            b,
            a && b,
            a || b,
            oracle,
            b && !a && !y,
            a && !b,
            b && !m,
            b && m,
        ]) {
            *n += usize::from(v)
        }
        if a && !b {
            r.explain(x, i, "loss", &mut out)
        }
        if b && !a {
            r.explain(x, i, if y { "reflection" } else { "beyond" }, &mut out)
        }
        if b && !m {
            r.explain(x, i, "mirror", &mut out)
        }
    }
    let mut f = log(
        d,
        &format!("oracle-{s}"),
        "ab shared both union oracle beyond loss mirror_loss both_shared",
    );
    writeln!(f, "{}", totals.map(|n| n.to_string()).join(" ")).unwrap();
    println!("replayed {s}")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn switching_contains_both_fixed_policies() {
        let r = Replay::new(1);
        let mut rng = Rng::of(241201, 0, 0);
        let mut w = [false; 2];
        for _ in 0..32 {
            let mut x = C4.start();
            loop {
                let legal = C4.moves(&x);
                let y = C4.play(&x, legal.as_slice()[rng.below(legal.as_slice().len())]);
                if C4.outcome(&y).is_some() {
                    break;
                }
                x = y;
            }
            let o = r.oracle(x, NONE, &mut HashMap::new());
            w[usize::from(o)] = true;
            assert!(o || (!r.wins(x, 0) && !r.wins(x, 1)));
        }
        assert_eq!(w, [true, true]);
    }
}

// Spent SYMMETRY panel 3, index 112. Added after freezing the study.
// At the root both orientations pick the same column. Carrying the other
// specialist forward changes a later decision and defeats every defence.
#[cfg(test)]
#[test]
fn equal_move_different_controller_changes_the_guarantee() {
    let r = Replay::new(1);
    let x = State {
        mine: 35185113178120,
        theirs: 154618825845,
    };
    let actual = r.act(x, NONE, 2);
    let replacement = r.act(x, NONE, 1);
    assert_eq!(actual.0, replacement.0);
    assert_eq!((actual.1, replacement.1), (1, 0));
    assert!(!r.wins(x, 2));
    assert!(r.wins(x, 1));
    assert!(stamp(x, |z, k| {
        let (m, j) = r.act(z, k, 2);
        (m, if z == x { replacement.1 } else { j })
    }));
}
