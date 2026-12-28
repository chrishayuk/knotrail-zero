//! Evidence from self-play roots only. A proof is a graph of actual legal
//! replies. A term is causal here only when a fresh intervention changes it.
use super::*;
use knotrail_zero::policy::{cell_of, fits};
use std::collections::BTreeSet;

pub(super) fn groups(d: &Dirs, seed: u64) -> Vec<Set> {
    let mut data = Vec::new();
    for row in fs::read_to_string(format!("{}/sets-{seed}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let f: Vec<_> = row.split_whitespace().collect();
        if f[0] != "100" {
            continue;
        }
        let state = |i: usize| State {
            mine: f[i].parse().unwrap(),
            theirs: f[i + 1].parse().unwrap(),
        };
        let i = f[1].parse::<usize>().unwrap();
        if data.len() == i {
            data.push(Set {
                root: state(3),
                states: vec![],
                line: f[5].into(),
            })
        }
        assert_eq!(data[i].root, state(3));
        data[i].states.push(state(6));
    }
    data
}
// Store all distinct choices made when playing the successful patch,
// including the alternatives reached after a corrected earlier choice.
fn trace(out: &mut impl Write, id: usize, set: &Set, base: &Player, old: &Player) {
    let decisions = RefCell::new(BTreeSet::new());
    let (z, _, _) = verify(set.root, |_, s| {
        let chosen = pick(if set.states.contains(&s) { old } else { base }, s);
        decisions.borrow_mut().insert((s, chosen));
        chosen
    });
    assert_eq!(z, 'W');
    let decisions = decisions.into_inner();
    let reachable: HashSet<_> = decisions.iter().map(|x| x.0).collect();
    assert!(set.states.iter().all(|s| reachable.contains(s)));
    for (s, m) in decisions {
        let t = C4.play(&s, m);
        if C4.outcome(&t).is_some() {
            writeln!(out, "{id} {} {} {m} - - -", s.mine, s.theirs).unwrap();
        } else {
            for &reply in C4.moves(&t).as_slice() {
                let u = C4.play(&t, reply);
                assert!(reachable.contains(&u));
                writeln!(
                    out,
                    "{id} {} {} {m} {reply} {} {}",
                    s.mine, s.theirs, u.mine, u.theirs
                )
                .unwrap();
            }
        }
    }
}
pub(super) fn run(d: &Dirs, seed: u64) {
    let path = folder(d, seed);
    let sets = groups(d, seed);
    let base = read(&path, 100, "sleep");
    let joint = read(&path, 100, "joint");
    let old = direct(&read(&pairs(d, seed), 0, "slow").policy);
    let frozen = direct(&base.policy);
    let learned = direct(&joint.policy);
    let mut proof = log(
        d,
        &format!("edges-{seed}"),
        "group mine theirs action defence next_mine next_theirs",
    );
    let mut outcomes = log(
        d,
        &format!("outcomes-{seed}"),
        "group method members agreed guarantee calls witness restricted",
    );
    let mut terms = log(
        d,
        &format!("terms-{seed}"),
        "term born before after template",
    );
    let mut activity = log(
        d,
        &format!("influence-{seed}"),
        "mine theirs target rival term sign",
    );
    let mut effects = log(
        d,
        &format!("effects-{seed}"),
        "term intervention group before after refutation",
    );
    let mut unique = BTreeSet::new();
    let mut wins = vec![];
    for (id, set) in sets.iter().enumerate() {
        trace(&mut proof, id, set, &frozen, &old);
        unique.extend(set.states.iter().copied());
        wins.push(check(&learned, set.root).0);
    }
    for method in fit::SHORT.into_iter().chain(["sleep", "reference"]) {
        let p = direct(&read(&path, 100, method).policy);
        for (id, set) in sets.iter().enumerate() {
            let agree = set
                .states
                .iter()
                .filter(|&&s| pick(&p, s) == pick(&old, s))
                .count();
            let (z, calls, line) = check(&p, set.root);
            let (restricted, _, _) = verify(set.root, |_, s| {
                pick(if set.states.contains(&s) { &p } else { &frozen }, s)
            });
            if agree == set.states.len() {
                assert_eq!(restricted, 'W')
            }
            writeln!(
                outcomes,
                "{id} {method} {} {agree} {z} {calls} {line} {restricted}",
                set.states.len()
            )
            .unwrap();
        }
    }
    for s in unique {
        let target = pick(&old, s);
        let mv = C4.moves(&s);
        let Some(&rival) = mv
            .as_slice()
            .iter()
            .filter(|&&x| x != target)
            .max_by(|&&a, &&b| {
                joint
                    .policy
                    .raw(&C4, &s, a)
                    .total_cmp(&joint.policy.raw(&C4, &s, b))
            })
        else {
            unreachable!()
        };
        for (i, t) in joint.policy.terms.iter().enumerate() {
            let hit = |m| {
                let (x, y) = cell_of(&C4, C4.landing(&s, m));
                i32::from(fits(&C4, &t.template, &s, x, y))
            };
            let sign = hit(target) - hit(rival);
            if sign != 0 {
                writeln!(
                    activity,
                    "{} {} {target} {rival} {i} {sign}",
                    s.mine, s.theirs
                )
                .unwrap()
            }
        }
    }
    for (i, t) in joint.policy.terms.iter().enumerate() {
        let previous = &base.policy.terms[i];
        assert_eq!(t.template, previous.template);
        let def = t
            .template
            .preds
            .iter()
            .map(|p| format!("{},{},{}", p.dy, p.dx, p.mask))
            .collect::<Vec<_>>()
            .join("/");
        writeln!(
            terms,
            "{i} {} {} {} {def}",
            t.born, previous.weight, t.weight
        )
        .unwrap();
        for (label, value) in [("zero", 0.), ("revert", previous.weight)] {
            if value == t.weight {
                continue;
            }
            let mut changed = joint.policy.clone();
            changed.terms[i].weight = value;
            let p = direct(&changed);
            let choose = memo(&p);
            for (id, set) in sets.iter().enumerate() {
                let (z, _, line) = verify(set.root, |_, s| choose(s));
                assert_ne!(z, '?');
                if z != wins[id] {
                    writeln!(effects, "{i} {label} {id} {} {z} {line}", wins[id]).unwrap()
                }
            }
        }
    }
}
