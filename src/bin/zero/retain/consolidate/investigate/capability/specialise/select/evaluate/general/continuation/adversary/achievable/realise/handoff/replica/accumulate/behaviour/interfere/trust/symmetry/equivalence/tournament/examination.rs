use super::*;
use field::{contest, engine, finalists, openings, start, write, Engine, HEADER, PAIRS, QUALIFY};
use knotrail_zero::solve::Solver;
pub(super) fn rivals(d: &Dirs, threads: usize) {
    let all = openings();
    let xs = &all[QUALIFY..QUALIFY + PAIRS];
    let mut f = log(d, "rivals", HEADER);
    let plain = Engine::Classic(Player::rollout(100), false);
    for id in finalists(d) {
        let e = engine(d, &id);
        let ab = contest(&e, xs, threads, 244002, None, |x, _| opponent::choose(x));
        write(&mut f, &id, &e, "ab6", &ab);
        // Equal CPU allowance. A direct policy has no search to spend its surplus on.
        let timed = contest(&e, xs, threads, 244002, Some(0.001), |x, r| {
            plain.act(x, NONE, r, Some(cpu() + 0.001)).0
        });
        write(&mut f, &id, &e, "clock", &timed);
        if e.direct() {
            // Match conventional work to the CPU actually consumed in qualification.
            let warm = contest(&e, &all[..QUALIFY], threads, 244001, None, |x, r| {
                Player::rollout(100).choose(&C4, &x, r)
            });
            let cap = warm.time[0] / warm.calls[0] as f64;
            let matched = contest(&e, xs, threads, 244002, None, |x, r| {
                plain.act(x, NONE, r, Some(cpu() + cap)).0
            });
            write(&mut f, &id, &e, "calibrated", &matched);
        }
    }
}
const PER_CLASS: usize = 64;
fn verified(x: State, solver: &mut Solver) -> i8 {
    let z = solver.solve(&x).expect("unresolved game");
    assert_eq!(z, opponent::exact(x));
    z
}
fn best(x: State, solver: &mut Solver) -> (i8, u8) {
    let mut value = -2;
    let mut choices = 0;
    for &m in C4.moves(&x).as_slice() {
        let z = -verified(C4.play(&x, m), solver);
        if z > value {
            value = z;
            choices = 0
        }
        if z == value {
            choices |= 1 << m
        }
    }
    assert_eq!(value, verified(x, solver));
    (value, choices)
}
// Generate new games by sampling legal non-winning moves to ply 28.
// Exclude immediate wins, symmetry duplicates and single-action roots.
fn cases() -> Vec<(Vec<u8>, i8, u8)> {
    let mut out = vec![];
    let mut counts = [0; 3];
    let mut seen = HashSet::new();
    'attempt: for i in 0..100_000 {
        let mut r = Rng::of(244003, 7, i);
        let mut x = C4.start();
        let mut line = vec![];
        for _ in 0..28 {
            let mut moves = C4.moves(&x).as_slice().to_vec();
            moves.retain(|&m| C4.outcome(&C4.play(&x, m)).is_none());
            if moves.is_empty() {
                continue 'attempt;
            }
            let m = moves[r.below(moves.len())];
            line.push(m);
            x = C4.play(&x, m);
        }
        let legal = C4.moves(&x);
        if legal.n < 2
            || legal
                .as_slice()
                .iter()
                .any(|&m| C4.outcome(&C4.play(&x, m)).is_some())
            || !seen.insert(canonical(x))
        {
            continue;
        }
        let mut solver = Solver::new(C4, u64::MAX);
        let z = solver.solve(&x).unwrap();
        let n = &mut counts[(z + 1) as usize];
        if *n == PER_CLASS {
            continue;
        }
        let (v, mask) = best(x, &mut solver);
        assert_eq!(z, v);
        *n += 1;
        out.push((line, z, mask));
        if counts == [PER_CLASS; 3] {
            break;
        }
    }
    assert_eq!(counts, [PER_CLASS; 3]);
    out
}
pub(super) fn solve(d: &Dirs, threads: usize) {
    let cases = cases();
    let mut boards = log(d, "endgames", "line wdl correct_mask");
    for (line, z, mask) in &cases {
        let line = line
            .iter()
            .map(|m| char::from(b'1' + m))
            .collect::<String>();
        writeln!(boards, "{line} {z} {mask}").unwrap()
    }
    drop(boards);
    let xs = cases.iter().map(|q| q.0.clone()).collect::<Vec<_>>();
    let mut f = log(d, "perfect", HEADER);
    let mut a = log(
        d,
        "accuracy",
        "id correct nontrivial_correct nontrivial win_kept draw_kept moves",
    );
    for id in finalists(d) {
        let e = engine(d, &id);
        let mut correct = 0;
        let mut nontrivial = 0;
        let mut preserved = 0;
        let mut good = [0; 3];
        let mut moves = String::new();
        for (i, (line, z, mask)) in cases.iter().enumerate() {
            let x = start(line);
            let (m, _) = e.act(x, NONE, &mut Rng::of(244004, 1, (2 * i) as u64), None);
            moves.push(char::from(b'1' + m));
            let right = mask >> m & 1 != 0;
            correct += usize::from(right);
            good[(z + 1) as usize] += usize::from(right);
            if mask.count_ones() < C4.moves(&x).n as u32 {
                nontrivial += 1;
                preserved += usize::from(right)
            }
        }
        writeln!(
            a,
            "{id} {correct} {preserved} {nontrivial} {} {} {moves}",
            good[2], good[1]
        )
        .unwrap();
        let v = contest(&e, &xs, threads, 244004, None, |x, _| {
            let (_, mask) = best(x, &mut Solver::new(C4, u64::MAX));
            mask.trailing_zeros() as u8
        });
        for ((_, z, _), &pair) in cases.iter().zip(&v.pairs) {
            assert!(pair / 3 <= (*z + 1) as u8 && pair % 3 <= (1 - *z) as u8);
        }
        write(&mut f, &id, &e, "perfect", &v)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn endgame_crosscheck() {
        let mut rng = Rng::new(244052);
        let mut n = 0;
        for _ in 0..24 {
            let mut x = C4.start();
            while C4.ply(&x) < 32 {
                let open = C4
                    .moves(&x)
                    .as_slice()
                    .iter()
                    .copied()
                    .filter(|&m| C4.outcome(&C4.play(&x, m)).is_none())
                    .collect::<Vec<_>>();
                if open.is_empty() {
                    break;
                }
                x = C4.play(&x, open[rng.below(open.len())])
            }
            if C4.ply(&x) == 32 {
                assert_ne!(best(x, &mut Solver::new(C4, u64::MAX)).1, 0);
                n += 1
            }
        }
        assert!(n > 0);
    }
    #[test]
    fn opening_split_is_disjoint() {
        let xs = openings();
        assert!(xs.len() >= QUALIFY + PAIRS);
        let keys = xs
            .iter()
            .map(|x| canonical(start(x)))
            .collect::<HashSet<_>>();
        assert_eq!(keys.len(), xs.len())
    }
}
