fn offset(index: usize, y: i32, x: i32) -> u64 {
    let row = (index / 8) as i32 + y;
    let col = (index % 8) as i32 + x;
    if (0..8).contains(&row) && (0..8).contains(&col) {
        1u64 << (8 * row + col)
    } else {
        0
    }
}
const DELTAS: [(i32, i32); 8] = [
    (0, 1),
    (1, 1),
    (0, 2),
    (1, 2),
    (2, 2),
    (0, 3),
    (1, 3),
    (0, 4),
];
const EXTRA: [(i32, i32); 8] = [
    (2, 3),
    (3, 3),
    (1, 4),
    (2, 4),
    (3, 4),
    (4, 4),
    (0, 5),
    (1, 5),
];
fn at(i: usize, p: (i32, i32), k: usize) -> u64 {
    let (mut y, mut x) = p;
    if k & 1 != 0 {
        std::mem::swap(&mut y, &mut x);
    }
    offset(
        i,
        if k & 2 == 0 { y } else { -y },
        if k & 4 == 0 { x } else { -x },
    )
}
// Store eight orientation bits for each predicate. A conjunction uses
// the same orientation on both operands.
pub fn probe(index: usize, a: u64, b: u64, mark: u64, ordinary: bool) -> [i32; 12] {
    let mut active = [0u8; 48];
    for j in 0..8 {
        for k in 0..8 {
            let p = at(index, DELTAS[j], k);
            let cat = if p == 0 {
                0
            } else if p & (a | b) == 0 {
                1
            } else if p & a != 0 {
                2
            } else {
                3
            };
            active[j * 6 + cat] |= 1 << k;
            let q = if ordinary {
                at(index, EXTRA[j], k)
            } else {
                p & mark
            };
            if q & (a | b) != 0 {
                active[j * 6 + 4 + usize::from(q & b != 0)] |= 1 << k;
            }
        }
    }
    std::array::from_fn(|j| i32::from_le_bytes(active[4 * j..4 * j + 4].try_into().unwrap()))
}
#[inline]
pub fn count(row: &[i32], i: usize, j: usize) -> i32 {
    let col = |p: usize| row[p / 4].to_le_bytes()[p % 4];
    (col(i) & col(j)).count_ones() as i32
}
