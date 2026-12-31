// Both policies are fixed search-free VALUE fits. Their indices in Models
// are reversed relative to our research labels (A=1, B=0).
impl Models {
    fn follow(&self, mut s: State, fit: usize, opponent: usize, mut rng: Rng) -> i32 {
        let mut sign = 1;
        loop {
            if let Some(z) = ENV.outcome(&s) {
                return sign * z as i32;
            }
            let legal = ENV.moves(&s);
            let ms = legal.as_slice();
            let m = if ms == [64] {
                64
            } else if sign == 1 {
                self.propose(s, ms, fit)
            } else if opponent < 2 {
                self.propose(s, ms, 1 - opponent)
            } else {
                ms[rng.below(ms.len())]
            };
            s = ENV.play(&s, m);
            sign = -sign;
        }
    }
    fn witness(&self, s: State, seed: u64, ply: u64) -> (usize, u32) {
        let mut lines = 0;
        for opponent in 0..6 {
            let rng = Rng::of(985400 + opponent as u64, seed, ply);
            lines += 1;
            if self.follow(s, 1, opponent, rng.clone()) <= 0 {
                lines += 1;
                if self.follow(s, 0, opponent, rng) > 0 {
                    return (0, lines);
                }
            }
        }
        (1, lines)
    }
}
fn main() {
    let engine = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let mut f = line.split_whitespace();
        let s = State {
            mine: f.next().unwrap().parse().unwrap(),
            theirs: f.next().unwrap().parse().unwrap(),
        };
        let mode = f.next().unwrap();
        let seed = f.next().unwrap().parse().unwrap();
        let ply = f.next().unwrap().parse().unwrap();
        let fixed = f.next().unwrap().parse().unwrap();
        let us = f.next().unwrap().parse().unwrap();
        let previous: usize = f.next().unwrap().parse().unwrap(); // 2 = unbound
        assert!(f.next().is_none());
        let start = cpu();
        let late = (s.mine | s.theirs).count_ones() >= 56;
        let (fit, lines) = match (late, mode) {
            (false, _) | (_, "base") => (0, 0),
            (_, "static") => (1, 0),
            (_, "commit" | "literal") if previous < 2 => (previous, 0),
            (_, "commit" | "literal" | "renew") => engine.witness(s, seed, ply),
            _ => panic!("invalid role"),
        };
        let investigation = if lines == 0 { 0.0 } else { cpu() - start };
        let (m, n) = if late && mode == "literal" {
            (engine.propose(s, ENV.moves(&s).as_slice(), fit), 0)
        } else {
            engine.decide(s, "guided", seed, ply, fixed, start, us, fit)
        };
        let charged = cpu() - start;
        let binding = if late { fit } else { 2 };
        println!("{m} {n} {charged} {binding} {lines} {investigation}");
    }
}
