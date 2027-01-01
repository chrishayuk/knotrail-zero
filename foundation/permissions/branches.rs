// Included after the pinned single-policy native adapter. No search.
use std::collections::HashMap;
type Offer = ([u8; 2], [i64; 15]);
type Rule = (bool, i64, usize, i64, bool, bool);
include!("rules.rs");
fn offer(engine: &Models, s: State, fit: usize) -> Offer {
    let legal = ENV.moves(&s);
    let ms = legal.as_slice();
    if ms.len() == 1 {
        return ([ms[0]; 2], [0; 15]);
    }
    let (a, b, g, v, c) = engine.top_two(s, ms, fit);
    let mut x = [0; 15];
    x[..3].copy_from_slice(&[g, v, c]);
    for (j, m) in [a, b].into_iter().enumerate() {
        let i = 3 + 6 * j;
        let (u, w) = ((m % 8) as i64, (m / 8) as i64);
        x[i] = u;
        x[i + 1] = w;
        for dy in -1..=1 {
            for dx in -1..=1 {
                if dy == 0 && dx == 0 {
                    continue;
                }
                let (r, t) = (u + dx, w + dy);
                let kind = if !(0..8).contains(&r) || !(0..8).contains(&t) {
                    3
                } else {
                    let mask = 1u64 << (r + 8 * t);
                    if s.mine & mask != 0 {
                        1
                    } else if s.theirs & mask != 0 {
                        2
                    } else {
                        0
                    }
                };
                x[i + 2 + kind] += 1;
            }
        }
    }
    ([a, b], x)
}
fn switch(id: usize, x: &[i64; 15]) -> bool {
    let mut live = [false; 10];
    let mut answer = false;
    for (i, &(accepted, parent, f, cut, above, challenge)) in RULES[id].iter().enumerate() {
        live[i] = accepted && (parent < 0 || live[parent as usize]) && ((x[f] > cut) == above);
        if live[i] {
            answer = challenge
        }
    }
    answer
}
fn main() {
    let model = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let mut args = line.split_whitespace();
        let root = args.next().unwrap();
        let mut initial = ENV.start();
        for i in (0..root.len()).step_by(2) {
            initial = ENV.play(&initial, u8::from_str_radix(&root[i..i + 2], 16).unwrap());
        }
        let opponent: usize = args.next().unwrap().parse().unwrap();
        let quick: bool = args.next().unwrap() == "limited";
        let mut cache = HashMap::new();
        let mut get = |s, k| *cache.entry((s, k)).or_insert_with(|| offer(&model, s, k));
        let mut records = vec![];
        for id in args.map(|q| q.parse::<usize>().unwrap()) {
            for seat in 0..2 {
                let mut path = root.to_owned();
                let mut s = initial;
                let mut choices = vec![];
                let mut uses = 0;
                loop {
                    let side = path.len() / 2 % 2;
                    if let Some(v) = ENV.outcome(&s) {
                        choices.push(format!(
                            "{} {}",
                            path,
                            if side == seat { v as i32 } else { -(v as i32) }
                        ));
                        break;
                    }
                    let (pair, x) = get(s, if side == seat { 1 } else { opponent });
                    let n = 64 - (s.mine | s.theirs).count_ones();
                    let change = side == seat
                        && pair[0] != pair[1]
                        && (16..=40).contains(&n)
                        && switch(id, &x);
                    if change {
                        if !quick || uses < 2 {
                            let mut fork = path.clone();
                            let mut q = s;
                            let mut who = side;
                            while ENV.outcome(&q).is_none() {
                                let m = get(q, if who == seat { 1 } else { opponent }).0[0];
                                fork.push_str(&format!("{:02x}", m));
                                q = ENV.play(&q, m);
                                who ^= 1;
                            }
                            let z = ENV.outcome(&q).unwrap() as i32;
                            choices.push(format!(
                                "{} {} {} {} {} {} {} {} {}",
                                fork,
                                if who == seat { z } else { -z },
                                path.len() / 2,
                                n,
                                x[0],
                                x[1],
                                x[2],
                                pair[0],
                                pair[1]
                            ));
                        }
                        uses += 1;
                    }
                    let a = pair[change as usize];
                    path.push_str(&format!("{:02x}", a));
                    s = ENV.play(&s, a)
                }
                records.push(choices.join(","))
            }
        }
        println!("{}", records.join(";"))
    }
}
