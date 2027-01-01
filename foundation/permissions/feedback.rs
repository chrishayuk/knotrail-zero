// Four complete paths from the same opening. Bit 0 allows the first proposal,
// bit 1 the next proposal encountered on the chosen branch.
fn main() {
    let model = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let root = line.unwrap();
        let mut initial = ENV.start();
        for i in (0..root.len()).step_by(2) {
            initial = ENV.play(&initial, u8::from_str_radix(&root[i..i + 2], 16).unwrap());
        }
        let mut cache = HashMap::new();
        let mut records = vec![];
        for id in 0..RULES.len() {
            for seat in 0..2 {
                for mask in 0..4 {
                    let mut path = root.clone();
                    let mut s = initial;
                    let mut offers = vec![];
                    loop {
                        let who = path.len() / 2 % 2;
                        if let Some(z) = ENV.outcome(&s) {
                            records.push(format!(
                                "{} {} {} {}",
                                path,
                                if who == seat { z as i32 } else { -(z as i32) },
                                offers.first().unwrap_or(&-1),
                                offers.get(1).unwrap_or(&-1)
                            ));
                            break;
                        }
                        let (pair, x) = *cache.entry(s).or_insert_with(|| offer(&model, s, 1));
                        let mut m = pair[0];
                        if seat == who
                            && offers.len() < 2
                            && pair[0] != pair[1]
                            && (16..=40).contains(&(64 - (s.mine | s.theirs).count_ones()))
                            && switch(id, &x)
                        {
                            if mask & (1 << offers.len()) != 0 {
                                m = pair[1]
                            }
                            offers.push((path.len() / 2) as i32);
                        }
                        path.push_str(&format!("{:02x}", m));
                        s = ENV.play(&s, m);
                    }
                }
            }
        }
        println!("{}", records.join(";"));
    }
}
