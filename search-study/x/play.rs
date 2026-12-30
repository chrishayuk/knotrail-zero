fn main() {
    use std::io::{self, BufRead};
    let args: Vec<_> = std::env::args().collect();
    let panel = Panel::load(&args[1]);
    for line in io::stdin().lock().lines() {
        let v: Vec<u64> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let root = State {
            mine: v[0],
            theirs: v[1],
        };
        let mut cache = HashMap::new();
        for i in 0..panel.outputs.len() {
            for side in 0..2 {
                let mut state = root;
                let mut ply = 0;
                while ENV.outcome(&state).is_none() {
                    let j = if ply % 2 == side { i } else { 0 };
                    let m = cache.entry(state).or_insert_with(|| panel.choices(state))[j];
                    print!("{m:02x}");
                    state = ENV.play(&state, m);
                    ply += 1;
                    assert!(ply <= 121)
                }
                print!(" ")
            }
        }
        println!()
    }
}
