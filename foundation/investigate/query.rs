// The adapter computes the full counterfactual table. The controller receives
// just the panel, followed by the outcomes at the indices it queries.
fn play_line(
    model: &Models,
    mut s: State,
    first: u8,
    reply: u8,
    opp: usize,
    cache: &mut HashMap<(State, usize), u8>,
) -> String {
    let mut line = format!("{first:02x}{reply:02x}");
    s = ENV.play(&ENV.play(&s, first), reply);
    let mut us = true;
    loop {
        if let Some(v) = ENV.outcome(&s) {
            let result = if us { v as i32 } else { -(v as i32) };
            return format!("[\"{line}\",{result}]");
        }
        let k = if us { 1 } else { opp };
        let m = *cache
            .entry((s, k))
            .or_insert_with(|| model.propose(s, ENV.moves(&s).as_slice(), k));
        line.push_str(&format!("{m:02x}"));
        s = ENV.play(&s, m);
        us = !us;
    }
}
fn readings(model: &Models, s: State) -> [u8; 4] {
    let legal = ENV.moves(&s);
    let ms = legal.as_slice();
    if ms.len() < 2 {
        return [*ms.first().unwrap_or(&255); 4];
    }
    let prior = &model.base[1];
    let mask = model.table.complete(s.mine, s.theirs, 0, 64, true);
    let best = |mark: Option<u64>| {
        *ms.iter()
            .rev()
            .max_by(|a, b| {
                let score = |m: u8| {
                    let raw = prior.raw(&s, 1 << m);
                    if let Some(p) = mark {
                        adjust(s, m, p, &model.maps[1].extra, raw)
                    } else {
                        raw
                    }
                };
                score(**a).total_cmp(&score(**b))
            })
            .unwrap()
    };
    [
        model.propose(s, ms, 1),
        best(None),
        best(Some(0)),
        best(Some(mask)),
    ]
}
fn arm(
    model: &Models,
    s: State,
    m: u8,
    opp: usize,
    seed: u64,
    seat: usize,
    cache: &mut HashMap<(State, usize), u8>,
) -> String {
    let q = ENV.play(&s, m);
    let legal = ENV.moves(&q);
    let mut order = legal.as_slice().to_vec();
    order.sort_by_key(|&mv| Rng::of(seed, 10 + seat as u64, mv as u64).draw());
    let pool = &order[..4];
    let mask = model.table.complete(q.mine, q.theirs, 0, 64, true);
    let mut fields = vec![];
    model.maps[1].fill(q, mask, &mut fields);
    assert!(fields.len() < 128);
    let mut scores = Vec::new();
    let mut options = pool.to_vec();
    options.sort();
    while !options.is_empty() {
        let mv = model.propose(q, &options, 1);
        scores.push(pool.iter().position(|&a| a == mv).unwrap());
        options.retain(|&a| a != mv)
    }
    let patterns: Vec<u128> = pool
        .iter()
        .map(|a| {
            fields
                .iter()
                .enumerate()
                .fold(0u128, |v, (j, f)| v | (((f >> a) & 1) as u128) << j)
        })
        .collect();
    let panel: Vec<_> = pool
        .iter()
        .map(|a| readings(model, ENV.play(&q, *a)))
        .collect();
    let probes: Vec<_> = pool
        .iter()
        .map(|a| play_line(model, s, m, *a, 1, cache))
        .collect();
    let other: Vec<_> = legal
        .as_slice()
        .iter()
        .copied()
        .filter(|a| !pool.contains(a))
        .collect();
    let labels = [legal.as_slice(), &other]
        .map(|ms| play_line(model, s, m, model.propose(q, ms, opp), opp, cache));
    format!("{{\"pool\":{pool:?},\"patterns\":{patterns:?},\"panel\":{panel:?},\"order\":{scores:?},\"probe\":[{}],\"test\":[{}]}}",probes.join(","),labels.join(","))
}
fn main() {
    let model = Models {
        base: BASE.map(|p| Policy::from_text(p).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for text in std::io::stdin().lines() {
        let text = text.unwrap();
        let mut parts = text.split_whitespace();
        let root = parts.next().unwrap();
        let seed = parts.next().unwrap().parse::<u64>().unwrap();
        let opp = parts.next().unwrap().parse::<usize>().unwrap();
        let mut start = ENV.start();
        for i in (0..root.len()).step_by(2) {
            start = ENV.play(&start, u8::from_str_radix(&root[i..i + 2], 16).unwrap())
        }
        let mut seats = Vec::new();
        let mut cache = HashMap::new();
        for seat in 0..2 {
            let mut path = root.to_string();
            let mut s = start;
            loop {
                let us = path.len() / 2 % 2 == seat;
                if let Some(v) = ENV.outcome(&s) {
                    let result = if us { v as i32 } else { -(v as i32) };
                    seats.push(format!("[\"{path}\",{result}]"));
                    break;
                }
                let n = 64 - (s.mine | s.theirs).count_ones();
                let mv = if us {
                    let (pair, x) = offer(&model, s, 1);
                    if pair[0] != pair[1]
                        && (16..=40).contains(&n)
                        && switch(1, &x)
                        && pair
                            .iter()
                            .all(|a| ENV.moves(&ENV.play(&s, *a)).as_slice().len() >= 5)
                    {
                        let arms = pair.map(|m| arm(&model, s, m, opp, seed, seat, &mut cache));
                        seats.push(format!(
                            "[\"{path}\",{n},{pair:?},{x:?},[{}]]",
                            arms.join(",")
                        ));
                        break;
                    }
                    pair[0]
                } else {
                    model.propose(s, ENV.moves(&s).as_slice(), opp)
                };
                s = ENV.play(&s, mv);
                path.push_str(&format!("{mv:02x}"))
            }
        }
        println!("[{}]", seats.join(","))
    }
}
