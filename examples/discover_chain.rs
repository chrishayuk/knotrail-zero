//! Learn one additional predicate over the outputs of an earlier learner.
use knotrail_zero::game::{State, C4};
use std::io::{self, BufRead};
#[allow(dead_code)]
#[path = "relations/branch.rs"]
mod branch;
#[allow(dead_code)]
#[path = "relations/fit.rs"]
mod fit;
#[allow(dead_code)]
#[path = "relations/miner.rs"]
mod miner;
#[allow(dead_code)]
#[path = "relations/observe.rs"]
mod observe;
#[allow(dead_code)]
#[path = "relations/player.rs"]
mod player;
#[allow(dead_code)]
#[path = "relations/rules.rs"]
mod rules;

fn board(line: &str) -> State {
    line.bytes()
        .fold(State::default(), |s, x| C4.play(&s, x - b'0'))
}

use std::array::from_fn;
use std::collections::BTreeMap;

type Bin = [u32; 4];
type Columns = [u32; 7];

fn describe(mask: u64, s: &State, legal: u64) -> Bin {
    [
        mask.count_ones(),
        (mask & s.mine).count_ones(),
        (mask & s.theirs).count_ones(),
        (mask & legal).count_ones(),
    ]
}

#[derive(Debug, Copy, Clone, Ord, PartialOrd, Eq, PartialEq)]
struct Test {
    distinct: bool,
    key: Bin,
    less: bool,
    threshold: u32,
}
impl Test {
    fn encode(self) -> String {
        let [n, a, b, c] = self.key;
        format!(
            "{}-{n}-{a}-{b}-{c}-{}-{}",
            self.distinct as u8, self.less as u8, self.threshold
        )
    }
    fn load(text: &str) -> Self {
        let v: Vec<u32> = text.split('-').map(|s| s.parse().unwrap()).collect();
        assert_eq!(v.len(), 7);
        Self {
            distinct: v[0] != 0,
            key: [v[1], v[2], v[3], v[4]],
            less: v[5] != 0,
            threshold: v[6],
        }
    }
    fn selected(self, values: &Columns, eligible: u8) -> u8 {
        let mut subset = 0;
        for (i, &v) in values.iter().enumerate() {
            if (v < self.threshold) == self.less {
                subset |= 1 << i;
            }
        }
        subset & eligible
    }
}

#[derive(Default)]
struct Counts {
    uses: Columns,
    union: [u64; 7],
}
impl Counts {
    fn add(&mut self, landings: u64) {
        for p in miner::cells(landings) {
            self.uses[p % 8] += 1;
            self.union[p % 8] |= landings ^ (1 << p);
        }
    }
    fn read(&self, distinct: bool) -> Columns {
        if distinct {
            self.union.map(u64::count_ones)
        } else {
            self.uses
        }
    }
}

fn eligibility(
    s: &State,
    layout: &observe::Layout,
    gates: &rules::Rules,
    view: &mut observe::View,
) -> u8 {
    let mut bits = 0;
    let permitted = gates.run(layout, s, view);
    for p in miner::cells(view.legal) {
        if permitted.is_none_or(|v| v[p % 8].is_finite()) {
            bits |= 1 << (p % 8);
        }
    }
    bits
}

