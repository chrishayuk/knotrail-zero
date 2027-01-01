struct Term {
    gate: usize,
    w: f64,
    i: usize,
    c: i8,
    j: i8,
    d: i8,
}
const PROBES: [(i8, i8); 8] = [
    (0, 1),
    (1, 1),
    (0, 2),
    (1, 2),
    (2, 2),
    (0, 3),
    (1, 3),
    (0, 4),
];
fn adjust(s: State, a: u8, mask: u64, terms: &[Term], prior: f64) -> f64 {
    let mut views = [[0i8; 8]; 8];
    for (i, view) in views.iter_mut().enumerate() {
        for (q, &(dy, dx)) in view.iter_mut().zip(&PROBES) {
            let (y, x) = if i & 1 == 0 { (dy, dx) } else { (dx, dy) };
            let b = offset(
                a,
                if i & 4 == 0 { -y } else { y },
                if i & 2 == 0 { -x } else { x },
            );
            *q = if b == 0 {
                0
            } else if b & s.mine != 0 {
                2
            } else if b & s.theirs != 0 {
                3
            } else {
                1
            };
            if mask & b != 0 {
                *q += 2
            }
        }
    }
    let n = (s.mine | s.theirs).count_ones();
    let active = [true, n <= 32, n > 32, n <= 48, n > 48];
    let test = |q: i8, c: i8| q == c || (q >= 4 && q - 2 == c);
    terms
        .iter()
        .filter(|t| active[t.gate])
        .fold(prior, |sum, t| {
            let count = views
                .iter()
                .filter(|v| test(v[t.i], t.c) && (t.j < 0 || test(v[t.j as usize], t.d)))
                .count();
            sum + t.w * (count as f64 / 8.)
        })
}
pub fn play(k: usize) {
    let p = entry(k);
    let prefix = if std::env::args().nth(3).is_some() {
        "control"
    } else {
        "policy"
    };
    let data = fs::read_to_string(format!("search-study/use/results/{prefix}-{k}.txt")).unwrap();
    let mut arms: [Vec<Term>; 2] = Default::default();
    for line in data.lines() {
        let v: Vec<_> = line.split_whitespace().collect();
        arms[v[0].parse::<usize>().unwrap()].push(Term {
            gate: v[1].parse().unwrap(),
            w: v[2].parse().unwrap(),
            i: v[3].parse().unwrap(),
            c: v[4].parse().unwrap(),
            j: v[5].parse().unwrap(),
            d: v[6].parse().unwrap(),
        })
    }
    let confirm = std::env::args().nth(3).is_some();
    let sims = std::env::args().nth(3).map_or(30, |x| x.parse().unwrap());
    let prog = Program::read(k);
    let old =
        fs::read_to_string(format!("search-study/persist/results/impact-{k}.weights")).unwrap();
    let original: Weights = old
        .lines()
        .nth(5)
        .unwrap()
        .split_whitespace()
        .skip(3)
        .map(|v| v.parse().unwrap())
        .collect::<Vec<_>>()
        .try_into()
        .unwrap();
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let (id, prefix) = row.split_once(' ').unwrap();
        let key = id.parse::<u64>().unwrap();
        let mut start = ENV.start();
        for i in (0..prefix.len()).step_by(2) {
            let a = u8::from_str_radix(&prefix[i..i + 2], 16).unwrap();
            assert!(ENV.moves(&start).as_slice().contains(&a));
            start = ENV.play(&start, a);
        }
        for arm in 0usize..(if confirm { 6 } else { 5 }) {
            for seat in 0..2 {
                let mut path = prefix.to_owned();
                let mut t = 0;
                let mut s = start;
                while ENV.outcome(&s).is_none() {
                    let r = Rng::of(if confirm { 676601 } else { 676401 }, key * 2 + seat, t);
                    let ops = ENV.moves(&s);
                    let ms = ops.as_slice();
                    let a = if t % 2 != seat {
                        let mut u = mcts::Search::new(
                            ENV,
                            s,
                            mcts::Leaf::Rollout,
                            mcts::Config::new(sims),
                            r,
                        );
                        u.run();
                        u.best().0
                    } else if ms.len() == 1 {
                        ms[0]
                    } else {
                        let mask = match arm {
                            1 => witness(s, 0, 64),
                            2 if confirm => prog.mask(s, 5) & (s.mine | s.theirs),
                            4 if confirm => witness(s, prog.mask(s, 5) & (s.mine | s.theirs), 1),
                            5 => witness(s, prog.mask(s, 5), 64),
                            3 => witness(s, 0, 1),
                            _ => 0,
                        };
                        let scores = ms
                            .iter()
                            .map(|&m| {
                                let z = p.raw(&s, ENV.landing(&s, m));
                                if arm == 5 {
                                    Candidate::new(&p, s, m, mask, 0.).score(&original)
                                } else if arm == 4 && !confirm {
                                    z
                                } else {
                                    adjust(s, m, mask, &arms[arm.min(1)], z)
                                }
                            })
                            .collect::<Vec<_>>();
                        if arm == 1 && key < 7004 {
                            println!(
                                "probe,{key},{seat},{t},{},{},{mask},{}",
                                s.mine,
                                s.theirs,
                                scores
                                    .iter()
                                    .map(|x| x.to_string())
                                    .collect::<Vec<_>>()
                                    .join(" ")
                            );
                        }
                        choose(&scores, ms, r).0
                    };
                    path += &format!("{a:02x}");
                    s = ENV.play(&s, a);
                    t += 1;
                }
                let v = ENV.outcome(&s).unwrap() as i32;
                let points = 1 + if t % 2 == seat { v } else { -v };
                println!("game,{key},{arm},{seat},{points},{path}");
            }
        }
    }
}
