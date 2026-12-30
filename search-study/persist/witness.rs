//! Generic local compatibility with a learned table of possible events.
//! SITES[target][direction] and PATTERNS are generated from observation.
include!("table.rs");
fn witness(s: State, base: u64, limit: usize) -> u64 {
    let occupied = s.mine | s.theirs;
    let mut known = base & occupied;
    for _ in 0..limit {
        let mut pending = occupied & !known;
        let mut add = 0;
        while pending != 0 {
            let a = pending.trailing_zeros() as u8;
            pending &= pending - 1;
            let same = if s.mine & (1 << a) != 0 {
                s.mine
            } else {
                s.theirs
            };
            let mut codes = [0u8; 8];
            for (j, (y, x)) in OFFSETS.iter().enumerate() {
                let b = offset(a, *y, *x);
                let key = if b == 0 {
                    0
                } else if b & occupied == 0 {
                    1
                } else {
                    2 + usize::from(same & b == 0) + 2 * usize::from(known & b != 0)
                };
                codes[j] = 1 << key;
            }
            let allowed = PATTERNS.iter().enumerate().any(|(i, row)| {
                SITES[a as usize][i] & !occupied != 0
                    && codes.iter().zip(row).all(|(v, m)| v & m != 0)
            });
            if !allowed {
                add |= 1 << a
            }
        }
        if add == 0 {
            break;
        }
        known |= add;
    }
    known | base
}
