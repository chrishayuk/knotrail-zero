pub fn encode(k: usize) {
    let p = entry(k);
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let t: Vec<_> = row
            .split_whitespace()
            .map(|x| x.parse::<u64>().unwrap())
            .collect();
        let s = State {
            mine: t[2],
            theirs: t[3],
        };
        let ms = ENV.moves(&s);
        assert_eq!(ms.as_slice().len() * 2, t.len() - 4);
        print!("{}", witness(s, 0, 64));
        for (&a, q) in ms.as_slice().iter().zip(t[4..].chunks(2)) {
            assert_eq!(u64::from(a), q[0]);
            if a < 64 {
                print!(" {}", p.raw(&s, ENV.landing(&s, a)));
            }
        }
        println!();
    }
}
