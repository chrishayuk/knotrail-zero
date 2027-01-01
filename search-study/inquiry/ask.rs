// One generic executor. No game, outcomes or search in this process.
use std::io::{Read, Write};
const STEPS: [(i16, i16); 8] = [
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
];
fn main() {
    let mut data = Vec::new();
    std::io::stdin().read_to_end(&mut data).unwrap();
    let mut it = data.as_slice();
    let mut word = || {
        let value = u16::from_le_bytes(it[..2].try_into().unwrap()) as usize;
        it = &it[2..];
        value
    };
    let w = word();
    let h = word();
    let n = word();
    let count = word();
    let rules: Vec<[usize; 7]> = (0..count)
        .map(|_| std::array::from_fn(|_| word()))
        .collect();
    assert!(w * h <= 128);
    let ray: Vec<[u128; 8]> = (0..w * h)
        .map(|cell| {
            STEPS.map(|(dy, dx)| {
                let mut m = 0u128;
                let mut y = (cell / w) as i16 + dy;
                let mut x = (cell % w) as i16 + dx;
                while y >= 0 && y < h as i16 && x >= 0 && x < w as i16 {
                    m |= 1u128 << (y * w as i16 + x);
                    y += dy;
                    x += dx
                }
                m
            })
        })
        .collect();
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    let bytes = (w * h).div_ceil(8);
    let mut board = vec![0u128; n];
    let mut row = Vec::with_capacity(count);
    while !it.is_empty() {
        let a = it[0] as usize;
        let b = it[1] as usize;
        it = &it[2..];
        for mask in &mut board {
            let mut data = [0u8; 16];
            data[..bytes].copy_from_slice(&it[..bytes]);
            *mask = u128::from_le_bytes(data);
            it = &it[bytes..];
        }
        let next = |at: usize, dir: usize, t: usize| {
            let found = ray[at][dir] & board[t];
            if found == 0 {
                None
            } else if dir < 4 {
                Some(127 - found.leading_zeros() as usize)
            } else {
                Some(found.trailing_zeros() as usize)
            }
        };
        row.clear();
        for &[op, g, l, t, d, j, r] in &rules {
            let probe = |anchor: usize| -> i16 {
                if board[g] >> anchor & 1 == 0 {
                    return 0;
                }
                let read = |p| if (board[t] >> p) & 1u128 != 0 { 64 } else { 0 };
                if op == 0 {
                    return read(anchor);
                }
                if op == 1 {
                    return ((64 * board[t].count_ones() as usize + w * h / 2) / (w * h)) as i16;
                }
                if op == 5 {
                    let mask = ray[anchor][d];
                    if mask == 0 {
                        return 0;
                    }
                    return read(if d < 4 {
                        127 - mask.leading_zeros() as usize
                    } else {
                        mask.trailing_zeros() as usize
                    });
                }
                let Some(at) = next(anchor, d, l) else {
                    return 0;
                };
                if op == 2 {
                    return read(at);
                }
                let Some(dest) = next(at, r, j) else { return 0 };
                // Intervention keeps the second hit test but reads at the first match.
                if op == 3 {
                    read(dest)
                } else {
                    read(at)
                }
            };
            row.push((probe(b) - probe(a)) as i8 as u8);
        }
        out.write_all(&row).unwrap();
    }
}
