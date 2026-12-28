//! Supply column permutations as a hypothesis class. Eliminate them using
//! only paired legal game histories and the observed terminal signals.
use super::*;
type Map = [u8; 7];
const ID: Map = [0, 1, 2, 3, 4, 5, 6];
fn permutations(mut p: Map, start: usize, out: &mut Vec<Map>) {
    if start == p.len() {
        out.push(p);
        return;
    }
    for i in start..p.len() {
        p.swap(start, i);
        permutations(p, start + 1, out);
        p.swap(start, i)
    }
}
fn experience(seed: u64, i: u64) -> Vec<u8> {
    let mut r = Rng::of(seed, 8, i);
    let mut x = C4.start();
    let mut line = vec![];
    while C4.outcome(&x).is_none() {
        let ms = C4.moves(&x);
        let a = ms.as_slice()[r.below(ms.as_slice().len())];
        line.push(a);
        x = C4.play(&x, a)
    }
    line
}
fn preserves(p: &Map, line: &[u8]) -> bool {
    let (mut x, mut y) = (C4.start(), C4.start());
    for &m in line {
        let a = p[m as usize];
        if !C4.moves(&y).as_slice().contains(&a) {
            return false;
        }
        x = C4.play(&x, m);
        y = C4.play(&y, a);
        if C4.outcome(&x) != C4.outcome(&y) {
            return false;
        }
    }
    true
}
pub(super) fn run(d: &Dirs) {
    let mut ps = vec![];
    permutations(ID, 0, &mut ps);
    let mut out = log(d, "discovery", "games candidates");
    writeln!(out, "0 {}", ps.len()).unwrap();
    for i in 1u64..=256 {
        let line = experience(240000, i);
        ps.retain(|p| preserves(p, &line));
        if i.is_power_of_two() {
            writeln!(out, "{i} {}", ps.len()).unwrap()
        }
    }
    ps.retain(|p| *p != ID);
    assert_eq!(ps.len(), 1);
    let p = ps[0];
    for i in 0..4096 {
        assert!(preserves(&p, &experience(240001, i)))
    }
    fs::write(
        format!("{}/map.txt", d.out),
        format!("{}\n", p.map(|v| v.to_string()).join(" ")),
    )
    .unwrap();
}
pub(super) fn verify(d: &Dirs) {
    let p = fs::read_to_string(format!("{}/map.txt", d.out))
        .unwrap()
        .split_whitespace()
        .map(|s| s.parse::<u8>().unwrap())
        .collect::<Vec<_>>();
    // Only after discovery, compare the mapping with the supplied fast path
    // on every one-bit basis vector. Both are permutations of board bits.
    assert_eq!(p.len(), 7);
    for (i, &m) in p.iter().enumerate() {
        for y in 0..6 {
            let x = State {
                mine: C4.bit(i, y),
                theirs: 0,
            };
            assert_eq!(reflect(x).mine, C4.bit(m as usize, y));
            assert_eq!(m, 6 - i as u8)
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn eliminates_permutations_using_only_observed_outcomes() {
        let mut candidates = vec![];
        permutations(ID, 0, &mut candidates);
        assert_eq!(candidates.iter().collect::<BTreeSet<_>>().len(), 5040);
        for i in 1..=256 {
            let line = experience(240000, i);
            candidates.retain(|p| preserves(p, &line))
        }
        assert_eq!(candidates, vec![ID, [6, 5, 4, 3, 2, 1, 0]])
    }
}
