//! One row per short list, gains in producer order.
use learn_qualification::PositiveSearch;
use std::io;
fn main() {
    for line in io::stdin().lines() {
        let mut s = PositiveSearch::new([]);
        for (i, v) in line.unwrap().split_whitespace().enumerate() {
            s.offer(i, true, || v.parse().unwrap());
        }
        let r = s.finish();
        println!("{} {}", r.examined, r.best.map_or(0, |(i, _)| i + 1));
    }
}
