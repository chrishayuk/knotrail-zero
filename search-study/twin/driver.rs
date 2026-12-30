use std::sync::OnceLock;
type Model = ([f64; 11], &'static [(usize, i32, bool, f64)]);
static HEADS: OnceLock<[CompiledPolicy; 3]> = OnceLock::new();
thread_local! {static ARM:std::cell::Cell<usize>=const {std::cell::Cell::new(0)};}
fn refine(e: &mut Engine, s: &State) -> [f32; 7] {
    let arm = ARM.with(|i| i.get());
    let z = e.scores(s, true);
    let raw = HEADS.get().unwrap();
    assert!(arm <= 8);
    let mut idx: Vec<_> = (0..7).filter(|&a| z[a].is_finite()).collect();
    if idx.len() < 2 || arm == 8 {
        return z;
    }
    idx.sort_by(|&a, &b| z[b].total_cmp(&z[a]));
    let floor = z[*idx.last().unwrap()] - 1.;
    let early = e.scores(s, false);
    let mut vals = [[0.; 6]; 7];
    let mut best = [f64::NEG_INFINITY; 6];
    for &a in &idx {
        let p = C4.landing(s, a as u8);
        let [d, g, c] = raw.each_ref().map(|h| h.raw(s, p));
        vals[a] = [
            z[a] as f64,
            d,
            1.,
            (z[a] - early[a].max(floor)) as f64,
            g,
            c,
        ];
        for j in 0..6 {
            best[j] = best[j].max(vals[a][j]);
        }
    }
    let mut scores = [f32::NEG_INFINITY; 7];
    for (rank, &a) in idx.iter().enumerate() {
        let hit = |j: usize| match j {
            480..=485 => vals[a][j - 480] == best[j - 480],
            486 | 488 => rank == 0,
            487 => rank == 1,
            _ => {
                let y = C4.landing(s, a as u8).trailing_zeros() as i32 / 8;
                MASKS[j]
                    .iter()
                    .all(|&(dy, dx, m)| C4.content(s, a as i32 + dx, y + dy) & m != 0)
            }
        };
        let mut x = [0.; 11];
        x[..6].copy_from_slice(&vals[a]);
        x[6] = x[0];
        if rank == 0 {
            x[7] = 1.;
            x[8] = 1.;
            x[10] = x[0] - vals[*idx.last().unwrap()][0];
        }
        if rank == 1 {
            x[9] = 1.;
        }
        let models = match arm {
            6 => &MODELS[..3],
            7 => &MODELS[3..],
            _ => &MODELS[arm..=arm],
        };
        let mut total = 0.;
        for (head, terms) in models {
            let mut sum: f64 = x.iter().zip(head).map(|(v, w)| v * w).sum();
            for &(i, j, inv, w) in *terms {
                if hit(i) && (j < 0 || (hit(j as usize) ^ inv)) {
                    sum += w;
                }
            }
            total += sum;
        }
        scores[a] = (total / models.len() as f64) as f32;
    }
    scores
}
fn main() {
    HEADS
        .set(["direct", "guided", "champion"].map(|n| {
            Mind::from_text(
                &std::fs::read_to_string(format!("results/championship/{n}.model")).unwrap(),
            )
            .unwrap()
            .policy
            .compile(&C4)
        }))
        .ok()
        .unwrap();
    let mut direct = Engine::new(Role::Direct);
    let mut guided = Engine::new(Role::Guided);
    for r in io::stdin().lock().lines() {
        let r = r.unwrap();
        let mut v = r.split_whitespace();
        let sims: u32 = v.next().unwrap().parse().unwrap();
        let us: f64 = v.next().unwrap().parse().unwrap();
        ARM.with(|i| i.set(v.next().unwrap().parse().unwrap()));
        let s = parse(v.next().unwrap_or("")).unwrap();
        let t = cpu();
        let d = if us > 0. {
            guided.decide(s, u32::MAX, || cpu() - t >= us)
        } else if sims > 0 {
            guided.decide(s, sims, || false)
        } else {
            direct.decide(s, 0, || false)
        };
        println!("{} {} {}", d.action, d.sims, cpu() - t);
    }
}
