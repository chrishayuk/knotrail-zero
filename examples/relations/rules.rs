//! A high-precision list fitted entirely from evidence. A predicate receives
//! credit only when every move it selects is acceptable. Exceptions stay
//! measurable even if several acceptable moves tie.
use crate::{
    board,
    miner::cells,
    observe::{Layout, View},
    player::write,
};
use knotrail_zero::game::State;
use std::fs;

pub struct Rules(pub Vec<(usize, u8)>);
impl Rules {
    pub fn load(path: &str) -> Self {
        Self(
            fs::read_to_string(path)
                .unwrap()
                .lines()
                .map(|r| {
                    let (a, b) = r.split_once(' ').unwrap();
                    (a.parse().unwrap(), b.parse().unwrap())
                })
                .collect(),
        )
    }
    pub fn run(&self, layout: &Layout, s: &State, b: &mut View) -> Option<[f32; 7]> {
        layout.observe(s, b);
        for &(id, mask) in &self.0 {
            let mut z = [f32::NEG_INFINITY; 7];
            let mut hit = false;
            for i in cells(b.legal) {
                if (1 << layout.fields[id].read(b, i)) & mask != 0 {
                    hit = true;
                    z[i % 8] = 1.;
                }
            }
            if hit {
                return Some(z);
            }
        }
        None
    }
}
pub fn discover(source: &str, layout: &Layout, min_count: usize, rate: f64, output: &str) {
    let text = fs::read_to_string(source).unwrap();
    let examples = text.lines().collect::<Vec<_>>();
    let mut view = layout.view();
    let fields = layout
        .fields
        .iter()
        .enumerate()
        .filter(|(_, f)| f.mirror() == **f)
        .collect::<Vec<_>>();
    let mut hits = vec![Vec::new(); fields.len()];
    // High four bits cover classes found on inferior moves, low four on any.
    for row in &examples {
        let mut f = row.split_ascii_whitespace();
        let s = board(f.nth(1).unwrap());
        let labels = f.next().unwrap().as_bytes();
        layout.observe(&s, &mut view);
        for (v, (_, field)) in hits.iter_mut().zip(&fields) {
            let mut seen = 0u8;
            for c in cells(view.legal) {
                let bit = 1 << field.read(&view, c);
                seen |= bit;
                if labels[c % 8] == b'0' {
                    seen |= bit << 4;
                }
            }
            v.push(seen);
        }
    }
    let mut keep = vec![true; examples.len()];
    let mut program = String::new();
    for _ in 0..16 {
        let mut best = (0, 0, 0, 0);
        for (j, states) in hits.iter().enumerate() {
            let mut hist = [0; 256];
            for (&k, &use_case) in states.iter().zip(&keep) {
                hist[k as usize] += usize::from(use_case);
            }
            for mask in 1u8..15 {
                let (mut count, mut bad) = (0, 0);
                for (k, &n) in hist.iter().enumerate() {
                    if k as u8 & mask != 0 {
                        count += n;
                        if ((k >> 4) as u8) & mask != 0 {
                            bad += n;
                        }
                    }
                }
                if count >= min_count && bad as f64 <= rate * count as f64 && count > best.0 {
                    best = (count, bad, j, mask);
                }
            }
        }
        let (count, bad, j, mask) = best;
        if count == 0 {
            break;
        }
        let (id, field) = fields[j];
        program.push_str(&format!("{id} {mask}\n"));
        println!("{id} {mask} {count} {bad} {field:?}");
        for (rem, &state) in keep.iter_mut().zip(&hits[j]) {
            *rem &= state & mask == 0;
        }
    }
    let residual = examples
        .iter()
        .zip(&keep)
        .filter(|(_, k)| **k)
        .map(|(r, _)| format!("{r}\n"))
        .collect::<String>();
    write(&format!("{output}.txt"), residual.as_bytes());
    write(&format!("{output}.rules"), program.as_bytes());
    let rules = Rules::load(&format!("{output}.rules"));
    for (r, k) in examples.iter().zip(keep) {
        let s = board(r.split_ascii_whitespace().nth(1).unwrap());
        assert_eq!(rules.run(layout, &s, &mut view).is_none(), k);
    }
}
