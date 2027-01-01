// Fixed board-relative probes, shared by the two games.
fn context(s: State, d: &Decision) -> Vec<f64> {
    let mut f = d.features.clone();
    if d.a == d.b {
        return f;
    }
    let x = &d.rows[d.a];
    let y = &d.rows[d.b];
    let n = d.rows.len() as f64;
    let ratio = |a: usize| a as f64 / n;
    f.extend([
        ratio(d.rows.iter().filter(|r| r.off > y.off).count()),
        ratio(d.rows.iter().filter(|r| r.on > x.on).count()),
        ratio(d.rows.iter().filter(|r| r.group > x.group).count()),
        ratio(d.rows.iter().filter(|r| r.group > y.group).count()),
        ratio(
            d.rows
                .iter()
                .filter(|r| r.off - r.group > x.off - x.group)
                .count(),
        ),
        ratio(
            d.rows
                .iter()
                .filter(|r| r.off - r.group > y.off - y.group)
                .count(),
        ),
        (ENV.ply(&s) as f64) / (END + 6) as f64,
    ]);
    let observe = |m| {
        let (a, b) = policy::cell_of(&ENV, ENV.landing(&s, m));
        let mut counts = [0i32; 16];
        for r in [1i32, 2] {
            for u in [-r, 0, r] {
                for v in [-r, 0, r] {
                    if u == 0 && v == 0 {
                        continue;
                    }
                    let t = ENV.content(&s, a + u, b + v).trailing_zeros() as usize;
                    counts[(r as usize - 1) * 8 + 4 * usize::from(u != 0 && v != 0) + t] += 1;
                }
            }
        }
        counts
    };
    let a = observe(x.m);
    let b = observe(y.m);
    for i in 0..a.len() {
        f.push((b[i] - a[i]) as f64)
    }
    f
}
fn judgments(models: &[Model], f: &[f64]) -> Vec<f64> {
    let mut z: Vec<_> = models[..5].iter().map(|m| m.alpha(f)).collect();
    if models.len() > 5 {
        let vals: Vec<_> = models[5..17].iter().map(|m| m.alpha(f)).collect();
        for v in vals.as_chunks::<3>().0 {
            z.push(v.iter().sum::<f64>() / 3.)
        }
        z.push(if vals[6..9].iter().all(|&a| a > 0.) {
            1.
        } else if vals[6..9].iter().all(|&a| a < 0.) {
            -1.
        } else {
            0.
        });
        z.extend(vals);
    }
    z
}
#[cfg(o)]
fn sequence(p: &Panel, s: State, models: &[Model]) -> Vec<u8> {
    let moves = ENV.moves(&s);
    let mask = p.marked(s);
    let z: Vec<_> = moves
        .as_slice()
        .iter()
        .map(|&m| {
            let mut q = Vec::new();
            p.scores(s, mask, m, &mut q);
            q
        })
        .collect();
    let base: Vec<_> = z.iter().map(|v| v[0]).collect();
    let best = |q: &[i32]| moves.m[(0..q.len()).max_by_key(|&i| (q[i], -(i as i32))).unwrap()];
    let mut ans = vec![best(&base)];
    for arm in 0..3 {
        let mut now = base.clone();
        for i in 0..10 {
            let k = if i == 0 { 1 } else { i + 2 };
            let trial: Vec<_> = z
                .iter()
                .enumerate()
                .map(|(j, v)| now[j] + (v[k] - base[j]))
                .collect();
            let accept = if arm == 0 {
                true
            } else if best(&now) == best(&trial) {
                false
            } else {
                let rows = (0..now.len())
                    .map(|j| Row {
                        m: moves.m[j],
                        off: now[j] as f64 / 1e6,
                        on: trial[j] as f64 / 1e6,
                        group: z[j][2] as f64 / 1e6,
                    })
                    .collect();
                let d = from_rows(s, rows);
                let f = context(s, &d);
                if arm == 1 {
                    models[11..14].iter().map(|m| m.alpha(&f)).sum::<f64>() > 0.
                } else {
                    models[11..14].iter().all(|m| m.alpha(&f) > 0.)
                }
            };
            if accept {
                now = trial
            }
            ans.push(best(&now));
        }
    }
    ans
}

fn choices(p: &Panel, s: State, models: &[Model]) -> Vec<u8> {
    let moves = ENV.moves(&s);
    if moves.n == 1 {
        return vec![moves.m[0]; models.len()];
    }
    #[cfg(o)]
    if p.outputs.len() == 12 {
        return sequence(p, s, models);
    }
    let d = decide(p, s);
    if d.a == d.b {
        return vec![d.rows[d.a].m; models.len()];
    }
    let f = context(s, &d);
    let mut mm: Vec<_> = models[..5]
        .iter()
        .map(|t| d.rows[winner(&d.rows, t.alpha(&f))].m)
        .collect();
    let select = |yes: bool| d.rows[if yes { d.b } else { d.a }].m;
    if models.len() > 5 {
        let v = judgments(models, &f);
        mm.extend(v[5..10].iter().map(|&w| select(w > 0.)));
        let rate = models[17].alpha(&f);
        for j in 0..4 {
            let mut rng = Rng::of(172200013 + j, s.mine, s.theirs);
            let u = (rng.draw() >> 11) as f64 / (1u64 << 53) as f64;
            mm.push(select(u < 0.5));
            mm.push(select(u < rate));
        }
    }
    assert_eq!(mm.len(), models.len());
    mm
}
