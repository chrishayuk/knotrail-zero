//! What Zero learns about Othello pieces that stay. steady GAMES THREADS
use knotrail_zero::general::{games::Othello, mind::STEADY, steady::*};
fn main() {
    let a: Vec<usize> = std::env::args()
        .skip(1)
        .map(|x| x.parse().unwrap())
        .collect();
    let t = std::time::Instant::now();
    let see = |seed| watch(&Othello, a[0], 4, seed, a[1]);
    let rules = learn(&Othello, &see(1), &see(2), &Cfg::new(a[1]));
    let test = watch(&Othello, 20000, 4, 3, a[1]);
    let stays: usize = test
        .boards
        .iter()
        .map(|(b, x)| b.iter().zip(x).filter(|(c, x)| **c != 0 && !**x).count())
        .sum();
    for n in 1..=rules.len() {
        let (said, wrong) = tally(&Othello, &rules[..n], &test, a[1]);
        let w = |r: &Rule| {
            r.iter()
                .map(|q| {
                    format!(
                        "{}{:b}@({:+},{:+})",
                        if q.layer == STEADY { "steady " } else { "" },
                        q.mask,
                        q.dx,
                        q.dy
                    )
                })
                .collect::<Vec<_>>()
                .join(" & ")
        };
        println!("{n} rules: {said} pieces said to stay, {wrong} of them changed; {:.1}% of the {stays} that stayed | {}", 100. * (said - wrong) as f32 / stays as f32, w(&rules[n - 1]));
    }
    println!("{:.0} s", t.elapsed().as_secs_f32());
}
