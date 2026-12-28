use super::*;
use fit::{Change, Trace, Trial};
struct Context<'a> {
    t: Trial<'a>,
    xs: Vec<State>,
}
#[derive(Clone)]
struct Parent {
    p: Plan,
    proof: Vec<Trace>,
}
impl Parent {
    fn wins(&self) -> usize {
        self.proof.iter().filter(|t| t.won).count()
    }
}
struct Proposal {
    plan: Plan,
    patch: Vec<(usize, Trace)>,
    g: usize,
    l: usize,
}
impl Proposal {
    fn accept(&self) -> bool {
        self.g != 0 && self.l == 0
    }
    fn commit(self, current: &mut Parent) {
        current.p = self.plan;
        for (j, r) in self.patch {
            current.proof[j] = r
        }
    }
}
impl Context<'_> {
    fn initial(&self, p: Plan) -> Parent {
        Parent {
            p,
            proof: self.xs.iter().map(|&x| self.t.check(x, &p)).collect(),
        }
    }
    fn test(&self, base: &Parent, plan: Plan, full: bool) -> Proposal {
        let changed: Vec<_> = base.p.0.iter().zip(plan.0).map(|(&u, v)| u != v).collect();
        let mut r = Proposal {
            plan,
            patch: vec![],
            g: 0,
            l: 0,
        };
        for (i, t) in base.proof.iter().enumerate() {
            if full || t.cells.iter().any(|&k| changed[k]) {
                let new = self.t.check(self.xs[i], &plan);
                r.g += usize::from(!t.won && new.won);
                r.l += usize::from(t.won && !new.won);
                r.patch.push((i, new));
            }
        }
        r
    }
    fn verify(&self, current: &Parent) {
        for (&x, t) in self.xs.iter().zip(&current.proof) {
            assert_eq!(
                stamp(x, |y, k| current.p.act(
                    self.t
                        .memo
                        .borrow_mut()
                        .entry((y, k))
                        .or_insert_with(|| self.t.p.options(y, k))
                )),
                t.won
            )
        }
    }
}
struct Ledger<'a> {
    ctx: Context<'a>,
    trials: Box<dyn Write>,
    plans: Box<dyn Write>,
}
impl Ledger<'_> {
    fn save(&mut self, name: &str, j: usize, state: &Parent) {
        let text = encode_plan(&state.p);
        assert_eq!(decode_plan(&text).0, state.p.0);
        writeln!(self.plans, "{name} {j} {} {text}", state.wins()).unwrap();
    }
    fn record(
        &mut self,
        name: &str,
        j: usize,
        kind: &str,
        id: usize,
        r: &Proposal,
        accepted: bool,
    ) {
        writeln!(
            self.trials,
            "{name} {j} {kind} {id} {} {} {} {}",
            r.patch.len(),
            r.g,
            r.l,
            usize::from(accepted)
        )
        .unwrap()
    }
    fn run(&mut self, name: &str, base: &Parent, changes: &[Change], order: &[usize]) -> Parent {
        let mut now = base.clone();
        for (step, &i) in order.iter().enumerate() {
            let (p, kind) = match &changes[i] {
                Change::Whole(p) => (**p, "whole"),
                Change::Set(k, v) => (apply_patch(now.p, &[(*k, *v)]), "cell"),
            };
            let r = self.ctx.test(&now, p, false);
            self.record(name, step + 1, kind, i, &r, r.accept());
            if r.accept() {
                r.commit(&mut now);
                self.save(name, step + 1, &now)
            }
        }
        self.ctx.verify(&now);
        self.save(name, 0, &now);
        now
    }
    fn paired(&mut self, tag: &str, parent: &Parent, changes: &[Change]) {
        // Same parent, same donor, same complete set of training roots.
        let mut freq = [0; CELLS];
        for row in &parent.proof {
            for &k in &row.cells {
                freq[k] += 1
            }
        }
        for kind in ["whole", "cell"] {
            let name = format!("{tag}-{kind}");
            let mut best = None;
            let mut peak = 0;
            for (i, change) in changes.iter().take(7).enumerate() {
                let Change::Whole(donor) = change else {
                    unreachable!()
                };
                let p = if kind == "whole" {
                    **donor
                } else {
                    let best = delta(donor, &parent.p)
                        .into_iter()
                        .max_by_key(|&(k, _)| (freq[k], std::cmp::Reverse(k)));
                    apply_patch(parent.p, &best.into_iter().collect::<Vec<_>>())
                };
                let r = self.ctx.test(parent, p, true);
                self.record(&name, i + 1, kind, i, &r, r.accept());
                if r.accept() && r.g > peak {
                    peak = r.g;
                    best = Some(r)
                }
            }
            let mut chosen = parent.clone();
            if let Some(r) = best {
                r.commit(&mut chosen)
            }
            self.ctx.verify(&chosen);
            self.save(&name, 0, &chosen)
        }
    }
    fn consolidate(&mut self, name: &str, base: &Parent, patches: &[Patch]) -> Parent {
        let mut now = base.clone();
        for (i, edit) in patches.iter().enumerate() {
            let p = apply_patch(now.p, edit);
            let r = self.ctx.test(&now, p, name.starts_with("team"));
            self.record(name, i + 1, "bundle", edit.len(), &r, r.accept());
            if r.accept() {
                r.commit(&mut now);
                self.save(name, i + 1, &now)
            }
        }
        self.ctx.verify(&now);
        self.save(name, 0, &now);
        now
    }
    fn prune(&mut self, mut p: Parent) {
        let mut i = 0;
        loop {
            let mut progress = false;
            for (k, _) in delta(&p.p, &ab()) {
                i += 1;
                let r = self
                    .ctx
                    .test(&p, apply_patch(p.p, &[(k, ab().0[k])]), false);
                self.record("prune", i, "remove", k, &r, r.l == 0);
                if r.l == 0 {
                    r.commit(&mut p);
                    progress = true
                }
            }
            if !progress {
                break;
            }
        }
        self.ctx.verify(&p);
        self.save("prune", 0, &p)
    }
}
pub(super) fn ranked(d: &Dirs, s: u64, n: usize) -> Vec<Patch> {
    let mut map = BTreeMap::<Patch, BTreeSet<usize>>::new();
    for line in fs::read_to_string(format!("{}/patches-{s}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let vals: Vec<usize> = line
            .split_whitespace()
            .map(|v| v.parse().unwrap())
            .collect();
        if (n == 896 && vals[0] >= 10) || (n != 896 && vals[0] < n) {
            let patch = vals[2..]
                .as_chunks::<2>()
                .0
                .iter()
                .map(|v| (v[0], v[1] as u8))
                .collect();
            map.entry(patch).or_default().insert(vals[1]);
        }
    }
    let mut list = map.into_iter().collect::<Vec<_>>();
    list.sort_by_key(|(p, roots)| (std::cmp::Reverse(roots.len()), p.len()));
    if n != 896 {
        assert!(list.len() >= 12);
        list.truncate(12)
    }
    list.into_iter().map(|(p, _)| p).collect()
}
pub(super) fn one(d: &Dirs, s: u64) {
    let p = Shared::new(s);
    let ctx = Context {
        xs: fit::roots(&p.a.b, s),
        t: Trial {
            p: &p,
            memo: RefCell::new(HashMap::new()),
        },
    };
    let entry = ctx.initial(Plan::fixed(&[]));
    let changes = fit::edits(&ctx.t, s);
    let base = ctx.initial(ab());
    let strict = ctx.initial(Plan::read(&previous_run(), s, "strict-500"));
    let mut w = Ledger {
        ctx,
        trials: Box::new(log(
            d,
            &format!("trials-{s}"),
            "method step kind id checked gains losses qualifies",
        )),
        plans: Box::new(log(
            d,
            &format!("tables-{s}"),
            "method step wins changes_from_ab",
        )),
    };
    for (tag, parent) in [("entry", &entry), ("ab", &base), ("strict", &strict)] {
        w.save(tag, 0, parent);
        w.paired(tag, parent, &changes)
    }
    let mut order: Vec<_> = (0..500).collect();
    let result = w.run("first", &entry, &changes, &order);
    assert_eq!(result.p.0, strict.p.0);
    order.rotate_left(7);
    w.run("last", &entry, &changes, &order);
    for i in 0..8 {
        let mut rng = Rng::of(237001, s, i);
        let mut order: Vec<_> = (0..500).collect();
        for j in 0..500 {
            let k = j + rng.below(500 - j);
            order.swap(j, k)
        }
        w.run(&format!("random{i}"), &entry, &changes, &order);
    }
    for n in [3, 5, 10] {
        w.consolidate(&format!("team{n}"), &base, &ranked(d, s, n));
    }
    let endpoint = w.consolidate("archive", &base, &ranked(d, s, 896));
    w.prune(endpoint);
    println!("fit {s} finished")
}
