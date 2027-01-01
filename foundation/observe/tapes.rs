// Appended only to a private copy of the pinned Othello branch adapter.
fn main() {
    let model = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let (root, id) = line.split_once(' ').unwrap();
        let seed: u64 = id.parse().unwrap();
        let mut start = ENV.start();
        for i in (0..root.len()).step_by(2) {
            start = ENV.play(&start, u8::from_str_radix(&root[i..i + 2], 16).unwrap());
        }
        let mut cache = HashMap::new();
        let mut get = |s| *cache.entry(s).or_insert_with(|| offer(&model, s, 1));
        let mut seats = Vec::new();
        for seat in 0..2 {
            let mut s = start;
            let mut path = root.to_owned();
            loop {
                if let Some(v) = ENV.outcome(&s) {
                    let score = if path.len() / 2 % 2 == seat {
                        v as i32
                    } else {
                        -(v as i32)
                    };
                    seats.push(format!("[\"{path}\",{score}]"));
                    break;
                }
                let (pair, x) = get(s);
                let n = 64 - (s.mine | s.theirs).count_ones();
                if path.len() / 2 % 2 == seat
                    && pair[0] != pair[1]
                    && (16..=40).contains(&n)
                    && switch(1, &x)
                {
                    let mask = model.table.complete(s.mine, s.theirs, 0, 64, true);
                    let mut fields = Vec::new();
                    for f in &model.maps {
                        f.fill(s, mask, &mut fields);
                    }
                    assert_eq!(fields.len(), NMAP);
                    let mut results = Vec::new();
                    for tape in 0..=8 {
                        for mv in pair {
                            let mut q = ENV.play(&s, mv);
                            let mut suffix = format!("{mv:02x}");
                            let mut who = 1 - seat;
                            loop {
                                if let Some(v) = ENV.outcome(&q) {
                                    let score = if who == seat { v as i32 } else { -(v as i32) };
                                    results.push(format!("[\"{suffix}\",{score}]"));
                                    break;
                                }
                                let mut rng = Rng::of(
                                    seed,
                                    seat as u64 * 16 + tape,
                                    (suffix.len() / 2) as u64,
                                );
                                let a = if tape > 0 && who != seat && rng.below(8) == 0 {
                                    let ms = ENV.moves(&q);
                                    let moves = ms.as_slice();
                                    moves[rng.below(moves.len())]
                                } else {
                                    get(q).0[0]
                                };
                                suffix.push_str(&format!("{a:02x}"));
                                q = ENV.play(&q, a);
                                who = 1 - who;
                            }
                        }
                    }
                    seats.push(format!(
                        "[\"{path}\",{n},{pair:?},{x:?},{fields:?},[{}]]",
                        results.join(",")
                    ));
                    break;
                }
                path.push_str(&format!("{:02x}", pair[0]));
                s = ENV.play(&s, pair[0]);
            }
        }
        println!("[{}]", seats.join(","));
    }
}
