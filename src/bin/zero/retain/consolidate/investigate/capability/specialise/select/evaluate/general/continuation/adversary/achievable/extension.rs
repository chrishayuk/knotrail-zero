//! CAPABILITY-007 only. The sixth column is absent from all five-way
//! models and matches. Compare complementary and ordinary distillation
//! under identical teaching and fitting budgets.
use super::*;
use knotrail_zero::policy::softmax;

pub(super) const ARMS: [&str; 3] = ["ordinary", "complement", "random"];
struct Column {
    w: Vec<f64>,
    acc: Vec<f64>,
}
impl Column {
    fn update(&mut self, rows: &[Vec<usize>], target: usize) {
        let mut p: Vec<f64> = rows
            .iter()
            .map(|v| v.iter().map(|&j| self.w[j]).sum())
            .collect();
        softmax(&mut p);
        let mut grad = vec![0.; self.w.len()];
        for (i, row) in rows.iter().enumerate() {
            for &j in row {
                grad[j] += f64::from(i == target) - p[i]
            }
        }
        for ((w, acc), v) in self.w.iter_mut().zip(&mut self.acc).zip(grad) {
            *acc += v * v;
            *w += 0.08 * v / acc.sqrt()
        }
    }
}
pub(super) fn fit(d: &Dirs, s: u64, avoid: &HashSet<State>, offset: u64) {
    let b = bank(s);
    let template = b.ps.last().unwrap();
    let n = template.terms.len();
    let mut models = ARMS.map(|_| Column {
        w: vec![0.; n],
        acc: vec![1.; n],
    });
    let mut seen = HashSet::new();
    let mut out = log(d, &format!("lesson-{s}"), "step boards omitted");
    let mut rng = Rng::of(offset + 231122, 1, s);
    for g in 1..=1000 {
        let mut count = 0;
        let mut omitted = 0;
        for x in starts(&C4, Kind::Random, &[], 512, rng.draw()) {
            let id = canonical(x);
            if avoid.contains(&id) || seen.contains(&id) {
                continue;
            }
            let votes = b.dict.votes(&C4, &x);
            let moves = C4.moves(&x);
            let ms = moves.as_slice();
            if ms.iter().all(|&m| votes[m as usize] != 0) {
                continue;
            }
            seen.insert(id);
            let mut r = Rng::of(offset + 231123 + s, x.mine, x.theirs);
            let teacher = Player::rollout(256).choose(&C4, &x, &mut r);
            let ordinary = ms.iter().position(|&m| m == teacher).unwrap();
            // When the teacher's first choice is already available, ask
            // for a preference among the missing moves by playing them.
            let mut ranked = Vec::new();
            let mut rows = Vec::new();
            for (i, &m) in ms.iter().enumerate() {
                let mut v = Vec::new();
                b.dict.active_at(&C4, &x, m, |j| v.push(j));
                rows.push(v);
                if votes[m as usize] == 0 {
                    let t = C4.play(&x, m);
                    let mut wins = 0;
                    for rep in 0..4 {
                        let mut pos = t;
                        let mut enemy = true;
                        let mut trial = Rng::of(offset + 231124 + rep, x.mine, x.theirs);
                        while C4.outcome(&pos).is_none() {
                            let col = Player::rollout(32).choose(&C4, &pos, &mut trial);
                            pos = C4.play(&pos, col);
                            enemy = !enemy;
                        }
                        wins += if C4.outcome(&pos) == Some(0.) {
                            1
                        } else {
                            2 * usize::from(enemy)
                        }
                    }
                    ranked.push((wins, r.draw(), i));
                }
            }
            let missing = if votes[teacher as usize] == 0 {
                omitted += 1;
                ordinary
            } else {
                ranked.iter().max().unwrap().2
            };
            for (model, target) in models
                .iter_mut()
                .zip([ordinary, missing, r.below(ms.len())])
            {
                model.update(&rows, target);
            }
            count += 1;
            if count == 32 {
                break;
            }
        }
        assert_eq!(count, 32);
        writeln!(out, "{g} {count} {omitted}").unwrap();
    }
    let mut ids = BufWriter::new(fs::File::create(format!("{}/sixth-{s}", d.work)).unwrap());
    let mut xs: Vec<_> = seen.into_iter().collect();
    xs.sort_unstable();
    for x in xs {
        writeln!(ids, "{} {}", x.mine, x.theirs).unwrap()
    }
    for (name, model) in ARMS.into_iter().zip(models) {
        let value = Rule {
            weights: model.w,
            margin: 0.,
            carry: 0.,
        };
        fs::write(format!("{}/{s}-{name}.txt", d.out), value.text()).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let branch = Dirs {
        work: d.work.clone(),
        out: format!("{}/sixth", d.out),
    };
    fs::create_dir(&branch.out).unwrap();
    let mut seen = blocked(d);
    for s in ALL {
        seen.extend(old_boards(&format!("{}/fit-{s}", d.work)))
    }
    par::map(&ALL, threads, |_, &s| fit(&branch, s, &seen, 0));
}
pub(super) fn extended(d: &Dirs, b: &Bank, s: u64, id: &str) -> Dictionary {
    let mut ps = b.ps.clone();
    let mut p = ps.last().unwrap().clone();
    let text = fs::read_to_string(format!("{}/sixth/{s}-{id}.txt", d.out)).unwrap();
    let rule = Rule::parse(&text, p.terms.len()).unwrap();
    assert_eq!(rule.weights.len(), p.terms.len());
    for (t, w) in p.terms.iter_mut().zip(rule.weights) {
        t.weight = w
    }
    ps.push(p);
    Dictionary::new(&C4, &ps)
}
