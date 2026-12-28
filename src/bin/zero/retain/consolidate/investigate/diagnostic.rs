//! Solver-only comparison. Nothing else in training reads these outputs.
use super::*;
use knotrail_zero::solve::Solver;
fn incorrect(s: State, line: &str) -> (Option<usize>, u64) {
    let mut solver = Solver::new(C4, 1_000_000);
    let mut t = s;
    let mut nodes = 0;
    // The root is already a proved win. An opponent move cannot spoil a
    // guaranteed victory, so check the value after each own choice in order.
    for (j, c) in line.bytes().enumerate() {
        t = C4.play(&t, c - b'1');
        if j % 2 == 0 {
            let z = solver.solve(&t);
            nodes += solver.nodes;
            match z {
                Some(-1) => {}
                Some(_) => return (Some(j / 2), nodes),
                None => return (None, nodes),
            }
        }
    }
    unreachable!("a legal refutation must contain a nonwinning move")
}
pub(super) fn run(d: &Dirs, seed: u64) {
    let path = dir(d, seed);
    let m = read(&path, 100, "slow");
    let mut out = log(
        d,
        &format!("diagnostic-{seed}"),
        "mine theirs divergence incorrect nodes selected",
    );
    let mut targets = vec![];
    let start = cpu();
    for row in fs::read_to_string(format!("{}/cases-{seed}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let fields: Vec<_> = row.split_whitespace().collect();
        if fields[7] == "-" {
            continue;
        }
        let root = State {
            mine: fields[0].parse().unwrap(),
            theirs: fields[1].parse().unwrap(),
        };
        let line = fields[6];
        let first = fields[7].parse().unwrap();
        let (bad, nodes) = incorrect(root, line);
        let index = bad.unwrap_or(first);
        assert!(index >= first);
        let s = line
            .bytes()
            .take(2 * index)
            .fold(root, |s, c| C4.play(&s, c - b'1'));
        targets.push(s);
        writeln!(
            out,
            "{} {} {first} {} {nodes} {index}",
            root.mine,
            root.theirs,
            bad.map_or("-".into(), |x| x.to_string())
        )
        .unwrap();
    }
    println!("seed {seed} diagnostic {:.3}s", cpu() - start);
    let mut book =
        Evaluator::create(Path::new(&format!("{path}/diagnostic.knotrail")), &C4).unwrap();
    book.install_mind(&m, "diagnostic only").unwrap();
    let candidate = rehearsal(&m, &targets, seed);
    let pin = private(&mut book, &candidate);
    save(&path, 100, "solver", &candidate);
    fs::write(format!("{}/solver-{seed}.txt", d.out), pin + "\n").unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn diverging_on_the_first_move_can_preserve_the_win() {
        let root = State {
            mine: 6597305320786,
            theirs: 8856227035693,
        };
        assert_eq!(incorrect(root, "6665").0, Some(1));
    }
}
