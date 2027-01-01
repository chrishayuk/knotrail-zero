// All proposals are made against the same frozen incumbent. Outcomes never
// enter the policy. The verifier calls this same policy for each possible reply.
const ARMS: usize = 9;
#[derive(Clone, Copy)]
struct Live {
    actions: [u8; ARMS],
    offers: usize,
    distinct: usize,
}
struct Study {
    configs: Vec<(Panel, [f64; 4])>,
    models: Vec<Model>,
    cache: HashMap<State, Live>,
}
impl Study {
    fn evaluate(&self, s: State) -> Live {
        let mut actions = [u8::MAX; ARMS];
        let mut highest = [0.; ARMS];
        let mut offered = Vec::new();
        let mut distinct = HashSet::new();
        for (j, (p, offset)) in self.configs.iter().enumerate() {
            let d = decide(p, s);
            let base = d.rows[d.a].m;
            if j == 0 {
                actions.fill(base)
            }
            assert_eq!(base, actions[0]);
            if d.a == d.b {
                continue;
            }
            let choice = d.rows[d.b].m;
            offered.push(choice);
            distinct.insert(choice);
            let f = context(s, &d);
            let avg = |k: usize| {
                self.models[k..k + 3]
                    .iter()
                    .map(|m| m.alpha(&f))
                    .sum::<f64>()
                    / 3.
            };
            let x = avg(11);
            let y = avg(14);
            let corrected = x + offset[0];
            let values = [
                0.,
                x,
                y,
                offset[2],
                offset[3],
                x + offset[1],
                if j < 1 { corrected } else { 0. },
                if j < 2 { corrected } else { 0. },
                corrected,
            ];
            for i in 1..ARMS {
                if values[i] > highest[i] {
                    actions[i] = choice;
                    highest[i] = values[i];
                }
            }
        }
        Live {
            actions,
            offers: offered.len(),
            distinct: distinct.len(),
        }
    }
    fn pick(&mut self, s: State) -> Live {
        if let Some(r) = self.cache.get(&s) {
            return *r;
        }
        let r = self.evaluate(s);
        self.cache.insert(s, r);
        r
    }
    fn win(&mut self, s: State, arm: usize) -> bool {
        if let Some(z) = ENV.outcome(&s) {
            return z > 0.;
        }
        let a = self.pick(s).actions[arm];
        let next = ENV.play(&s, a);
        if let Some(z) = ENV.outcome(&next) {
            return z < 0.;
        }
        ENV.moves(&next)
            .as_slice()
            .iter()
            .all(|&m| self.win(ENV.play(&next, m), arm))
    }
    fn run(&mut self, mut s: State, arm: usize, mut us: bool, counts: &mut [usize; 5]) -> i32 {
        loop {
            if let Some(z) = ENV.outcome(&s) {
                return 1 + if us { z as i32 } else { -(z as i32) };
            }
            let r = self.pick(s);
            let a = r.actions[if us { arm } else { 0 }];
            if us {
                counts[0] += 1;
                counts[1] += usize::from(r.offers > 0);
                counts[2] += usize::from(r.offers > 1);
                counts[3] += usize::from(r.distinct > 1);
                counts[4] += usize::from(a != r.actions[0]);
            }
            s = ENV.play(&s, a);
            us = !us;
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let models = fs::read_to_string(&args[1])
        .unwrap()
        .lines()
        .map(Model::parse)
        .collect();
    let configs = fs::read_to_string(&args[2])
        .unwrap()
        .lines()
        .map(|line| {
            let mut row = line.split_whitespace();
            let p = Panel::load(row.next().unwrap());
            (
                p,
                std::array::from_fn(|_| row.next().unwrap().parse().unwrap()),
            )
        })
        .collect();
    let mut study = Study {
        models,
        configs,
        cache: HashMap::new(),
    };
    assert_eq!(study.configs.len(), 3);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut v = line.split_whitespace().map(|x| x.parse().unwrap());
        let s = State {
            mine: v.next().unwrap(),
            theirs: v.next().unwrap(),
        };
        study.cache.clear();
        let r = study.pick(s);
        if args[3] == "roots" {
            let w: [u8; ARMS] = std::array::from_fn(|i| u8::from(study.win(s, i)));
            println!("[{:?},{w:?},{},{}]", r.actions, r.offers, r.distinct)
        } else {
            let mut counts = [[0; 5]; ARMS];
            let v: [i32; ARMS] = std::array::from_fn(|i| {
                study.run(s, i, true, &mut counts[i]) + study.run(s, i, false, &mut counts[i])
            });
            assert_eq!(v[0], 2);
            println!("[{v:?},{counts:?}]")
        }
    }
}
