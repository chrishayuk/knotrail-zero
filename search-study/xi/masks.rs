type Weights = [i32; 8];
struct Action {
    m: u8,
    old: i32,
    x: Weights,
}
const FIX: f64 = 1e6;
fn features(p: &Panel, s: State) -> Vec<Action> {
    let mask = p.marked(s);
    let mut temp = Vec::new();
    ENV.moves(&s)
        .as_slice()
        .iter()
        .map(|&m| {
            assert_ne!(m, 64);
            temp.clear();
            p.scores(s, mask, m, &mut temp);
            Action {
                m,
                old: temp[0],
                x: std::array::from_fn(|k| temp[k + 1] - temp[0]),
            }
        })
        .collect()
}
impl Action {
    fn score(&self, w: &Weights) -> i32 {
        self.old + self.x.iter().zip(w).map(|(x, y)| x * y).sum::<i32>()
    }
}

fn fits(p: &Panel, lines: &[Vec<u64>]) -> Vec<Weights> {
    let mut rows = vec![];
    let mut sizes = vec![];
    let mut target = vec![];
    let mut uniform = vec![];
    for v in lines {
        let a = features(
            p,
            State {
                mine: v[0],
                theirs: v[1],
            },
        );
        assert_eq!(a.len() * 2 + 2, v.len());
        sizes.push(a.len() as i32);
        for (r, t) in a.iter().zip(v[2..].as_chunks::<2>().0) {
            assert_eq!(r.m as u64, t[0]);
            target.push(t[1] as i32);
            uniform.push(1. / a.len() as f32);
        }
        rows.extend(a);
    }
    let energy: [f32; 8] = std::array::from_fn(|k| {
        rows.iter()
            .zip(&uniform)
            .map(|(r, p)| p * (r.x[k] as f32).powi(2))
            .sum::<f32>()
            + 192.
    });
    let mut result = vec![[0; 8]; 256];
    for m in 1usize..256 {
        let k = m.ilog2() as usize;
        let mut w = result[m ^ (1 << k)];
        let z: Vec<_> = rows
            .iter()
            .map(|r| {
                let mut s = r.old as f64 / FIX;
                for (x, y) in r.x.iter().zip(w) {
                    s += y as f64 * (*x as f64) / FIX
                }
                s
            })
            .collect();
        let (grad, _) = derivative(&z, &target, &sizes);
        let slope = rows
            .iter()
            .zip(grad)
            .map(|(r, d)| r.x[k] as f32 * d)
            .sum::<f32>();
        w[k] = ((0.85 * slope / energy[k]).clamp(-0.125, 0.125) as f64 * FIX).round() as i32;
        result[m] = w;
    }
    result
}
#[derive(Default)]
struct Cache {
    actions: HashMap<State, Vec<Action>>,
    response: HashMap<State, u8>,
}
impl Cache {
    fn pick(&mut self, p: &Panel, s: State, w: &Weights) -> u8 {
        let opts = ENV.moves(&s);
        if opts.as_slice().len() == 1 {
            return opts.as_slice()[0];
        }
        let rows = self.actions.entry(s).or_insert_with(|| features(p, s));
        let mut best = i32::MIN;
        let mut choice = 64;
        for r in rows.iter() {
            let a = r.score(w);
            if a > best {
                best = a;
                choice = r.m
            }
        }
        choice
    }
    fn guaranteed(&mut self, p: &Panel, s: State, w: &Weights) -> bool {
        if let Some(z) = ENV.outcome(&s) {
            return z > 0.;
        }
        let a = self.pick(p, s, w);
        let t = ENV.play(&s, a);
        if let Some(z) = ENV.outcome(&t) {
            return z < 0.;
        }
        ENV.moves(&t)
            .as_slice()
            .iter()
            .all(|&b| self.guaranteed(p, ENV.play(&t, b), w))
    }
    fn duel(&mut self, p: &Panel, mut s: State, w: &Weights, mut us: bool) -> u8 {
        loop {
            if let Some(z) = ENV.outcome(&s) {
                return (1. + if us { z } else { -z }) as u8;
            }
            let a = if us {
                self.pick(p, s, w)
            } else if let Some(&v) = self.response.get(&s) {
                v
            } else {
                let v = self.pick(p, s, &[0; 8]);
                self.response.insert(s, v);
                v
            };
            s = ENV.play(&s, a);
            us = !us;
        }
    }
}
fn main() {
    use std::io::{self, BufRead};
    let args: Vec<_> = std::env::args().collect();
    let p = Panel::load(&args[1]);
    assert_eq!(p.outputs.len(), 9);
    let rows: Vec<Vec<u64>> = io::stdin()
        .lock()
        .lines()
        .map(|line| {
            line.unwrap()
                .split_whitespace()
                .map(|x| x.parse().unwrap())
                .collect()
        })
        .collect();
    if args[2] == "fit" {
        assert_eq!(rows.len(), 120);
        for w in fits(&p, &rows) {
            println!("{w:?}")
        }
        return;
    }
    let weights: Vec<Weights> = fs::read_to_string(&args[3])
        .unwrap()
        .lines()
        .map(|line| {
            line.split_whitespace()
                .map(|x| x.parse().unwrap())
                .collect::<Vec<_>>()
                .try_into()
                .unwrap()
        })
        .collect();
    for v in &rows {
        let s = State {
            mine: v[0],
            theirs: v[1],
        };
        let mut cache = Cache::default();
        let mut line = String::new();
        match args[2].as_str() {
            "wins" => {
                assert_eq!((s.mine | s.theirs).count_ones(), 58);
                for w in &weights {
                    line.push(if cache.guaranteed(&p, s, w) { '1' } else { '0' });
                }
            }
            "duels" => {
                for w in &weights {
                    line.push(
                        (b'0' + cache.duel(&p, s, w, true) + cache.duel(&p, s, w, false)) as char,
                    )
                }
            }
            _ => panic!(),
        }
        println!("{line}");
    }
}
