//! A small deterministic generator, so that every run can be repeated.
//!
//! SplitMix64. The numbers named here are its own or were drawn once to keep
//! streams apart: another value would make another run.
const STEP: u64 = 0x9E37_79B9_7F4A_7C15;
const MIX_1: u64 = 0xBF58_476D_1CE4_E5B9;
const MIX_2: u64 = 0x94D0_49BB_1331_11EB;
const STREAM: u64 = 0xD6E8_FEB8_6659_FD93;
const ITEM: u64 = 0xA24B_AED4_963E_E407;

#[derive(Clone, Debug)]
pub struct Rng(pub u64);
impl Rng {
    pub fn new(seed: u64) -> Self {
        let mut r = Rng(seed ^ STEP);
        r.draw();
        r
    }
    /// A generator for one item of a run, independent of the others.
    pub fn of(seed: u64, stream: u64, item: u64) -> Self {
        let mut r = Rng::new(seed);
        r.0 ^= stream.wrapping_mul(STREAM);
        r.draw();
        r.0 ^= item.wrapping_mul(ITEM);
        r.draw();
        r
    }
    pub fn draw(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(STEP);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(MIX_1);
        z = (z ^ (z >> 27)).wrapping_mul(MIX_2);
        z ^ (z >> 31)
    }
    pub fn below(&mut self, n: usize) -> usize {
        (((self.draw() >> 32) * n as u64) >> 32) as usize
    }
    pub fn unit(&mut self) -> f64 {
        (self.draw() >> 11) as f64 / (1u64 << 53) as f64
    }
}
