use super::*;
fn labels(p: &Player, q: &Player, root: State, off: bool) -> BTreeSet<State> {
    let seen = RefCell::new(BTreeSet::new());
    let (z, _, _) = verify(root, |_, s| {
        let a = pick(p, s);
        let b = pick(q, s);
        if a != b {
            seen.borrow_mut().insert(s);
        }
        if off {
            b
        } else {
            a
        }
    });
    assert_eq!(z, 'W');
    seen.into_inner()
}
type Row = (Vec<usize>, bool);
fn tree(rows: &[&Row], depth: usize) -> Rule {
    let n = rows.len();
    let yes = rows.iter().filter(|r| r.1).count();
    let leaf = Rule::Leaf(u8::from(yes * 2 > n));
    if yes == 0 || yes == n || depth == 0 {
        return leaf;
    }
    let mut best = None;
    for i in 0..rows[0].0.len() {
        let mut count = 0;
        let mut active = 0;
        for r in rows {
            if r.0[i] != 0 {
                count += 1;
                active += usize::from(r.1)
            }
        }
        if count > 0 && count < n {
            let impurity = |a: usize, b: usize| (a * (b - a)) as f64 / b as f64;
            let score = impurity(active, count) + impurity(yes - active, n - count);
            if best.is_none_or(|(cost, _)| score < cost) {
                best = Some((score, i))
            }
        }
    }
    let Some((_, i)) = best else { return leaf };
    let (a, b): (Vec<_>, Vec<_>) = rows.iter().copied().partition(|r| r.0[i] > 0);
    Rule::Active(
        i,
        Box::new(tree(&a, depth - 1)),
        Box::new(tree(&b, depth - 1)),
    )
}
pub(super) fn term(d: &Dirs) {
    let seed = 101;
    let base = read(&folder(&archive(), seed), 100, "joint").policy;
    let sets = graph::groups(&archive(), seed);
    let mut off = base.clone();
    off.terms[176].weight = 0.;
    let a = direct(&base);
    let b = direct(&off);
    let mut rows = BTreeMap::new();
    let mut info = vec![];
    let mut data = log(d, "disagreements", "group mine theirs disable");
    for (i, set) in sets.iter().enumerate() {
        let x = check(&a, set.root).0;
        let y = check(&b, set.root).0;
        info.push((x, y));
        if x == y {
            continue;
        }
        let disable = y == 'W';
        for s in labels(&a, &b, set.root, disable) {
            rows.insert((i, s), (hits(&base, s), disable));
            writeln!(data, "{i} {} {} {}", s.mine, s.theirs, u8::from(disable)).unwrap();
        }
    }
    let build = |exclude: Option<usize>, depth| {
        let r = rows
            .iter()
            .filter(|((i, _), _)| Some(*i) != exclude)
            .map(|(_, r)| r)
            .collect::<Vec<_>>();
        Plan {
            base: base.clone(),
            changes: vec![(176, 1, 0.)],
            rule: tree(&r, depth),
        }
    };
    let p = build(None, 12);
    save_plan(d, seed, 100, "term", &p);
    save_plan(d, seed, 100, "joint", &plain(base.clone()));
    save_plan(d, seed, 100, "off", &plain(off));
    let mut log = log(
        d,
        "term",
        "group mine theirs on off context leave_out calls witness",
    );
    let model = player(&p);
    let mut changed = 0;
    for (i, set) in sets.iter().enumerate() {
        let (x, y) = info[i];
        let (z, n, line) = check(&model, set.root);
        let leave = if x != y {
            changed += 1;
            check(&player(&build(Some(i), 12)), set.root).0
        } else {
            '-'
        };
        writeln!(
            log,
            "{i} {} {} {x} {y} {z} {leave} {n} {line}",
            set.root.mine, set.root.theirs
        )
        .unwrap();
    }
    assert_eq!(changed, 21);
    println!("{} disagreement rows, {}", rows.len(), p.rule.encode());
}
// Group only identical nonempty intervention signatures. Silence provides
// no positive evidence of cooperation.
fn groups(d: &Dirs, seed: u64) -> Vec<Vec<usize>> {
    let cap = archive();
    let p = read(&folder(&cap, seed), 100, "joint").policy;
    let sets = graph::groups(&cap, seed);
    let mut profiles = vec![vec![]; p.terms.len()];
    for row in fs::read_to_string(format!("{}/effects-{seed}.txt", cap.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let f: Vec<_> = row.split_whitespace().collect();
        if f[1] == "zero" {
            profiles[f[0].parse::<usize>().unwrap()]
                .push((f[2].parse::<usize>().unwrap(), f[4] == "W"))
        }
    }
    let mut by_profile = BTreeMap::new();
    let mut groups = vec![];
    for (i, signature) in profiles.into_iter().enumerate() {
        if signature.is_empty() {
            groups.push(vec![i]);
        } else {
            by_profile.entry(signature).or_insert_with(Vec::new).push(i);
        }
    }
    let mut out = log(
        d,
        &format!("groups-{seed}"),
        "terms shared removed_together",
    );
    let original = direct(&p);
    let old: Vec<_> = sets.iter().map(|s| check(&original, s.root).0).collect();
    for (sig, ids) in by_profile {
        if ids.len() > 1 {
            let mut q = p.clone();
            for &i in &ids {
                q.terms[i].weight = 0.;
            }
            let a = direct(&q);
            let changed: Vec<_> = sets
                .iter()
                .enumerate()
                .filter_map(|(i, s)| {
                    let z = check(&a, s.root).0;
                    (z != old[i]).then_some((i, z == 'W'))
                })
                .collect();
            let text = |v: &[(usize, bool)]| {
                if v.is_empty() {
                    return "-".to_string();
                }
                v.iter()
                    .map(|(i, b)| format!("{i}{}", if *b { '+' } else { '-' }))
                    .collect::<Vec<_>>()
                    .join(",")
            };
            writeln!(
                out,
                "{} {} {}",
                ids.iter()
                    .map(usize::to_string)
                    .collect::<Vec<_>>()
                    .join(","),
                text(&sig),
                text(&changed)
            )
            .unwrap();
        }
        groups.push(ids)
    }
    groups.sort_by_key(|x| x[0]);
    groups
}
const BUDGET: usize = 32;
// Each term contributes w^2 p(1-p) to the sum of individual variances
// of the changes across legal actions. Covariance is intentionally omitted.
fn select(groups: &[Vec<usize>], mass: &[f64]) -> (Vec<usize>, f64) {
    let mut ranked: Vec<_> = groups
        .iter()
        .map(|v| {
            let sum = v.iter().map(|&i| mass[i]).sum::<f64>();
            (sum / v.len() as f64, v)
        })
        .collect();
    ranked.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut chosen = vec![];
    for (score, ids) in ranked {
        if score > 0. && chosen.len() + ids.len() <= BUDGET {
            chosen.extend_from_slice(ids)
        }
    }
    let value = chosen.iter().map(|&i| mass[i]).sum();
    (chosen, value)
}
fn subset(p: &Plan, a: &[usize], b: &[usize], rule: Rule) -> Plan {
    let mut changes = vec![];
    let mut base = p.base.clone();
    for &(i, _, w) in &p.changes {
        let mask = u8::from(a.contains(&i)) + 2 * u8::from(b.contains(&i));
        if mask > 0 {
            changes.push((i, mask, w))
        }
    }
    // Remove dormant trailing templates unless used as a selector.
    let keep = match &rule {
        Rule::Before(_, early, _) => match &**early {
            Rule::Active(i, _, _) => i + 1,
            _ => 0,
        },
        _ => 0,
    };
    while base.terms.len() > keep
        && base.terms.last().is_some_and(|t| t.weight == 0.)
        && changes.last().is_none_or(|t| t.0 + 1 < base.terms.len())
    {
        base.terms.pop();
    }
    Plan {
        base,
        changes,
        rule,
    }
}
fn regions(p: &Plan, k: u32, groups: &[Vec<usize>], input: &[State]) -> (Plan, Plan) {
    let n = p.base.terms.len();
    let mut total = vec![0.; n];
    let mut yes = vec![vec![0.; n]; n];
    let mut count = vec![0; n];
    let mut m = 0;
    for &s in input.iter().filter(|s| C4.ply(s) < k).take(2048) {
        let moves = f64::from(C4.moves(&s).n);
        if moves < 2. {
            continue;
        }
        m += 1;
        let h = hits(&p.base, s);
        let mut delta = vec![];
        for &(i, _, w) in &p.changes {
            let x = h[i] as f64 / moves;
            let score = x * (1. - x) * (w - p.base.terms[i].weight).powi(2);
            if score > 0. {
                total[i] += score;
                delta.push((i, score))
            }
        }
        for (i, hit) in h.iter().enumerate() {
            if *hit > 0 {
                count[i] += 1;
                for &(j, v) in &delta {
                    yes[i][j] += v;
                }
            }
        }
    }
    let (ids, mut best) = select(groups, &total);
    let sparse = subset(p, &ids, &[], Rule::phase(k, Rule::Leaf(1)));
    let mut tree = sparse.clone();
    for (i, y) in yes.iter().enumerate() {
        if count[i] < 64 || m - count[i] < 64 {
            continue;
        }
        let no: Vec<_> = total.iter().zip(y).map(|(a, b)| a - b).collect();
        let (a, va) = select(groups, y);
        let (b, vb) = select(groups, &no);
        if va + vb > best + 1e-9 {
            best = va + vb;
            let branch = Rule::Active(i, Box::new(Rule::Leaf(1)), Box::new(Rule::Leaf(2)));
            tree = subset(p, &a, &b, Rule::phase(k, branch));
        }
    }
    (sparse, tree)
}
pub(super) fn fit(d: &Dirs, seed: u64) {
    let cap = archive();
    let path = folder(&cap, seed);
    let reference = read(&path, 100, "reference").policy;
    let input = boards(seed);
    let grouped = groups(d, seed);
    let mut costs = log(
        d,
        &format!("size-{seed}"),
        "step method templates overrides serialized compiled rule",
    );
    save_plan(d, seed, 100, "reference", &plain(reference.clone()));
    for g in [200, 300, 400, 500] {
        let early = read(&path, g, "route").policy;
        let Player::Phase {
            switch: k,
            early: e,
            late: l,
        } = gate::load(&cap, seed, g, "route")
        else {
            panic!("expected a two policy handoff")
        };
        let n = early.terms.len().max(reference.terms.len());
        let mut base = reference.clone();
        for (i, t) in early.terms.iter().enumerate() {
            if i >= base.terms.len() {
                let mut b = t.clone();
                b.weight = 0.;
                base.terms.push(b);
            }
            assert_eq!(base.terms[i].template, t.template);
        }
        let changes = (0..n)
            .filter_map(|i| {
                let w = early.terms.get(i).map_or(0., |t| t.weight);
                (w != base.terms[i].weight).then_some((i, 1, w))
            })
            .collect();
        let full = Plan {
            base,
            changes,
            rule: Rule::phase(k, Rule::Leaf(1)),
        };
        let mut groups = grouped.clone();
        let end = groups.iter().map(Vec::len).sum::<usize>();
        assert_eq!(end, reference.terms.len());
        groups.extend((end..n).map(|i| vec![i]));
        let (sparse, tree) = regions(&full, k, &groups, &input);
        let mut ids: Vec<_> = full.changes.iter().map(|t| t.0).collect();
        let mut rng = Rng::of(1400011, seed, g.into());
        for i in 0..ids.len() {
            let j = i + rng.below(ids.len() - i);
            ids.swap(i, j);
        }
        let rand = subset(&full, &ids[..sparse.changes.len()], &[], full.rule.clone());
        let text = format!(
            "zero-phase-v1 {k}\n{}late\n{}",
            early.to_text(),
            reference.to_text()
        );
        if g == 500 {
            assert_eq!(
                text,
                fs::read_to_string(format!("{}/players/{seed}.zero", cap.out)).unwrap()
            )
        }
        writeln!(
            costs,
            "{g} original {} 0 {} {} p{k}",
            early.terms.len() + reference.terms.len(),
            text.len(),
            e.bytes() + l.bytes()
        )
        .unwrap();
        let normal = Player::Phase {
            switch: k,
            early: e,
            late: l,
        };
        let compressed = player(&full);
        for &s in &input {
            assert_eq!(pick(&normal, s), pick(&compressed, s));
        }
        let sleep = read(&pairs(&cap, seed), g, "slow").policy;
        for (id, p) in [
            ("early", plain(early)),
            ("sleep", plain(sleep)),
            ("full", full),
            ("sparse", sparse),
            ("tree", tree),
            ("rand", rand),
        ] {
            writeln!(
                costs,
                "{g} {id} {} {} {} {} {}",
                p.base.terms.len(),
                p.changes.len(),
                p.encode().len(),
                p.compile(&C4).bytes(),
                p.rule.encode().replace(' ', ",")
            )
            .unwrap();
            save_plan(d, seed, g, id, &p);
        }
    }
}
