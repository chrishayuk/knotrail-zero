use super::*;
#[derive(Default)]
struct Witness {
    wins: BTreeSet<usize>,
    losses: BTreeSet<usize>,
    strict_win: bool,
    strict_loss: bool,
}
fn visit(line: &[usize], lab: &Lab, a: &Plan, b: &Plan) -> (usize, usize) {
    line.iter()
        .copied()
        .enumerate()
        .find(|&(_, i)| {
            let c = lab.node(i).c;
            a.act(&c) != b.act(&c)
        })
        .unwrap()
}
fn bits(m: Move) -> usize {
    m.0 as usize * 6 + m.1
}
pub(super) fn run(d: &Dirs, s: u64) {
    let lab = Lab::new(s);
    let old = fs::read_to_string(format!("results/behaviour/trials-{s}.txt")).unwrap();
    let trials = old
        .lines()
        .filter(|r| r.starts_with("archive "))
        .collect::<Vec<_>>();
    assert_eq!(trials.len(), lab.patches.len());
    let mut plan = ab();
    let mut current: Vec<_> = lab.xs.iter().map(|&x| lab.trace(x, &plan)).collect();
    let mut report=log(d,&format!("map-{s}"),"trial cells checked changed gains losses accepted collisions strict_collisions shared_witnesses loss_open loss_later owner_only single_break downstream rescue_one damaged_on_shared damaged_on_strict");
    let mut flow = scratch(d, s, "effects");
    let mut probes = scratch(d, s, "probes");
    writeln!(
        flow,
        "trial root before after visited_differences_node_before_after"
    )
    .unwrap();
    writeln!(
        probes,
        "trial root gained depth node address before after single_break rescue_one"
    )
    .unwrap();
    for (index, patch) in lab.patches.iter().enumerate() {
        let j = index + 1;
        let next = apply_patch(plan, patch);
        let changed: Vec<_> = plan.0.iter().zip(next.0).map(|(&a, b)| a != b).collect();
        let mut fix = vec![];
        let mut cells = BTreeMap::<usize, Witness>::new();
        let mut by_loss = vec![];
        let mut z = [0usize; 17];
        z[0] = patch.len();
        for (r, t) in current.iter().enumerate() {
            if !t.ids.iter().any(|&i| changed[lab.node(i).c.key]) {
                continue;
            }
            z[1] += 1;
            let x = lab.xs[r];
            let new = lab.trace(x, &next);
            let mut hits = BTreeSet::new();
            for &id in t.ids.iter().chain(&new.ids) {
                let c = lab.node(id).c;
                if plan.act(&c) != next.act(&c) {
                    hits.insert(id);
                }
            }
            if !hits.is_empty() {
                z[2] += 1;
                write!(
                    flow,
                    "{j} {r} {} {}",
                    usize::from(t.win),
                    usize::from(new.win)
                )
                .unwrap();
                for id in hits {
                    let c = lab.node(id).c;
                    write!(flow, " {id}.{}.{}", bits(plan.act(&c)), bits(next.act(&c))).unwrap()
                }
                writeln!(flow).unwrap()
            }
            if new.win != t.win {
                let gain = new.win;
                let (good, bad) = if gain { (&next, &plan) } else { (&plan, &next) };
                let line = lab.defence(x, bad);
                let (depth, i) = visit(&line, &lab, good, bad);
                let n = lab.node(i);
                let k = n.c.key;
                // Both substitutions apply to one complete decision state, wherever reached.
                let single_break =
                    !lab.won(x, NONE, |u, v| if u == i { bad } else { good }.act(&v.c));
                let rescue = lab.won(x, NONE, |u, v| if u == i { good } else { bad }.act(&v.c));
                let before = plan.act(&n.c);
                let after = next.act(&n.c);
                let w = cells.entry(k).or_default();
                if gain {
                    z[3] += 1;
                    w.wins.insert(i);
                    w.strict_win |= single_break
                } else {
                    z[4] += 1;
                    w.losses.insert(i);
                    w.strict_loss |= single_break;
                    z[9 + usize::from(depth > 0)] += 1;
                    z[11] += usize::from(before.0 == after.0);
                    z[12 + usize::from(!single_break)] += 1;
                    z[14] += usize::from(rescue);
                    by_loss.push((k, single_break))
                }
                writeln!(
                    probes,
                    "{j} {r} {} {} {i} {k} {} {} {} {}",
                    usize::from(gain),
                    depth + 1,
                    bits(before),
                    bits(after),
                    usize::from(single_break),
                    usize::from(rescue)
                )
                .unwrap();
            }
            fix.push((r, new))
        }
        for c in cells.values() {
            z[6] += usize::from(!c.wins.is_empty() && !c.losses.is_empty());
            z[7] += usize::from(c.strict_win && c.strict_loss);
            z[8] += c.wins.intersection(&c.losses).count()
        }
        for (key, br) in by_loss {
            z[15] += usize::from(!cells[&key].wins.is_empty());
            z[16] += usize::from(br && cells[&key].strict_win);
        }
        z[5] = saving(z[3] > 0, z[4] > 0);
        let expected: Vec<_> = trials[index]
            .split_whitespace()
            .skip(3)
            .map(|v| v.parse::<usize>().unwrap())
            .collect();
        assert_eq!(expected, [z[0], z[1], z[3], z[4], z[5]]);
        if z[5] > 0 {
            plan = next;
            for (r, t) in fix {
                current[r] = t
            }
        }
        writeln!(report, "{j} {}", z.map(|v| v.to_string()).join(" ")).unwrap()
    }
    assert_eq!(plan.0, endpoint(&tables(&prior_run(), s), "archive").0);
    let mut nodes = scratch(d, s, "nodes");
    writeln!(nodes, "node mine theirs owner address").unwrap();
    for (i, n) in lab.nodes.borrow().iter().enumerate() {
        writeln!(nodes, "{i} {} {} {} {}", n.x.mine, n.x.theirs, n.k, n.c.key).unwrap()
    }
    println!("mapped {s}");
}
