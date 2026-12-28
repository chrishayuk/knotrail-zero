//! Only previously sampled teacher roots. No external reference labels.
use super::*;
pub(super) fn roots(b: &Bank, s: u64) -> Vec<State> {
    let (xs, mut seen) = learn::panel(b, s);
    let mut out: Vec<_> = xs.into_iter().map(|p| p.0).collect();
    let path = format!("work/specialise/teacher-{s}-500/boards");
    for l in fs::read_to_string(path).unwrap().lines() {
        let (m, t) = l.split_once(' ').unwrap();
        let x = State {
            mine: m.parse().unwrap(),
            theirs: t.parse().unwrap(),
        };
        if !seen.insert(canonical(x)) {
            continue;
        }
        let mut eligible = false;
        for i in 0..5 {
            let (z, n, _) = verify_with_limit(x, |_, r| b.dict.choose(&C4, &r, i), 512);
            if z == 'W' && n > 1 {
                eligible = true;
                break;
            }
        }
        if eligible {
            out.push(x)
        }
        if out.len() == 3072 {
            break;
        }
    }
    out
}
pub(super) struct Trial<'a> {
    pub(super) p: &'a Shared,
    pub(super) memo: RefCell<HashMap<(State, usize), Options>>,
}
#[derive(Clone)]
pub(super) struct Trace {
    pub(super) won: bool,
    pub(super) cells: BTreeSet<usize>,
}
impl Trial<'_> {
    pub(super) fn check(&self, x: State, plan: &Plan) -> Trace {
        let cells = RefCell::new(BTreeSet::new());
        let won = prove(x, NONE, &mut 5_000_000, &|y, k| {
            let c = *self
                .memo
                .borrow_mut()
                .entry((y, k))
                .or_insert_with(|| self.p.options(y, k));
            cells.borrow_mut().insert(c.key);
            plan.act(&c)
        })
        .unwrap();
        Trace {
            won,
            cells: cells.into_inner(),
        }
    }
}
pub(super) enum Change {
    Set(usize, u8),
    Whole(Box<Plan>),
}
pub(super) fn edits(trial: &Trial, s: u64) -> Vec<Change> {
    let mut keys = BTreeSet::new();
    for c in trial.memo.borrow().values() {
        for i in 1..=4 {
            if c.actions[i] != c.actions[0] {
                keys.insert((c.key, i as u8));
                keys.insert((c.key, 0));
            }
        }
    }
    let mut out = vec![];
    for order in [&[2u8, 3][..], &[1, 2, 3], &[2, 3, 1], &[1], &[2], &[3]] {
        out.push(Change::Whole(Box::new(Plan::fixed(order))))
    }
    let mut old = Plan::fixed(&[]);
    old.0.fill(OLD);
    out.push(Change::Whole(Box::new(old)));
    let mut rng = Rng::of(236100, s, 0);
    let mut v: Vec<_> = keys.into_iter().collect();
    assert!(!v.is_empty());
    while out.len() < 500 {
        for i in 0..v.len() {
            let j = i + rng.below(v.len() - i);
            v.swap(i, j)
        }
        out.extend(
            v.iter()
                .take(500 - out.len())
                .map(|&(k, j)| Change::Set(k, j)),
        )
    }
    out
}
fn count(w: &[Trace]) -> usize {
    w.iter().filter(|r| r.won).count()
}
fn one(d: &Dirs, s: u64) {
    let p = Shared::new(s);
    let b = &p.a.b;
    let roots = roots(b, s);
    let trial = Trial {
        p: &p,
        memo: RefCell::new(HashMap::new()),
    };
    let initial = Plan::fixed(&[]);
    let entry: Vec<_> = roots.iter().map(|&x| trial.check(x, &initial)).collect();
    let old: Vec<_> = roots
        .iter()
        .map(|&x| prove(x, NONE, &mut 5_000_000, &|y, k| Rule::base().act(b, y, k)).unwrap())
        .collect();
    let ps = PlayerSet::new(&parent(), s);
    for (&(x, k), c) in trial.memo.borrow().iter() {
        for i in 0..4 {
            assert_eq!(c.actions[i], ps.act(i, x, k))
        }
        assert_eq!(c.actions[4], Rule::base().act(b, x, k))
    }
    let changes = edits(&trial, s);
    let mut w=log(d,&format!("train-{s}"),"arm trial cell action changed_roots gained lost accepted published total retained_entry retained_old");
    let mut size = log(
        d,
        &format!("size-{s}"),
        "roots entry old states dict_bytes extra_bytes plan_bytes enabled",
    );
    writeln!(
        size,
        "{} {} {} {} {} {} {} {}",
        roots.len(),
        count(&entry),
        old.iter().filter(|&&v| v).count(),
        trial.memo.borrow().len(),
        b.dict.bytes(),
        p.overhead(),
        CELLS,
        p.extra.iter().flatten().count()
    )
    .unwrap();
    for arm in ["strict", "free"] {
        let mut state = initial;
        let mut current = entry.clone();
        let mut published = 0;
        for (index, change) in changes.iter().enumerate() {
            let mut next = state;
            let (cell, action) = match change {
                Change::Whole(plan) => {
                    next = **plan;
                    (CELLS, index + 1)
                }
                Change::Set(k, j) => {
                    next.0[*k] = *j;
                    (*k, *j as usize)
                }
            };
            let changed: Vec<bool> = next.0.iter().zip(&state.0).map(|(a, b)| a != b).collect();
            let mut patch = Vec::new();
            let (mut gained, mut lost) = (0, 0);
            for (i, t) in current.iter().enumerate() {
                if t.cells.iter().any(|&k| changed[k]) {
                    let new = trial.check(roots[i], &next);
                    gained += usize::from(!t.won && new.won);
                    lost += usize::from(t.won && !new.won);
                    patch.push((i, new))
                }
            }
            let n = patch.len();
            let accept = gained > lost && (arm == "free" || lost == 0);
            if accept {
                state = next;
                published += 1;
                for (i, row) in patch {
                    current[i] = row
                }
                state.save(d, s, &format!("{arm}-accepted-{published}"));
            }
            let step = index + 1;
            let kept = |i: usize| current[i].won;
            let retained = entry
                .iter()
                .enumerate()
                .filter(|(i, t)| t.won && kept(*i))
                .count();
            let original = old
                .iter()
                .enumerate()
                .filter(|(i, t)| **t && kept(*i))
                .count();
            writeln!(w,"{arm} {step} {cell} {action} {n} {gained} {lost} {} {published} {} {retained} {original}",usize::from(accept),count(&current)).unwrap();
            if [10, 100, 500].contains(&step) {
                for (i, &root) in roots.iter().enumerate() {
                    assert_eq!(
                        current[i].won,
                        stamp(root, |y, k| state.act(&p.options(y, k)))
                    )
                }
                let name = format!("{arm}-{step}");
                state.save(d, s, &name);
                assert_eq!(state.0, Plan::read(d, s, &name).0)
            }
        }
        println!(
            "{s} {arm} {published} accepted with {} of {}",
            count(&current),
            roots.len()
        )
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    par::map(&ALL, threads, |_, &s| one(d, s));
}
