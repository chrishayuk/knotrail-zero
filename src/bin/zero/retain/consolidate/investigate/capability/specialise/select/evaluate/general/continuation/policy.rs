//! Separate the previous mover from the intended continuation. The latter
//! can be an expert that did not even propose the present move.
use super::*;
pub(super) const FULL: usize = 0;
pub(super) const FLAT: usize = 1;
pub(super) const CLEAR: usize = 2;
pub(super) const VALUE: usize = 3;

pub(super) fn pack(owner: usize, plan: usize) -> usize {
    owner + 6 * ((plan + 1) % 6)
}
pub(super) fn plan(memory: usize) -> usize {
    (memory / 6 + 5) % 6
}
pub(super) fn features(c: &Choice, width: usize, intent: usize, mut add: impl FnMut(usize)) {
    for &i in &c.features {
        add(i)
    }
    if intent < NONE {
        add(width + 32 * intent + c.supporters);
        let follows = usize::from(c.supporters & (1 << intent) != 0);
        for &i in &c.features {
            add(width + 160 + width * follows + i)
        }
    }
}
#[derive(Clone)]
pub(super) struct Head {
    pub w: Vec<f64>,
    sum: Vec<f64>,
}
impl Head {
    fn new(n: usize) -> Self {
        Self {
            w: vec![0.; n],
            sum: vec![1.; n],
        }
    }
    fn logit(&self, c: &Choice, width: usize, intent: usize) -> f64 {
        let mut v = 0.;
        features(c, width, intent, |i| v += self.w[i]);
        v
    }
    pub fn probability(&self, c: &Choice, width: usize, intent: usize) -> f64 {
        1. / (1. + (-self.logit(c, width, intent)).exp())
    }
    pub fn update(&mut self, c: &Choice, width: usize, intent: usize, y: f64) -> f64 {
        let error = y - self.probability(c, width, intent);
        features(c, width, intent, |i| {
            self.sum[i] += error * error;
            self.w[i] += 0.04 * error / self.sum[i].sqrt()
        });
        error * error
    }
}
#[derive(Clone)]
pub(super) struct Learned {
    pub width: usize,
    pub gain: f64,
    // 0 is realised value, 1 is completion under the selector, 2..6
    // are completion when committing to each frozen specialist.
    pub heads: Vec<Head>,
}
impl Learned {
    pub fn new(width: usize) -> Self {
        Self {
            width,
            gain: 0.,
            heads: (0..7).map(|_| Head::new(width * 3 + 160)).collect(),
        }
    }
    pub fn save(&self, path: &str) {
        let mut f = BufWriter::new(fs::File::create(path).unwrap());
        writeln!(f, "continue-v1 {} {}", self.width, self.gain).unwrap();
        for h in &self.heads {
            writeln!(
                f,
                "{}",
                h.w.iter()
                    .map(|v| v.to_string())
                    .collect::<Vec<_>>()
                    .join(" ")
            )
            .unwrap()
        }
    }
    pub fn load(path: &str, width: usize) -> Self {
        let text = fs::read_to_string(path).unwrap();
        let mut t = text.split_whitespace();
        assert_eq!(t.next(), Some("continue-v1"));
        assert_eq!(t.next().unwrap().parse::<usize>().unwrap(), width);
        let mut l = Self::new(width);
        for v in std::iter::once(&mut l.gain).chain(l.heads.iter_mut().flat_map(|h| h.w.iter_mut()))
        {
            *v = t.next().unwrap().parse().unwrap();
            assert!(v.is_finite())
        }
        assert!(t.next().is_none());
        l
    }
    pub fn next(&self, c: &Choice, memory: usize, old: usize, mode: usize) -> usize {
        if mode == FLAT {
            return NONE;
        }
        let last = memory % 6;
        let supports = |j| c.supporters & (1usize << j) != 0;
        let owner = if supports(last) {
            last
        } else if supports(old) {
            old
        } else {
            c.supporters.trailing_zeros() as usize
        };
        if mode == CLEAR || self.gain == 0. {
            return owner;
        }
        let prior = plan(memory);
        if c.supporters == 31 {
            return pack(owner, prior);
        }
        let mut best = f64::NEG_INFINITY;
        let mut next = NONE;
        for j in 0..5 {
            let v = self.heads[j + 2].logit(c, self.width, NONE);
            if v > best || (v == best && j == prior) {
                best = v;
                next = j
            }
        }
        pack(owner, next)
    }
    pub fn pick(
        &self,
        base: &Rule,
        choices: &[Choice],
        old: usize,
        memory: usize,
        mode: usize,
    ) -> (u8, usize) {
        let intent = if matches!(mode, FLAT | CLEAR) {
            NONE
        } else {
            plan(memory)
        };
        let mut best = f64::NEG_INFINITY;
        let mut chosen = &choices[0];
        for c in choices {
            let anchor = c.supporters & (1 << old) != 0;
            let keep = mode != FLAT && c.supporters & (1 << (memory % 6)) != 0;
            let mut score = c.score(&base.weights);
            if anchor {
                score += base.margin
            }
            if keep {
                score += base.carry
            }
            if choices.len() > 1 && self.gain != 0. {
                let v = self.heads[0].logit(c, self.width, intent);
                let q = if mode == VALUE {
                    v
                } else {
                    self.heads[1].logit(c, self.width, intent)
                };
                score += self.gain * (v + q) * 0.5
            }
            if score > best || (score == best && anchor) {
                best = score;
                chosen = c
            }
        }
        (chosen.m, self.next(chosen, memory, old, mode))
    }
    pub fn act(&self, a: &Suite, x: State, k: usize, mode: usize) -> (u8, usize) {
        let b = &a.bank;
        self.pick(
            &a.rules[4],
            &b.choices(x),
            b.old.select(&b.dict, &C4, &x),
            k,
            mode,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn intention_is_distinct_from_owner_and_clears_at_restart() {
        assert_eq!(plan(NONE), NONE);
        for owner in 0..5 {
            for j in 0..=NONE {
                assert_eq!(plan(pack(owner, j)), j);
                assert_eq!(pack(owner, j) % 6, owner);
            }
        }
    }
    #[test]
    fn intention_can_change_action_and_survive_agreement() {
        let mut l = Learned::new(32);
        l.gain = 1.;
        l.heads[1].w[32 + 32 * 2 + 30] = 3.;
        let r = Rule {
            weights: vec![0.; 32],
            margin: 1.,
            carry: 0.,
        };
        let c = |m, supporters| Choice {
            m,
            supporters,
            features: vec![supporters],
        };
        let options = [c(1, 1), c(3, 30)];
        let memory = pack(0, 2);
        assert_eq!(l.pick(&r, &[c(0, 31)], 0, memory, FULL).1, memory);
        assert_eq!(l.pick(&r, &options, 0, memory, FULL).0, 3);
        assert_eq!(l.pick(&r, &options, 0, memory, CLEAR).0, 1);
        assert_eq!(l.pick(&r, &options, 0, memory, VALUE).0, 1);
        assert_eq!(l.pick(&r, &options, 0, memory, FLAT), (1, NONE));
        l.heads[2 + 4].w[1] = 1.;
        assert_eq!(plan(l.next(&options[0], memory, 0, FULL)), 4);
    }
}
