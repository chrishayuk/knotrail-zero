// Only linked into the separate qualification executable. The learner receives no outcomes.
// Scores are from the perspective of the current side to move, so a pass switches signs.
fn solved(s: State) -> i8 {
    if let Some(x) = ENV.outcome(&s) {
        return x as i8;
    }
    let mut high = -1;
    for &a in ENV.moves(&s).as_slice() {
        high = high.max(-solved(ENV.play(&s, a)));
        if high == 1 {
            break;
        }
    }
    high
}
fn force(r: &Run, p: &Player, s: State, own: bool) -> i8 {
    if let Some(x) = ENV.outcome(&s) {
        return x as i8;
    }
    if own {
        let a = r.best(s, p);
        return -force(r, p, ENV.play(&s, a), false);
    }
    let mut high = -1;
    for &a in ENV.moves(&s).as_slice() {
        high = high.max(-force(r, p, ENV.play(&s, a), true));
        if high == 1 {
            break;
        }
    }
    high
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let r = Run::open(args[1].parse().unwrap(), &args[2]);
    for line in std::io::stdin().lines() {
        let v: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let s = State {
            mine: v[0],
            theirs: v[1],
        };
        assert_eq!((s.mine | s.theirs).count_ones(), 58);
        let mut oracle = [-2; 65];
        for &m in ENV.moves(&s).as_slice() {
            let w = -solved(ENV.play(&s, m));
            oracle[m as usize] = w;
            print!("{m} {w} ");
        }
        print!("|");
        for p in &r.variants {
            let a = r.best(s, p);
            let z = force(&r, p, s, true);
            assert!(z <= oracle[a as usize]);
            print!(" {a} {z}");
        }
        println!()
    }
}
