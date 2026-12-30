fn archive(seed: &str, step: &str) -> policy::Policy {
    let file = format!("results/route/players/{seed}-{step}.zero");
    policy::regions::Plan::decode(&fs::read_to_string(file).unwrap())
        .unwrap()
        .base
}
struct Panel {
    off: CompiledPolicy,
    on: CompiledPolicy,
    group: CompiledPolicy,
}
impl Panel {
    fn load(id: &str) -> Self {
        let fields: Vec<_> = id.split('-').collect();
        let mut off = archive(fields[0], "100-reference");
        let mut on = off.clone();
        let i: usize = fields[2].parse().unwrap();
        let mid = off.terms.len() / 2;
        if fields[1] == "add" {
            on.terms
                .push(archive(fields[0], "400-early").terms[i].clone());
        } else {
            off.terms[i].weight = 0.;
        }
        let mut group = off.clone();
        group.terms.truncate(mid);
        Self {
            off: off.compile(&ENV),
            on: on.compile(&ENV),
            group: group.compile(&ENV),
        }
    }
}
// Enumerate all interventions in original summation order. Inspect only
// which move would be chosen. No continuation or endgame value is used.
fn screen(seed: &str, addition: bool, file: &str) {
    let base = archive(seed, "100-reference");
    let source = if addition {
        archive(seed, "400-early")
    } else {
        base.clone()
    };
    let n = source.terms.len();
    let mut counts = vec![0usize; n];
    let mut col = vec![0; n];
    let mut score = vec![0.; n];
    let mut delta = vec![0.; n];
    let compiled = base.compile(&ENV);
    let mut active = Vec::new();
    for s in read_states(file) {
        let mut leader = 0;
        let mut best = f64::NEG_INFINITY;
        score.fill(best);
        for &m in ENV.moves(&s).as_slice() {
            let land = ENV.landing(&s, m);
            let full = compiled.raw(&s, land);
            if full > best {
                best = full;
                leader = m
            }
            let (x, y) = policy::cell_of(&ENV, land);
            active.clear();
            delta.fill(if addition { full } else { 0. });
            for (i, t) in source.terms.iter().enumerate() {
                if policy::fits(&ENV, &t.template, &s, x, y) {
                    if addition {
                        delta[i] += t.weight
                    } else {
                        active.push((i, t.weight))
                    }
                }
            }
            if !addition {
                delta.fill(full);
                for &(i, _) in &active {
                    delta[i] = active.iter().filter(|(j, _)| i != *j).map(|(_, w)| w).sum();
                }
            }
            for (i, &val) in delta.iter().enumerate() {
                if val > score[i] {
                    score[i] = val;
                    col[i] = m
                }
            }
        }
        for (i, &m) in col.iter().enumerate() {
            counts[i] += usize::from(m != leader)
        }
    }
    println!("{counts:?}");
}
