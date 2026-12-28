//! Immutable policies supply demonstrations. Only a table over existing
//! actions survives compilation. Historical outcomes stay out of the router.
use super::*;
use std::collections::BTreeMap;
fn previous_run() -> Dirs {
    Dirs {
        work: "work/accumulate".into(),
        out: "results/accumulate".into(),
    }
}
fn ab() -> Plan {
    Plan::fixed(&[2, 3])
}
pub(super) fn choose(p: &Plan, c: &Options) -> Move {
    let n = p.0[c.key] as usize;
    if n < 5 {
        c.actions[n]
    } else {
        c.solos[n - 5]
    }
}
fn outside(s: u64, mut f: impl FnMut(&str, &dyn Fn(State, usize) -> Move)) {
    let others = ALL.into_iter().filter(|&t| t != s).collect::<Vec<_>>();
    for id in [2, 3] {
        for &t in &others {
            let q = PlayerSet::new(&parent(), t);
            f(&format!("{t}-{id}"), &|x, k| q.act(id, x, k))
        }
    }
}
fn confused(s: u64, bank: &Shared) -> Vec<State> {
    let mut xs = fit::roots(&bank.a.b, s);
    let mut rng = Rng::of(237000, s, 0);
    for i in 0..xs.len() {
        let j = i + rng.below(xs.len() - i);
        xs.swap(i, j)
    }
    let base = ab();
    xs.into_iter()
        .filter(|&x| {
            !prove(x, NONE, &mut 5_000_000, &|y, k| {
                base.act(&bank.options(y, k))
            })
            .unwrap()
        })
        .take(128)
        .collect()
}
// For each routing cell intersect all actions that reproduce its teacher's
// moves. Each incompatible default forces one edit. Controller identities
// may change, so every compiled plan must subsequently prove the win itself.
fn compile(rows: &[(Options, u8)]) -> Option<Vec<(usize, u8)>> {
    let mut masks = BTreeMap::new();
    for (c, m) in rows {
        let mut possible = 0u16;
        for (i, a) in c.actions.iter().chain(&c.solos).enumerate() {
            if a.0 == *m {
                possible |= 1 << i
            }
        }
        let e = masks.entry(c.key).or_insert(1023u16);
        *e &= possible;
        if *e == 0 {
            return None;
        }
    }
    let base = ab();
    Some(
        masks
            .into_iter()
            .filter(|&(k, v)| v & (1 << base.0[k]) == 0)
            .map(|(k, v)| (k, v.trailing_zeros() as u8))
            .collect(),
    )
}
fn apply_patch(base: Plan, patch: &[(usize, u8)]) -> Plan {
    let mut p = base;
    for &(k, v) in patch {
        assert!(v < 10);
        p.0[k] = v
    }
    p
}
fn one_catalogue(d: &Dirs, s: u64) {
    let bank = Shared::new(s);
    let roots = confused(s, &bank);
    assert_eq!(roots.len(), 128);
    let memo = RefCell::new(HashMap::new());
    let mut w = log(
        d,
        &format!("sources-{s}"),
        "id family name won unresolved expressible proved",
    );
    let mut record = log(d, &format!("patches-{s}"), "id root cells_actions");
    let mut idx = 0;
    let mut test = |family: usize, name: &str, act: &dyn Fn(State, usize) -> Move| {
        let (mut won, mut unresolved, mut expressible, mut proved) = (0, 0, 0, 0);
        for (j, &x) in roots.iter().enumerate() {
            let trace = RefCell::new(vec![]);
            let answer = prove(x, NONE, &mut 512, &|y, k| {
                let a = act(y, k);
                trace.borrow_mut().push((y, k, a.0));
                a
            });
            if answer.is_none() {
                unresolved += 1
            }
            if answer != Some(true) {
                continue;
            }
            won += 1;
            let opt = |y, k| {
                *memo
                    .borrow_mut()
                    .entry((y, k))
                    .or_insert_with(|| bank.options(y, k))
            };
            let rows: Vec<_> = trace
                .into_inner()
                .into_iter()
                .map(|(y, k, m)| (opt(y, k), m))
                .collect();
            let Some(patch) = compile(&rows) else {
                continue;
            };
            expressible += 1;
            if patch.is_empty() {
                continue;
            }
            let plan = apply_patch(ab(), &patch);
            if prove(x, NONE, &mut 512, &|y, k| choose(&plan, &opt(y, k))) != Some(true) {
                continue;
            }
            proved += 1;
            write!(record, "{idx} {j}").unwrap();
            for (k, v) in patch {
                write!(record, " {k} {v}").unwrap()
            }
            writeln!(record).unwrap();
        }
        writeln!(
            w,
            "{idx} {family} {name} {won} {unresolved} {expressible} {proved}"
        )
        .unwrap();
        idx += 1;
    };
    outside(s, |name, act| test(6, name, act));
    inventory::visit(s, &mut |f, kind, id, act| {
        test(f, &format!("{kind}-{id}"), act)
    });
    assert_eq!(idx, 906);
    println!("catalogue {s} finished")
}
pub(super) fn catalogue(d: &Dirs, threads: usize) {
    par::map(&ALL, threads, |_, &s| one_catalogue(d, s));
}
type Patch = Vec<(usize, u8)>;
fn delta(p: &Plan, base: &Plan) -> Patch {
    p.0.iter()
        .enumerate()
        .filter_map(|(i, &v)| (v != base.0[i]).then_some((i, v)))
        .collect()
}
fn encode_plan(p: &Plan) -> String {
    let xs = delta(p, &ab());
    assert_eq!(apply_patch(ab(), &xs).0, p.0);
    if xs.is_empty() {
        return "-".into();
    }
    xs.iter()
        .map(|(k, v)| format!("{k}.{v}"))
        .collect::<Vec<_>>()
        .join(",")
}
fn decode_plan(text: &str) -> Plan {
    if text == "-" {
        return ab();
    }
    let xs = text
        .split(',')
        .map(|e| {
            let (k, v) = e.split_once('.').unwrap();
            (k.parse().unwrap(), v.parse().unwrap())
        })
        .collect::<Vec<_>>();
    let p = apply_patch(ab(), &xs);
    assert_eq!(encode_plan(&p), text);
    p
}
pub(super) mod interfere;
mod organise;
pub(super) fn organise(d: &Dirs, threads: usize) {
    par::map(&ALL, threads, |_, &s| organise::one(d, s));
}
mod qualify;
pub(super) use qualify::{compare, qualify};
fn bank(s: u64) -> Shared {
    portable::load_bank(&format!("results/accumulate/players/{s}.zero"))
}
fn tables(d: &Dirs, s: u64) -> Vec<(String, usize, Plan)> {
    fs::read_to_string(format!("{}/tables-{s}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
        .map(|row| {
            let mut items = row.split_whitespace();
            let name = items.next().unwrap().to_owned();
            let step = items.next().unwrap().parse().unwrap();
            let p = decode_plan(items.nth(1).unwrap());
            (name, step, p)
        })
        .collect()
}
fn endpoint(xs: &[(String, usize, Plan)], name: &str) -> Plan {
    xs.iter()
        .find(|(id, n, _)| id == name && *n == 0)
        .expect("unknown endpoint")
        .2
}
pub(super) fn recommend(d: &Dirs, args: &[String]) {
    let s = arg(args, "history", 101u64);
    let file = arg(args, "file", format!("results/accumulate/players/{s}.zero"));
    let p = portable::load_bank(&file);
    let arm = arg(args, "arm", String::from("archive"));
    let plan = match arg(args, "delta", String::new()).as_str() {
        "" => endpoint(&tables(d, s), &arm),
        text => decode_plan(text.strip_prefix("v1/").expect("expected v1/")),
    };
    let mut x = C4.start();
    let mut owner = NONE;
    for c in arg(args, "start", String::new()).bytes() {
        x = portable::apply(x, portable::column(c))
    }
    for c in arg(args, "replies", String::new()).bytes() {
        assert!(C4.outcome(&x).is_none());
        let (m, k) = plan.act(&p.options(x, owner));
        owner = k;
        x = portable::apply(portable::apply(x, m), portable::column(c));
    }
    assert!(C4.outcome(&x).is_none());
    let (m, k) = plan.act(&p.options(x, owner));
    println!("move {} owner {k}", m + 1)
}
#[cfg(test)]
mod tests {
    use super::*;
    fn opts(k: usize) -> Options {
        Options {
            key: k,
            actions: [(0, 0); 5],
            solos: std::array::from_fn(|i| ((i + 1) as u8, i)),
        }
    }
    #[test]
    fn compile_keeps_unaffected_cells_and_intersects_constraints() {
        let a = opts(30);
        let b = opts(52);
        let r = compile(&[(a, 4), (a, 4), (b, 0)]).unwrap();
        assert_eq!(r, vec![(30, 8)]);
        assert!(compile(&[(a, 4), (a, 2)]).is_none());
        assert!(compile(&[(a, 6)]).is_none());
        let p = apply_patch(ab(), &r);
        assert_eq!(p.act(&a), (4, 3));
        assert_eq!(p.act(&b), ab().act(&b));
    }
    #[test]
    fn deltas_rebuild_every_action() {
        let mut p = ab();
        for (j, v) in p.0.iter_mut().enumerate() {
            *v = (j % 10) as u8
        }
        assert_eq!(decode_plan(&encode_plan(&p)).0, p.0);
        assert_eq!(decode_plan("-").0, ab().0);
    }
    #[test]
    #[should_panic]
    fn reject_duplicate_cells() {
        decode_plan("1.5,1.6");
    }
}
