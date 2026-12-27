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
    /// A draw from the normal distribution (Box and Muller).
    fn normal(&mut self) -> f64 {
        let u = 1.0 - self.unit();
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * self.unit()).cos()
    }
    /// A draw from the gamma distribution (Marsaglia and Tsang).
    fn gamma(&mut self, shape: f64) -> f64 {
        if shape < 1.0 {
            let u = 1.0 - self.unit();
            return self.gamma(shape + 1.0) * u.powf(1.0 / shape);
        }
        let d = shape - 1.0 / 3.0;
        let c = 1.0 / (9.0 * d).sqrt();
        loop {
            let x = self.normal();
            let v = (1.0 + c * x).powi(3);
            let u = 1.0 - self.unit();
            if v > 0.0 && u.ln() < 0.5 * x * x + d - d * v + d * v.ln() {
                return d * v;
            }
        }
    }
    /// Shares that add up to 1, all of the same concentration.
    pub fn dirichlet(&mut self, alpha: f64, out: &mut [f64]) {
        out.iter_mut().for_each(|x| *x = self.gamma(alpha));
        let total: f64 = out.iter().sum();
        let same = 1.0 / out.len() as f64;
        for x in out {
            *x = if total > 0.0 { *x / total } else { same };
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Mean and spread of a share are 1/n and (n-1)/(n²(nα+1)).
    #[test]
    fn dirichlet_shares_have_their_mean_and_spread() {
        const N: usize = 7;
        const RUNS: usize = 40_000;
        for alpha in [0.3, 1.4] {
            let mut rng = Rng::new(9);
            let (mut sum, mut squares) = (0.0, 0.0);
            for _ in 0..RUNS {
                let mut x = [0.0; N];
                rng.dirichlet(alpha, &mut x);
                assert!((x.iter().sum::<f64>() - 1.0).abs() < 1e-9);
                sum += x[2];
                squares += x[2] * x[2];
            }
            let n = N as f64;
            let mean = sum / RUNS as f64;
            let spread = squares / RUNS as f64 - mean * mean;
            let wanted = (n - 1.0) / (n * n * (n * alpha + 1.0));
            assert!((mean - 1.0 / n).abs() < 0.005, "{mean}");
            assert!((spread / wanted - 1.0).abs() < 0.05, "{spread} {wanted}");
        }
    }
}
