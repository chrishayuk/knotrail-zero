//! Expose the exact ordered activation set behind each move score.
use knotrail_zero::{
    game::C4,
    mind::Mind,
    policy::{cell_of, fits},
};
use std::fmt::Write;
use std::io::{self, BufRead};
fn main() {
    let file = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "results/championship/direct.model".into());
    let model = Mind::from_text(&std::fs::read_to_string(file).unwrap()).unwrap();
    let fast = model.policy.compile(&C4);

    for row in io::stdin().lock().lines() {
        let line = row.unwrap();
        let s = line.bytes().fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        let mut record = String::new();
        for &c in C4.moves(&s).as_slice() {
            let bit = C4.landing(&s, c);
            let (x, y) = cell_of(&C4, bit);
            let mut total = 0.;
            write!(record, " {c}").unwrap();
            for (i, t) in model.policy.terms.iter().enumerate() {
                if fits(&C4, &t.template, &s, x, y) {
                    total += t.weight;
                    write!(record, ",{i}").unwrap();
                }
            }
            assert_eq!(total, fast.raw(&s, bit));
        }
        println!("{line}{record}");
    }
}
