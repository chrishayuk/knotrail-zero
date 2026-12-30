fn search(s: State, sims: u32, seed: u64, j: u64) -> mcts::Search<'static> {
    let mut tree = mcts::Search::new(
        ENV,
        s,
        mcts::Leaf::Rollout,
        mcts::Config::new(sims),
        Rng::of(911000 + sims as u64, seed, j),
    );
    tree.run();
    tree
}
fn describe(panel: &Panel, s: State, seed: u64, j: u64) -> Vec<u64> {
    let mv = panel.choices(s);
    let mask = panel.marked(s);
    let row = observer::probe(mv[0].into(), s.mine, s.theirs, mask, false);
    let mut signature = 0;
    for i in 0..48 {
        if observer::count(&row, i, i) > 0 {
            signature |= 1u64 << i
        }
    }
    let challenger = search(s, 16, seed, j).best().0;
    vec![
        s.mine,
        s.theirs,
        mv[0] as u64,
        mv[1] as u64,
        mv[2] as u64,
        mv[3] as u64,
        challenger as u64,
        signature,
        ENV.moves(&s).as_slice().len() as u64,
    ]
}
fn main() {
    use std::io::{self, BufRead};
    let args: Vec<_> = std::env::args().collect();
    let panel = Panel::load(&args[1]);
    assert_eq!(panel.outputs.len(), 4);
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
        if args[2] == "teach" {
            let mut visits = search(root, 64, v[2], v[3]).moves();
            visits.sort_by_key(|r| r.0);
            assert!(visits
                .iter()
                .map(|r| r.0)
                .eq(ENV.moves(&root).as_slice().iter().copied()));
            for (m, n, _) in visits {
                print!("{m} {n} ");
            }
            println!();
        } else if args[2] == "observe" {
            for x in describe(&panel, root, v[2], v[3]) {
                print!("{x} ")
            }
            println!();
        } else {
            assert_eq!(args[2], "paths");
            for i in 0..4 {
                let mut s = root;
                for j in 0..10 {
                    if ENV.outcome(&s).is_some() {
                        break;
                    }
                    if ENV.moves(&s).as_slice() == [64] {
                        s = ENV.play(&s, 64)
                    }
                    let record = describe(&panel, s, v[2], j);
                    let ms = ENV.moves(&s);
                    let random = ms.as_slice()[Rng::of(914444, v[2], j).below(ms.as_slice().len())];
                    let choice = match i {
                        1 => random,
                        2 => record[5] as u8,
                        3 if j == 0 => random,
                        _ => record[2] as u8,
                    };
                    print!("{i} {j} {choice} ");
                    for x in record {
                        print!("{x} ")
                    }
                    println!();
                    s = ENV.play(&s, choice);
                }
            }
            println!("end");
        }
    }
}
