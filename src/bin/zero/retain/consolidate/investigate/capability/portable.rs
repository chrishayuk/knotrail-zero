//! Portable direct players. The two policy texts and one integer are all
//! the deployment needs. No training data, graph evidence or search engine.
use super::*;
struct Bundle {
    split: u32,
    early: Policy,
    late: Policy,
}
impl Bundle {
    fn encode(&self) -> String {
        format!(
            "zero-phase-v1 {}\n{}late\n{}",
            self.split,
            self.early.to_text(),
            self.late.to_text()
        )
    }
    fn decode(text: &str) -> Option<Self> {
        let (first, rest) = text.split_once('\n')?;
        let split = first.strip_prefix("zero-phase-v1 ")?.parse().ok()?;
        let (early, late) = rest.split_once("late\n")?;
        let early = Policy::from_text(early)?;
        let late = Policy::from_text(late)?;
        if split > 43 || early.terms.is_empty() || late.terms.is_empty() {
            return None;
        }
        Some(Self { split, early, late })
    }
    fn player(&self) -> Player {
        gate::route(&self.early, &self.late, self.split)
    }
}
fn load(d: &Dirs, seed: u64) -> Bundle {
    let path = format!("{}/players/{seed}.zero", d.out);
    Bundle::decode(&fs::read_to_string(path).expect("read frozen policy")).expect("valid policy")
}
pub(super) fn package(d: &Dirs) {
    fs::create_dir_all(format!("{}/players", d.out)).unwrap();
    for seed in ALL {
        let path = folder(d, seed);
        let table = fs::read_to_string(format!("{}/publish-{seed}.txt", d.out)).unwrap();
        let row: Vec<_> = table
            .lines()
            .find(|x| x.starts_with("500 route "))
            .unwrap()
            .split_whitespace()
            .collect();
        let bundle = Bundle {
            split: row[3].parse().unwrap(),
            early: read(&path, 500, "route").policy,
            late: read(&path, 100, "reference").policy,
        };
        assert_eq!(
            bundle.early.terms.len() + bundle.late.terms.len(),
            row[8].parse::<usize>().unwrap()
        );
        fs::write(format!("{}/players/{seed}.zero", d.out), bundle.encode()).unwrap();
        let back = load(d, seed);
        assert_eq!(back.split, bundle.split);
        assert_eq!(back.early, bundle.early);
        assert_eq!(back.late, bundle.late);
        let p = back.player();
        let mut roots = HashMap::new();
        for prefix in ["", "more-"] {
            let file =
                |name: &str| fs::read_to_string(format!("{}/{prefix}{name}.txt", d.out)).unwrap();
            for line in file("roots").lines().skip(1) {
                let f: Vec<_> = line.split_whitespace().collect();
                roots.insert(
                    format!("{}-{}", f[0], f[1]),
                    State {
                        mine: f[2].parse().unwrap(),
                        theirs: f[3].parse().unwrap(),
                    },
                );
            }
            let mut n = 0;
            for line in file("proof").lines().skip(1) {
                let beginning = if prefix.is_empty() {
                    "500 route "
                } else {
                    "route "
                };
                let Some(rest) = line.strip_prefix(&format!("{seed} {beginning}")) else {
                    continue;
                };
                let f: Vec<_> = rest.split_whitespace().collect();
                let s = roots[&format!("{}-{}", f[0], f[1])];
                let (z, calls, witness) = check(&p, s);
                assert_eq!(format!("{z} {calls} {witness}"), f[2..].join(" "));
                n += 1;
            }
            assert_eq!(n, if prefix.is_empty() { 1200 } else { 600 });
        }
    }
}
pub(super) fn play(d: &Dirs, args: &[String]) {
    let seed = arg(args, "seed", 101);
    let bundle = load(d, seed);
    let moves = arg(args, "moves", String::new());
    let mut s = C4.start();
    for x in moves.bytes() {
        if !(b'1'..=b'7').contains(&x)
            || C4.outcome(&s).is_some()
            || !C4.moves(&s).as_slice().contains(&(x - b'1'))
        {
            eprintln!("Illegal game. Supply one-based columns for an open position.");
            return;
        }
        s = C4.play(&s, x - b'1');
    }
    if C4.outcome(&s).is_some() {
        eprintln!("The game has ended.");
        return;
    }
    let policy = if C4.ply(&s) < bundle.split {
        "early"
    } else {
        "reference"
    };
    println!(
        "seed {seed}, {policy} policy, column {}, zero simulations",
        1 + pick(&bundle.player(), s)
    );
}
