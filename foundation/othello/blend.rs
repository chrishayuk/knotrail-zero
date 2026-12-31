thread_local! {
static PICK:Cell<u8>=const{Cell::new(64)};
static VALUE:Cell<bool>=const{Cell::new(false)};
}
fn blend(s: State, rollout: f64) -> f64 {
    if !VALUE.get() {
        return rollout;
    }
    let sum = |mut x: u64| {
        let mut z = 0.;
        while x != 0 {
            z += W[x.trailing_zeros() as usize];
            x &= x - 1;
        }
        z
    };
    0.6 * rollout + 0.4 * (sum(s.mine) - sum(s.theirs)).clamp(-1., 1.)
}
