thread_local! {
    static MODEL:Models=Models {
        base: BASE.map(|s| Policy::from_text(s).unwrap().compile(&ENV)),
        table: relations::Rules::new(TABLE.to_vec()),
        maps: std::array::from_fn(Field::new),
    };
}
#[no_mangle]
pub extern "C" fn legal_mask(mine: u64, theirs: u64) -> u64 {
    ENV.moves(&State { mine, theirs })
        .as_slice()
        .iter()
        .filter(|&&a| a < 64)
        .fold(0, |m, &a| m | (1 << a))
}
#[no_mangle]
pub extern "C" fn direct(mine: u64, theirs: u64, k: usize) -> u8 {
    let s = State { mine, theirs };
    let legal = ENV.moves(&s);
    if legal.n == 1 {
        return legal.m[0];
    }
    MODEL.with(|m| m.propose(s, legal.as_slice(), k))
}
#[no_mangle]
pub extern "C" fn after(mine: u64, theirs: u64, a: u8) -> u64 {
    ENV.play(&State { mine, theirs }, a).theirs
}
fn nbr(x: u64) -> u64 {
    let l = (x & 0xfefefefefefefefe) >> 1;
    let r = (x & 0x7f7f7f7f7f7f7f7f) << 1;
    l | r | ((l | r | x) << 8) | ((l | r | x) >> 8)
}
// Aggregates only on the immediate legal successor. No future board is played here.
#[no_mangle]
pub unsafe extern "C" fn observe(mine: u64, theirs: u64, a: u8, out: *mut i32) {
    let s = ENV.play(&State { mine, theirs }, a);
    let us = s.theirs;
    let them = s.mine;
    let empty = !(us | them);
    let places = legal_mask(them, us);
    let ours = legal_mask(us, them);
    let mask = MODEL.with(|m| m.table.complete(us, them, 0, 64, true));
    let touched = us ^ mine;
    let around = nbr(1 << a);
    let mut z = Vec::new();
    for field in [
        touched,
        us,
        them,
        empty,
        places,
        ours,
        places & ours,
        ours | places,
        touched & mask,
        us & mask,
        them & mask,
        us & nbr(empty),
        them & nbr(empty),
        touched & nbr(empty),
        around & us,
        around & them,
        around & empty,
        around,
        us & nbr(places),
        them & nbr(ours),
    ] {
        z.push(field.count_ones() as i32)
    }
    for (points, owner, rival) in [(places, them, us), (ours, us, them)] {
        let mut total = 0;
        let mut biggest = 0;
        for p in 0..64 {
            if (points >> p) & 1 == 0 {
                continue;
            }
            let count = (nbr(1 << p) & rival).count_ones() as i32;
            total += count;
            biggest = biggest.max(count);
        }
        z.extend([total, biggest, (owner & nbr(points)).count_ones() as i32]);
    }
    assert_eq!(z.len(), 26);
    std::ptr::copy_nonoverlapping(z.as_ptr(), out, z.len());
}
