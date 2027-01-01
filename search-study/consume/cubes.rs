#![allow(dead_code)]
mod game;
mod observer;
use game::{State, ENV};
use observer::{count, probe};
include!("kernel.rs");

const SIGN: [i32; 8] = [1, -1, -1, 1, -1, 1, 1, -1];
type Term = [i32; 7];

fn choice(options: &[u8], state: &mut u64) -> u8 {
    *state = state
        .wrapping_mul(6364136223846793005)
        .wrapping_add(1442695040888963407);
    options[(*state >> 32) as usize % options.len()]
}

fn actions(boards: &[State]) -> Vec<u8> {
    let mut common = u64::MAX;
    for s in boards {
        let mut available = 0u64;
        for &m in ENV.moves(s).as_slice() {
            if m < 64 {
                available |= 1 << m;
            }
        }
        common &= available;
    }
    (0..64).filter(|m| common & (1 << m) != 0).collect()
}

fn grow(s: State, rng: &mut u64) -> Option<([State; 8], [u8; 6])> {
    let mut b = [s; 8];
    let mut switches = [0; 6];
    for bit in 0..3 {
        let n = 1 << bit;
        let legal = actions(&b[..n]);
        if legal.len() < 2 {
            return None;
        }
        let a = choice(&legal, rng);
        let q = choice(&legal, rng);
        if a == q {
            return None;
        }
        switches[2 * bit] = a;
        switches[2 * bit + 1] = q;
        for i in 0..n {
            b[i + n] = ENV.play(&b[i], q);
            b[i] = ENV.play(&b[i], a);
        }
    }
    Some((b, switches))
}

fn independent(a: [u64; 8]) -> Option<[u64; 3]> {
    let d = [a[1] ^ a[0], a[2] ^ a[0], a[4] ^ a[0]];
    for (i, v) in a.iter().enumerate() {
        let mut q = a[0];
        for (j, x) in d.iter().enumerate() {
            if i & (1 << j) != 0 {
                q ^= x;
            }
        }
        if q != *v {
            return None;
        }
    }
    Some(d)
}

fn separable(fields: &[[u64; 8]]) -> bool {
    let mut changes = [0; 3];
    for a in fields {
        let Some(d) = independent(*a) else {
            return false;
        };
        for i in 0..3 {
            changes[i] |= d[i];
        }
    }
    changes[0] & changes[1] | changes[1] & changes[2] | changes[2] & changes[0] == 0
}

fn contributions(terms: &[Term], features: &[[i32; 12]; 8]) -> (i32, i32, Vec<i32>) {
    let mut v = vec![0; terms.len()];
    let mut signed = vec![0; terms.len()];
    for (i, f) in features.iter().enumerate() {
        for (j, &[_, a, b, g, _, _, _]) in terms.iter().enumerate() {
            v[j] = if g < 0 || v[g as usize] > 0 {
                count(f, a as usize, b as usize)
            } else {
                0
            };
            signed[j] += v[j] * SIGN[i];
        }
    }
    let mut total = 0;
    let mut later = 0;
    for (v, r) in signed.iter().zip(terms) {
        total += v * r[5];
        if r[6] == 1 {
            later += v * r[5];
        }
    }
    (total, later, signed)
}

fn main() {
    let path = std::env::args().nth(1).unwrap();
    let tables: Vec<Vec<Term>> = std::fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(|s| {
            let v: Vec<_> = s.split_whitespace().map(|w| w.parse().unwrap()).collect();
            v.chunks_exact(7).map(|x| x.try_into().unwrap()).collect()
        })
        .collect();
    let mut todo = vec![true; tables.len()];
    let mut rng = 1876089;
    for (idx, line) in std::io::stdin().lines().enumerate() {
        let mut s = ENV.start();
        for (t, w) in line.unwrap().split_whitespace().enumerate() {
            if [16, 24, 32, 38, 42, 46, 50].contains(&t) {
                for _ in 0..48 {
                    let Some((b, moves)) = grow(s, &mut rng) else {
                        continue;
                    };
                    let a = b.map(|v| v.mine);
                    let c = b.map(|v| v.theirs);
                    if !separable(&[a, c]) {
                        continue;
                    }
                    let m = b.map(|v| packed(v.mine, v.theirs));
                    if !separable(&[a, c, m]) {
                        continue;
                    }
                    let candidates = actions(&b);
                    if candidates.len() < 2 {
                        continue;
                    }
                    for (k, terms) in tables.iter().enumerate() {
                        if !todo[k] {
                            continue;
                        }
                        let mut baseline: Option<(u8, i32, i32, Vec<i32>)> = None;
                        for &p in &candidates {
                            let f =
                                std::array::from_fn(|i| probe(p as usize, a[i], c[i], m[i], false));
                            let (total, later, features) = contributions(terms, &f);
                            if let Some((prior, u, v, ref signals)) = baseline {
                                if total != u && later != v {
                                    let id = terms
                                        .iter()
                                        .enumerate()
                                        .find(|(i, q)| q[6] == 1 && features[*i] != signals[*i])
                                        .unwrap()
                                        .1[0];
                                    print!(
                                        "{k} {idx} {t} {prior} {p} {id} {} {}",
                                        total - u,
                                        later - v
                                    );
                                    for x in moves {
                                        print!(" {x}");
                                    }
                                    println!();
                                    todo[k] = false;
                                    break;
                                }
                            } else {
                                baseline = Some((p, total, later, features));
                            }
                        }
                    }
                    if todo.iter().all(|v| !*v) {
                        return;
                    }
                }
            }
            s = ENV.play(&s, w.parse().unwrap());
        }
    }
}
