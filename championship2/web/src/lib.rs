//! Browser interface. Six words of seven packed three-bit column indices.
use std::cell::RefCell;
use zero_iii::{parse, Engine, Role};
thread_local! {
    static PLAYERS: RefCell<[Engine;3]> = RefCell::new([Role::Direct,Role::Guided,Role::Champion].map(Engine::new));
}

#[no_mangle]
pub extern "C" fn choose(
    role: u32,
    sims: u32,
    len: u32,
    a: u32,
    b: u32,
    c: u32,
    d: u32,
    e: u32,
    f: u32,
) -> i32 {
    if len > 41
        || role > 3
        || (matches!(role, 1 | 2) && !(1..=10000).contains(&sims))
        || (matches!(role, 0 | 3) && sims != 0)
    {
        return -1;
    }
    let words = [a, b, c, d, e, f];
    let line: String = (0..len as usize)
        .map(|i| {
            let bits = words[i / 7] >> (3 * (i % 7));
            (b'0' + (bits & 7) as u8) as char
        })
        .collect();
    let Some(s) = parse(&line) else {
        return -1;
    };
    PLAYERS.with_borrow_mut(|engines| {
        if role == 3 {
            let z = engines[0].scores(&s, false);
            let mut action = 0;
            for i in 1..7 {
                if z[i] > z[action] {
                    action = i;
                }
            }
            action as i32
        } else {
            engines[role as usize]
                .decide(s, sims, || false)
                .action
                .into()
        }
    })
}
