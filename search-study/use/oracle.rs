// External diagnostic only. Returned values are full, one, hindsight.
fn value(s: State) -> i32 {
    if let Some(z) = ENV.outcome(&s) {
        return z as i32;
    }
    let mut best = -1;
    for &a in ENV.moves(&s).as_slice() {
        best = best.max(-value(ENV.play(&s, a)));
        if best == 1 {
            break;
        }
    }
    best
}
struct Diagnostic {
    policy: CompiledPolicy,
    prog: Program,
    w: Weights,
    key: u64,
    seat: u64,
}
fn choose(z: &[f64], ms: &[u8], mut r: Rng) -> (u8, u64) {
    let m = z.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let actions: Vec<_> = ms
        .iter()
        .zip(z)
        .filter(|(_, x)| **x == m)
        .map(|(&a, _)| a)
        .collect();
    (
        actions[r.below(actions.len())],
        actions.iter().fold(0, |m, a| m | 1u64 << a),
    )
}
impl Diagnostic {
    fn visit(
        &self,
        s: State,
        t: u64,
        record: bool,
        path: &[u8],
        memo: &mut std::collections::HashMap<(State, u64), [i32; 3]>,
    ) -> [i32; 3] {
        let us = t % 2 == self.seat;
        if let Some(z) = ENV.outcome(&s) {
            if record {
                assert_eq!(path.len(), t as usize)
            }
            return [1 + if us { z as i32 } else { -(z as i32) }; 3];
        }
        if let Some(&v) = memo.get(&(s, t)) {
            assert!(!record);
            return v;
        }
        let r = Rng::of(674802, self.key * 2 + self.seat, t);
        let ops = ENV.moves(&s);
        let ms = ops.as_slice();
        let (a, b) = if !us {
            let mut u = mcts::Search::new(ENV, s, mcts::Leaf::Rollout, mcts::Config::new(30), r);
            u.run();
            let a = u.best().0;
            (a, a)
        } else if ms.len() == 1 {
            (ms[0], ms[0])
        } else {
            let initial = self.prog.mask(s, 5);
            let one = witness(s, initial, 1);
            let all = witness(s, initial, 64);
            let scores = |mask| {
                ms.iter()
                    .map(|&m| Candidate::new(&self.policy, s, m, mask, 0.).score(&self.w))
                    .collect::<Vec<_>>()
            };
            let full = scores(all);
            let short = scores(one);
            let (a, ta) = choose(&full, ms, r.clone());
            let (b, tb) = choose(&short, ms, r);
            if record && all != one {
                let delta = all ^ one;
                let hits = ms
                    .iter()
                    .filter(|&&m| (0..9).any(|j| offset(m, j / 3 - 1, j % 3 - 1) & delta != 0))
                    .count();
                let ds: Vec<_> = full.iter().zip(&short).map(|(x, y)| x - y).collect();
                let diff = ds.iter().any(|x| (x - ds[0]).abs() > 1e-12);
                let class = if a != b {
                    4
                } else if ta != tb {
                    3
                } else if diff {
                    2
                } else if hits > 0 {
                    1
                } else {
                    0
                };
                let left = 64 - (s.mine | s.theirs).count_ones();
                let (va, vb, vmax) = if left <= 8 {
                    let vals: Vec<_> = ms.iter().map(|&m| -value(ENV.play(&s, m))).collect();
                    (
                        vals[ms.iter().position(|&m| m == a).unwrap()],
                        vals[ms.iter().position(|&m| m == b).unwrap()],
                        *vals.iter().max().unwrap(),
                    )
                } else {
                    (9, 9, 9)
                };
                println!(
                    "turn,{},{},{t},{left},{class},{hits},{},{a},{b},{va},{vb},{vmax}",
                    self.key,
                    self.seat,
                    delta.count_ones()
                );
            }
            (a, b)
        };
        if record {
            assert_eq!(a, path[t as usize])
        }
        let x = self.visit(ENV.play(&s, a), t + 1, record, path, memo);
        let result = if a == b {
            x
        } else {
            let y = self.visit(ENV.play(&s, b), t + 1, false, path, memo);
            [x[0], y[1], x[2].max(y[2])]
        };
        memo.insert((s, t), result);
        result
    }
}
pub fn oracle(k: usize) {
    let weights =
        fs::read_to_string(format!("search-study/persist/results/impact-{k}.weights")).unwrap();
    let w = weights
        .lines()
        .nth(5)
        .unwrap()
        .split_whitespace()
        .skip(3)
        .map(|x| x.parse().unwrap())
        .collect::<Vec<f64>>()
        .try_into()
        .unwrap();
    let mut d = Diagnostic {
        policy: entry(k),
        prog: Program::read(k),
        w,
        key: 0,
        seat: 0,
    };
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let v: Vec<_> = row.split(',').collect();
        d.key = v[0].parse().unwrap();
        d.seat = v[2].parse().unwrap();
        let path: Vec<_> = (0..v[4].len())
            .step_by(2)
            .map(|j| u8::from_str_radix(&v[4][j..j + 2], 16).unwrap())
            .collect();
        let s = path[..16].iter().fold(ENV.start(), |s, &a| ENV.play(&s, a));
        let mut memo = std::collections::HashMap::new();
        let [a, b, c] = d.visit(s, 0, true, &path[16..], &mut memo);
        assert_eq!(a, v[3].parse().unwrap());
        println!("game,{},{},{a},{b},{c},{}", d.key, d.seat, memo.len());
    }
}
