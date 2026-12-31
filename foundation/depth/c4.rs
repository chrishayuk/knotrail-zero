#![allow(dead_code)]
use knotrail_zero::{
    arena::Player,
    game::{State, C4 as ENV},
    mind::Mind,
    rng::Rng,
};
use zero_iii::{Engine, Role};
thread_local! {
static A:std::cell::RefCell<Engine>=std::cell::RefCell::new(Engine::new(Role::Direct));
static B:Player=Player::Direct(std::sync::Arc::new(Mind::from_text(include_str!("../../results/championship/direct.model")).unwrap().policy.compile(&ENV)));
}
#[no_mangle]
pub extern "C" fn direct(mine: u64, theirs: u64, k: usize) -> u8 {
    let s = State { mine, theirs };
    if k == 1 {
        A.with(|a| a.borrow_mut().decide(s, 0, || false).action)
    } else {
        B.with(|b| b.choose(&ENV, &s, &mut Rng::new(1)))
    }
}
#[no_mangle]
pub extern "C" fn legal_mask(mine: u64, theirs: u64) -> u64 {
    let s = State { mine, theirs };
    if ENV.outcome(&s).is_some() {
        0
    } else {
        ENV.moves(&s).as_slice().iter().map(|&m| 1u64 << m).sum()
    }
}
#[no_mangle]
pub extern "C" fn after(mine: u64, theirs: u64, m: u8) -> u64 {
    ENV.play(&State { mine, theirs }, m).theirs
}
#[no_mangle]
pub extern "C" fn finished(_mine: u64, theirs: u64) -> u8 {
    ENV.has_line(theirs) as u8
}
#[no_mangle]
pub unsafe extern "C" fn observe(mine: u64, theirs: u64, m: u8, out: *mut i32) {
    let s = State { mine, theirs };
    let landing = ENV.landing(&s, m);
    let x = m as i32;
    let y = landing.trailing_zeros() as i32 / 8;
    let child = ENV.play(&s, m);
    let v = std::slice::from_raw_parts_mut(out, 26);
    v.fill(0);
    v[0] = (3 - x).abs();
    v[1] = y;
    v[2] = ENV.has_line(child.theirs) as i32;
    v[3] = ENV.moves(&child).n as i32;
    // Count neighbouring cells by axis and side.
    for (j, (a, b)) in [(1, 0), (0, 1), (1, 1), (1, -1)].into_iter().enumerate() {
        for t in [-1, 1] {
            let z = ENV.content(&s, x + t * a, y + t * b);
            for side in 0..2 {
                v[4 + 2 * j + side] += (z == (2 << side)) as i32;
            }
        }
        // Candidate-containing four-cell segments. Record occupancies and support.
        for start in -3..=0 {
            let mut count = [0usize; 2];
            let mut open = 0;
            let mut valid = true;
            for t in start..start + 4 {
                let (u, w) = (x + t * a, y + t * b);
                match ENV.content(&child, u, w) {
                    4 => count[0] += 1,
                    2 => count[1] += 1,
                    1 => open += (w == 0 || ENV.content(&child, u, w - 1) != 1) as i32,
                    _ => valid = false,
                }
            }
            if !valid {
                continue;
            }
            for side in 0..2 {
                if count[1 - side] == 0 {
                    v[12 + 5 * side + count[side]] += 1;
                    v[22 + side] += open;
                } else {
                    v[24 + side] += count[side] as i32;
                }
            }
        }
    }
}
