// Compiled only inside a scratch copy of the frozen Othello adapter.
impl Models {
    fn propose(&self, s: State, moves: &[u8], k: usize) -> u8 {
        self.top_two(s, moves, k).0
    }
    fn after(&self, s: State, m: u8, opponent: usize, mut tape: Rng) -> i32 {
        let mut board = ENV.play(&s, m);
        let mut sign = -1;
        loop {
            if let Some(v) = ENV.outcome(&board) {
                return sign * v as i32;
            }
            let legal = ENV.moves(&board);
            let ms = legal.as_slice();
            let a = if ms.len() == 1 {
                ms[0]
            } else if sign == 1 {
                self.propose(board, ms, 1)
            } else if opponent < 2 {
                self.propose(board, ms, 1 - opponent)
            } else {
                ms[tape.below(ms.len())]
            };
            board = ENV.play(&board, a);
            sign = -sign;
        }
    }
}
fn main() {
    let model = Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let mut f = line.split_whitespace().map(|v| v.parse::<u64>().unwrap());
        let s = State {
            mine: f.next().unwrap(),
            theirs: f.next().unwrap(),
        };
        let legal = ENV.moves(&s);
        assert!(legal.as_slice().len() > 1);
        let (a, b, gap, vote, confidence) = model.top_two(s, legal.as_slice(), 1);
        print!("{a} {b} {gap} {vote} {confidence}");
        if let Some(seed) = f.next() {
            for k in 0..6 {
                let tape = Rng::of(seed, k as u64, 0);
                for m in [a, b] {
                    print!(" {}", model.after(s, m, k, tape.clone()));
                }
            }
        }
        println!();
    }
}
