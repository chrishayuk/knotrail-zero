use super::*;
use knotrail_zero::exam::questions_from;
// Keep the last policy fixed outside the intervention interval.
fn window(i: usize, lo: usize, hi: usize) -> Selector {
    let last = || Box::new(Selector::Expert(99));
    Selector::Split(
        hi,
        last(),
        Box::new(Selector::Split(lo, Box::new(Selector::Expert(i)), last())),
    )
}
fn scale(d: &Dirs, s: u64, ps: &[Policy]) {
    let path = pairs(&archive(), s);
    let input: Vec<_> = fs::read_to_string(format!("{path}/boards"))
        .unwrap()
        .lines()
        .step_by(5)
        .map(|l| {
            let (a, b) = l.split_once(' ').unwrap();
            State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }
        })
        .collect();
    let mut out=log(d,&format!("scale-{s}"),"policies templates independent_terms shared_bytes separate_bytes shared_text separate_text shared_us separate_us checks");
    let compiled: Vec<_> = ps.iter().map(|p| p.compile(&C4)).collect();
    for n in [2, 5, 10, 50, 100] {
        let ix: Vec<_> = (0..n).map(|i| 99 * i / (n - 1)).collect();
        let rows: Vec<_> = ix.iter().map(|&i| ps[i].clone()).collect();
        let dictionary = Dictionary::new(&C4, &rows);
        let separate: Vec<_> = ix
            .iter()
            .map(|&i| Player::Direct(Arc::new(compiled[i].clone())))
            .collect();
        let text = encode(&rows, &Selector::Phases);
        assert_eq!(decode(&text).unwrap().0, rows);
        let mut times = [vec![], vec![]];
        let mut results = [vec![], vec![]];
        for rep in 0..4 {
            for j in [rep % 2, 1 - rep % 2] {
                let start = cpu();
                results[j] = input
                    .iter()
                    .enumerate()
                    .map(|(r, &b)| {
                        if j == 0 {
                            dictionary.choose(&C4, &b, r % n)
                        } else {
                            pick(&separate[r % n], b)
                        }
                    })
                    .collect();
                times[j].push((cpu() - start) * 1e6 / input.len() as f64);
            }
            assert_eq!(results[0], results[1]);
        }
        let avg = |i: usize| times[i].iter().sum::<f64>() / 4.;
        writeln!(
            out,
            "{n} {} {} {} {} {} {} {:.4} {:.4} {}",
            rows.last().unwrap().terms.len(),
            rows.iter().map(|p| p.terms.len()).sum::<usize>(),
            dictionary.bytes(),
            ix.iter().map(|&i| compiled[i].bytes()).sum::<usize>(),
            text.len(),
            rows.iter().map(|p| p.to_text().len()).sum::<usize>(),
            avg(0),
            avg(1),
            input.len()
        )
        .unwrap();
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let (qs, _) = questions_from(&C4, 1200, 1_000_000, threads, 1500002);
    let mut questions = log(d, "questions", "mine theirs value");
    for q in &qs {
        writeln!(questions, "{} {} {}", q.s.mine, q.s.theirs, q.value).unwrap()
    }
    let mut out = log(
        d,
        "profile",
        "seed step opening_x2 middle_x2 late_x2 draws_saved draws wins_kept wins",
    );
    for s in ALL {
        let ps = history(s);
        scale(d, s, &ps);
        let dict = Arc::new(Dictionary::new(&C4, &ps));
        for row in par::map(&(0..100).collect::<Vec<usize>>(), threads, |_, &i| {
            let [a, b, c] = [(0, 12), (12, 24), (24, 42)].map(|(lo, hi)| {
                let p = routed(&dict, window(i, lo, hi));
                let z = play_match(&C4, &p, &Player::rollout(64), 48, 4, 1500003, 1);
                2 * z.wins + z.draws
            });
            let mut counts = [0; 4];
            for q in qs.iter().filter(|q| q.is_open() && q.value >= 0) {
                let m = dict.choose(&C4, &q.s, i);
                let j = 2 * q.value as usize;
                counts[j] += usize::from(q.is_kept_by(m));
                counts[j + 1] += 1;
            }
            let [x, y, u, v] = counts;
            format!("{s} {} {a} {b} {c} {x} {y} {u} {v}", 5 * (i + 1))
        }) {
            writeln!(out, "{row}").unwrap()
        }
        out.flush().unwrap()
    }
}
