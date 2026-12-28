//! Follow one refutation per failed root. Remain outside the bank's
//! winning region once it has been left. Resolve legal moves only here.
use super::*;
use knotrail_zero::solve::Solver;
use std::collections::BTreeMap;
fn inspect(
    a: &Suite,
    l: &Learned,
    x: State,
) -> Option<(&'static str, usize, usize, bool, bool, bool)> {
    let act = |r, k| l.act(a, r, k, FULL);
    let win = |s, k| prove(s, k, &mut 5_000_000, &act).unwrap();
    if win(x, NONE) {
        return None;
    }
    let mut viable = oracle::ceiling(&a.bank.dict, x).1;
    let mut loss = 0;
    let mut solver = Solver::new(C4, 4_000_000);
    let mut current = x;
    let mut memory = NONE;
    let (mut fixed, mut redirect) = (false, false);
    for turn in 1..=21 {
        let (action, next) = act(current, memory);
        let t = C4.play(&current, action);
        let preserves = viable && panels::acceptable(&a.bank, current, action);
        if viable && !preserves {
            loss = turn;
            let options = a.bank.choices(current);
            fixed = oracle::ceiling(&a.bank.dict, current).0 != 0;
            let old = a.bank.old.select(&a.bank.dict, &C4, &current);
            assert!(options
                .iter()
                .any(|c| c.m != action && panels::acceptable(&a.bank, current, c.m)));
            redirect = options.iter().filter(|c| c.m != action).any(|c| {
                let k = l.next(c, memory, old, FULL);
                prove(current, memory, &mut 5_000_000, &|s, j| {
                    if s == current {
                        (c.m, k)
                    } else {
                        act(s, j)
                    }
                })
                .unwrap()
            });
        }
        if !preserves && solver.solve(&t).expect("solver budget") != -1 {
            let legal_win = |m| {
                solver
                    .solve(&C4.play(&current, m))
                    .expect("alternative budget")
                    == -1
            };
            let alternative = a.bank.choices(current).iter().map(|c| c.m).any(legal_win);
            assert!(
                alternative
                    || C4
                        .moves(&current)
                        .as_slice()
                        .iter()
                        .any(|&m| solver.solve(&C4.play(&current, m)).unwrap() == -1)
            );
            let class = if loss == turn {
                "selection"
            } else if loss == 0 {
                "outside_at_root"
            } else {
                "earlier_exit"
            };
            return Some((class, loss, turn, alternative, fixed, redirect));
        }
        // The move still wins with unrestricted actions. Choose a reply
        // defeating this deployment, or all specialists when possible.
        let u = C4
            .moves(&t)
            .as_slice()
            .iter()
            .map(|&m| C4.play(&t, m))
            .find(|&s| {
                if preserves {
                    !win(s, next)
                } else {
                    !oracle::ceiling(&a.bank.dict, s).1
                }
            })
            .expect("refuting reply");
        assert!(C4.outcome(&u).is_none());
        current = u;
        memory = next;
        viable = preserves
    }
    unreachable!()
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let mut seen = exclusion();
    let mut f=log(d,"diagnosis","panel seed status first_bank_exit legal_loss other_winning_proposal fixed_wins_at_exit one_redirect count");
    let mut total = 0;
    for (idx, key) in fs::read_to_string("results/continue/streams.txt")
        .unwrap()
        .split_whitespace()
        .enumerate()
    {
        let roots = draw(&mut seen, key.parse().unwrap(), threads);
        let mut ids = BufWriter::new(fs::File::create(format!("{}/prior-{idx}", d.work)).unwrap());
        for x in &roots {
            writeln!(ids, "{} {}", x.mine, x.theirs).unwrap()
        }
        let mut failures = 0;
        for seed in ALL {
            let a = Suite::new(&previous(), seed);
            let l = Learned::load(&path(&prior_run(), "middle", seed, 1000), a.bank.width());
            let mut groups = BTreeMap::new();
            for row in par::map(&roots, threads, |_, &x| inspect(&a, &l, x))
                .into_iter()
                .flatten()
            {
                *groups.entry(row).or_insert(0) += 1;
                failures += 1;
                total += usize::from(row.1 > 0)
            }
            for ((class, exit, legal, other, fixed, redirect), n) in groups {
                writeln!(
                    f,
                    "{} {seed} {class} {exit} {legal} {} {} {} {n}",
                    ["A", "B"][idx],
                    u8::from(other),
                    u8::from(fixed),
                    u8::from(redirect)
                )
                .unwrap()
            }
            f.flush().unwrap()
        }
        assert_eq!(failures, [3448, 3424][idx]);
        println!("verified {failures} failures")
    }
    assert_eq!(total, 380)
}
// Follow the same deterministic witness to the first repertoire exit.
// Enumerate every distinct proposal, including the actually played one.
// A root intervention matches the exact board AND incoming memory.
fn detail(a: &Suite, l: &Learned, x: State) -> Option<(&'static str, [usize; 8])> {
    if !oracle::ceiling(&a.bank.dict, x).1 {
        return None;
    }
    let (class, depth, _, _, _, local) = inspect(a, l, x)?;
    assert!(depth > 0);
    let act = |r, k| l.act(a, r, k, FULL);
    let (mut at, mut memory) = (x, NONE);
    for _ in 1..depth {
        let (action, owner) = act(at, memory);
        let t = C4.play(&at, action);
        at = C4
            .moves(&t)
            .as_slice()
            .iter()
            .map(|&r| C4.play(&t, r))
            .find(|&u| !prove(u, owner, &mut 5_000_000, &act).unwrap())
            .unwrap();
        memory = owner;
    }
    let (selected, _) = act(at, memory);
    let original = a.bank.old.select(&a.bank.dict, &C4, &at);
    let mut solver = Solver::new(C4, 4_000_000);
    let mut counts = [1, usize::from(local), 0, 0, 0, 0, 0, 0];
    for c in a.bank.choices(at) {
        let theoretical = solver.solve(&C4.play(&at, c.m)).expect("proposal budget") == -1;
        let achievable = panels::acceptable(&a.bank, at, c.m);
        assert!(!achievable || theoretical);
        let out = (c.m, l.next(&c, memory, original, FULL));
        let changed = |s, k| {
            if s == at && k == memory {
                out
            } else {
                act(s, k)
            }
        };
        let here = achievable && prove(at, memory, &mut 5_000_000, &changed).unwrap();
        let root = here && prove(x, NONE, &mut 5_000_000, &changed).unwrap();
        if selected == c.m {
            assert!(!achievable);
            assert_eq!(theoretical, class == "earlier_exit");
        }
        counts[2] |= usize::from(root);
        for (i, v) in [true, theoretical, achievable, here, root]
            .into_iter()
            .enumerate()
        {
            counts[i + 3] += usize::from(v)
        }
    }
    assert_eq!(local, counts[6] > 0);
    Some((class, counts))
}
pub(super) fn replay(d: &Dirs, threads: usize) {
    let mut out=log(d,"interventions","panel seed category cases local_rescues root_rescues proposals theoretically_winning bank_winning direct_winning root_winning");
    for idx in 0..2 {
        let xs: Vec<_> = fs::read_to_string(format!("{}/prior-{idx}", d.work))
            .unwrap()
            .lines()
            .map(|l| {
                let (a, b) = l.split_once(' ').unwrap();
                State {
                    mine: a.parse().unwrap(),
                    theirs: b.parse().unwrap(),
                }
            })
            .collect();
        assert_eq!(xs.len(), 600);
        for s in ALL {
            let a = Suite::new(&previous(), s);
            let l = Learned::load(&path(&prior_run(), "middle", s, 1000), a.bank.width());
            let mut counts = BTreeMap::new();
            for (kind, v) in par::map(&xs, threads, |_, &x| detail(&a, &l, x))
                .into_iter()
                .flatten()
            {
                let sums = counts.entry(kind).or_insert([0; 8]);
                for (sum, n) in sums.iter_mut().zip(v) {
                    *sum += n
                }
            }
            for (kind, v) in counts {
                writeln!(
                    out,
                    "{} {s} {kind} {}",
                    ["A", "B"][idx],
                    v.map(|n| n.to_string()).join(" ")
                )
                .unwrap()
            }
        }
    }
}
