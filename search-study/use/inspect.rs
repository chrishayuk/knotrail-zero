// External only. Evaluate every move from an archived decision.
pub fn inspect(_k: usize) {
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let (a, b) = row.split_once(' ').unwrap();
        let s = State {
            mine: a.parse().unwrap(),
            theirs: b.parse().unwrap(),
        };
        assert!((s.mine | s.theirs).count_ones() >= 56);
        let ops = ENV.moves(&s);
        assert!(ops.as_slice().len() > 1);
        for &m in ops.as_slice() {
            print!("{m} {} ", -value(ENV.play(&s, m)));
        }
        println!();
    }
}
