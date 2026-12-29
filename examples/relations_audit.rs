//! Offline horizon audit for archived transcripts. No agent uses these values.
use knotrail_zero::game::{State, C4};
use std::io::{self, BufRead};

const LIMIT: usize = 10;
const SIZE: usize = 1 << 18;
#[derive(Clone, Copy, Default)]
struct Entry {
    mine: u64,
    theirs: u64,
    // An identical board in another root can have a different budget.
    depth: usize,
    score: i16,
}
struct Audit {
    memo: Vec<Entry>,
    visits: u64,
}
impl Audit {
    fn new() -> Self {
        Self {
            memo: vec![Entry::default(); SIZE],
            visits: 0,
        }
    }
    // A win earlier in the tree has a larger score. The sign is relative to
    // the side to move. An unfinished frontier has no proved result.
    fn value(&mut self, s: &State, d: usize, mut low: i16, high: i16) -> i16 {
        self.visits += 1;
        if let Some(z) = C4.outcome(s) {
            return z as i16 * (d as i16 + 1);
        }
        if d == 0 {
            return 0;
        }
        let key =
            s.mine.wrapping_mul(0x9e3779b97f4a7c15) ^ s.theirs.wrapping_mul(0xd6e8feb86659fd93);
        let id = (key >> 46) as usize;
        let old = self.memo[id];
        if old.mine == s.mine && old.theirs == s.theirs && old.depth == d {
            return old.score;
        }
        let start = low;
        let mut best = -100;
        for &c in C4.moves(s).as_slice() {
            let next = C4.play(s, c);
            best = best.max(-self.value(&next, d - 1, -high, -low));
            low = low.max(best);
            if low >= high {
                return best;
            }
        }
        if best > start {
            self.memo[id] = Entry {
                mine: s.mine,
                theirs: s.theirs,
                depth: d,
                score: best,
            };
        }
        best
    }
    fn root(&mut self, s: &State) -> [i16; 7] {
        let mut scores = [-99; 7];
        for &c in C4.moves(s).as_slice() {
            scores[c as usize] = -self.value(&C4.play(s, c), LIMIT - 1, -100, 100);
        }
        scores
    }
}
fn board(line: &str) -> State {
    let mut s = State::default();
    for x in line.bytes() {
        assert!(C4.outcome(&s).is_none() && C4.moves(&s).as_slice().contains(&(x - b'0')));
        s = C4.play(&s, x - b'0');
    }
    assert!(C4.outcome(&s).is_none());
    s
}
fn main() {
    let mut audit = Audit::new();
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        let s = board(&text);
        let before = audit.visits;
        let z = audit.root(&s);
        println!(
            "{text} {} {} {} {} {} {} {} {}",
            audit.visits - before,
            z[0],
            z[1],
            z[2],
            z[3],
            z[4],
            z[5],
            z[6]
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn simple(s: &State, d: usize) -> (i16, i16) {
        if let Some(z) = C4.outcome(s) {
            return (z as i16, z as i16);
        }
        if d == 0 {
            return (-1, 1);
        }
        C4.moves(s)
            .as_slice()
            .iter()
            .map(|&c| {
                let (a, b) = simple(&C4.play(s, c), d - 1);
                (-b, -a)
            })
            .fold((-1, -1), |(a, b), (c, d)| (a.max(c), b.max(d)))
    }
    #[test]
    fn depth_scores_match_literal_bounds() {
        let mut audit = Audit::new();
        for seq in [
            "",
            "556133",
            "040050444555452222254231316666660",
            "0513633242443103441013640566006622221",
        ] {
            let s = board(seq);
            let val = audit.root(&s);
            for &c in C4.moves(&s).as_slice() {
                let z = val[c as usize];
                for d in 1..=if seq.len() < 30 { 6 } else { 10 } {
                    let (a, b) = simple(&C4.play(&s, c), d - 1);
                    let known =
                        seq.len() + d >= 42 || (z != 0 && d + z.unsigned_abs() as usize > LIMIT);
                    let expected = if known {
                        (z.signum(), z.signum())
                    } else {
                        (-1, 1)
                    };
                    assert_eq!((-b, -a), expected);
                }
            }
        }
    }
}