fn fit(layout: &observe::Layout, gates: &rules::Rules) {
    let mut view = layout.view();
    let mut stats = BTreeMap::<Test, (usize, usize)>::new();
    let mut n = 0;
    let mut qualified = 0;
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut parts = line.split_whitespace();
        let state = board(parts.nth(1).unwrap());
        let acceptable = parts
            .next()
            .unwrap()
            .bytes()
            .enumerate()
            .filter(|(_, v)| *v == b'1')
            .fold(0u8, |m, (c, _)| m | (1 << c));
        let eligible = eligibility(&state, layout, gates, &mut view);
        n += 1;
        if eligible & acceptable == 0 || eligible & !acceptable == 0 {
            continue;
        }
        qualified += 1;
        let mut groups = BTreeMap::<Bin, Counts>::new();
        for &(mask, _) in &layout.edges {
            let ids = mask & view.legal;
            if ids != 0 {
                groups
                    .entry(describe(mask, &state, view.legal))
                    .or_default()
                    .add(ids);
            }
        }
        for (key, counts) in groups {
            for distinct in [false, true] {
                let cols = counts.read(distinct);
                for threshold in 1..=6 {
                    for less in [false, true] {
                        let test = Test {
                            distinct,
                            key,
                            less,
                            threshold,
                        };
                        let subset = test.selected(&cols, eligible);
                        if subset == 0 || subset == eligible {
                            continue;
                        }
                        let st = stats.entry(test).or_default();
                        st.0 += 1;
                        st.1 += usize::from(subset & !acceptable != 0);
                    }
                }
            }
        }
    }
    for (name, permit) in [("incidence", false), ("full", true)] {
        let candidates: Vec<_> = stats
            .iter()
            .filter(|(test, _)| permit || !test.distinct)
            .collect();
        let mut best = 0;
        let mut rule = String::from("filter");
        for (test, &(count, bad)) in &candidates {
            if bad == 0 && count > best {
                best = count;
                rule = test.encode();
            }
        }
        println!("{name} {rule} {best} {qualified} {n} {}", candidates.len());
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let shapes: Vec<_> = args[3]
        .split('/')
        .map(|p| u64::from_str_radix(p, 16).unwrap())
        .collect();
    let layout = observe::Layout::new("spread", &shapes);
    let gates = rules::Rules::load(&args[4]);
    if args[1] == "fit" {
        fit(&layout, &gates);
        return;
    }
    let rule = match args[5].as_str() {
        "filter" | "plain" => None,
        s => Some(Test::load(s)),
    };
    let mut view = layout.view();
    let mut model = player::Player::open(&args[2]);
    let decide = |s: &State| {
        let scores = model.predict(s, "share");
        if args[5] == "plain" {
            return scores;
        }
        let mut eligible = eligibility(s, &layout, &gates, &mut view);
        if let Some(test) = rule {
            let mut counts = Counts::default();
            for &(mask, _) in &layout.edges {
                if describe(mask, s, view.legal) == test.key {
                    counts.add(mask & view.legal);
                }
            }
            let selected = test.selected(&counts.read(test.distinct), eligible);
            if selected != 0 {
                eligible = selected;
            }
        }
        from_fn(|c| {
            if eligible & (1 << c) != 0 {
                scores[c]
            } else {
                f32::NEG_INFINITY
            }
        })
    };
    if args[1] == "verify" {
        let controller = std::cell::RefCell::new(decide);
        for line in io::stdin().lock().lines() {
            let text = line.unwrap();
            let (status, n, path) = knotrail_zero::strategy::verify(board(&text), |_, s| {
                player::choose(controller.borrow_mut()(&s))
            });
            println!("{text} {status} {n} {path}");
        }
    } else {
        player::serve(&args[1], decide)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn repeated_members_count_once() {
        let mut c = Counts::default();
        c.add(3);
        c.add(3);
        c.add(5);
        assert_eq!(c.read(false)[0], 3);
        assert_eq!(c.read(true)[0], 2);
        assert_eq!(c.read(true)[1], 1);
    }
    #[test]
    fn filters_never_reintroduce_rejected_options() {
        for mask in 1..128 {
            for less in [true, false] {
                let r = Test {
                    less,
                    distinct: true,
                    key: [1, 2, 3, 4],
                    threshold: 3,
                };
                assert_eq!(r, Test::load(&r.encode()));
                let got = r.selected(&[0, 1, 2, 3, 4, 5, 6], mask);
                assert_eq!(got, mask & if less { 7 } else { 120 });
            }
        }
    }
}
