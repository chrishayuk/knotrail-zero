//! Frozen per-action activations for the isolated teacher diagnostic.
//! Reads only moves and templates, with no training targets.
use knotrail_zero::{
    game::C4,
    mind::Mind,
    policy::{cell_of, fits},
};
use std::io::{self, BufRead, Write};

fn main() {
    let path = std::env::args().nth(1).unwrap();
    let m = Mind::from_text(&std::fs::read_to_string(path).unwrap()).unwrap();
    let policy = m.policy.compile(&C4);
    let mut output = io::BufWriter::new(io::stdout().lock());
    let mut hits = vec![0u8; m.policy.terms.len()];
    for line in io::stdin().lock().lines() {
        let s = line
            .unwrap()
            .bytes()
            .fold(C4.start(), |s, c| C4.play(&s, c - b'0'));
        assert!(C4.outcome(&s).is_none());
        for &c in C4.moves(&s).as_slice() {
            let bit = C4.landing(&s, c);
            let (x, y) = cell_of(&C4, bit);
            let mut total = 0.;
            for (h, t) in hits.iter_mut().zip(&m.policy.terms) {
                *h = u8::from(fits(&C4, &t.template, &s, x, y));
                if *h == 1 {
                    total += t.weight;
                }
            }
            assert_eq!(total, policy.raw(&s, bit));
            output.write_all(&hits).unwrap();
        }
    }
    output.flush().unwrap();
}
