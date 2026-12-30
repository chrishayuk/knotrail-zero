//! Rank potential edits by their actual effect on the top decision.
use super::{N, TRAIN, V};

fn winner(scores: &[i32], i: usize, end: usize) -> usize {
    (i..end)
        .max_by_key(|&a| (scores[a], std::cmp::Reverse(a)))
        .unwrap()
}

pub fn grade(y: &[i32], sizes: &[i32], scores: &[i32], trial: &[i32]) -> V {
    let mut i = 0;
    let (mut gain, mut lost) = (0, 0);
    for (b, &n) in sizes.iter().enumerate() {
        let end = i + n as usize;
        if b >= TRAIN {
            let mx = *y[i..end].iter().max().unwrap();
            let good = |s| y[winner(s, i, end)] == mx;
            match (good(scores), good(trial)) {
                (false, true) => gain += 1,
                (true, false) => lost += 1,
                _ => {}
            }
        }
        i = end;
    }
    vec![gain - lost, gain, lost]
}

pub fn propose(y: &[i32], sizes: &[i32], scores: &[i32], lib: &[&V], wave: usize) -> V {
    let n = sizes[..TRAIN].iter().sum::<i32>() as usize;
    let log: V = y[..n]
        .iter()
        .map(|&v| (1000. * (v as f64).ln_1p()).round() as i32)
        .collect();
    let mut i = 0;
    let mut spans = Vec::new();
    for &size in &sizes[..TRAIN] {
        let end = i + size as usize;
        spans.push((
            i,
            end,
            winner(scores, i, end),
            *y[i..end].iter().max().unwrap(),
        ));
        i = end;
    }
    let rank = |a: &V, b: Option<&V>, neg: bool| {
        let mut best = (i32::MIN, 0, 0, 0);
        for w in [701 + wave as i32, -701 - wave as i32] {
            let (mut hit, mut gain, mut altered) = (0, 0, 0);
            for &(i, end, old, mx) in &spans {
                let mut top = i;
                let mut z = i32::MIN;
                for j in i..end {
                    let lit = a[j] != 0 && b.is_none_or(|x| (x[j] != 0) ^ neg);
                    let next = scores[j] + i32::from(lit) * w;
                    if next > z {
                        top = j;
                        z = next;
                    }
                }
                if top != old {
                    altered += 1;
                    hit += i32::from(y[top] == mx) - i32::from(y[old] == mx);
                    gain += log[top] - log[old];
                }
            }
            best = best.max((hit, gain, -altered, w));
        }
        best
    };
    let mut atoms: Vec<_> = lib[..N as usize]
        .iter()
        .enumerate()
        .map(|(i, a)| (rank(a, None, false), i))
        .collect();
    atoms.sort_unstable_by(|a, b| b.cmp(a));
    let mut active: Vec<usize> = atoms.iter().take(18).map(|p| p.1).collect();
    active.extend(N as usize..lib.len());
    for j in 0..8 {
        active.push((j * 31 + wave * 13) % N as usize);
    }
    active.sort_unstable();
    active.dedup();
    let mut offers = vec![];
    for &a in &active {
        for &b in &active {
            if a == b {
                continue;
            }
            for neg in [true, false] {
                if !neg && a > b {
                    continue;
                }
                let (right, gain, minus, w) = rank(lib[a], Some(lib[b]), neg);
                if right > 0 {
                    offers.push((right, gain, minus, a, b, neg, w));
                }
            }
        }
    }
    offers.sort_unstable_by(|a, b| b.cmp(a));
    let mut results = vec![];
    for (_, _, _, a, b, t, w) in offers.into_iter().take(4) {
        results.extend([a as i32, b as i32, t as i32, w]);
    }
    results
}
