// Independent Othello ray scanner. No imports from the player or game adapter.
use std::{collections::HashMap, io};
type State = (u64, u64);
fn captures((us, them): State, p: u8) -> u64 {
    if (us | them) >> p & 1 != 0 {
        return 0;
    }
    let mut result = 0;
    for dx in -1..=1 {
        for dy in -1..=1 {
            if dx == 0 && dy == 0 {
                continue;
            }
            let (mut x, mut y) = (i32::from(p % 8) + dx, i32::from(p / 8) + dy);
            let mut row = 0;
            while (0..8).contains(&x) && (0..8).contains(&y) {
                let bit = 1u64 << (x + 8 * y);
                if them & bit == 0 {
                    if us & bit != 0 {
                        result |= row
                    }
                    break;
                }
                row |= bit;
                x += dx;
                y += dy;
            }
        }
    }
    result
}
fn placements(s: State) -> Vec<u8> {
    let mut v = !(s.0 | s.1);
    let mut r = vec![];
    while v != 0 {
        let p = v.trailing_zeros() as u8;
        v &= v - 1;
        if captures(s, p) != 0 {
            r.push(p)
        }
    }
    r
}
fn legal(s: State) -> Vec<u8> {
    let mut m = placements(s);
    if m.is_empty() && !placements((s.1, s.0)).is_empty() {
        m.push(64)
    }
    m
}
fn play(s: State, p: u8) -> State {
    if p == 64 {
        assert_eq!(legal(s), [64]);
        return (s.1, s.0);
    }
    assert!(p < 64);
    let f = captures(s, p);
    assert_ne!(f, 0);
    (s.1 & !f, s.0 | f | (1 << p))
}
fn margin(s: State) -> i32 {
    s.0.count_ones() as i32 - s.1.count_ones() as i32
}
fn proof(s: State, own: bool, actions: &mut impl Iterator<Item = u8>) -> bool {
    let l = legal(s);
    if l.is_empty() {
        return if own { margin(s) > 0 } else { margin(s) < 0 };
    }
    if own {
        return proof(
            play(s, actions.next().expect("missing action")),
            false,
            actions,
        );
    }
    l.into_iter().all(|p| proof(play(s, p), true, actions))
}
fn ceiling(s: State, own: bool, k: usize, offers: &HashMap<State, Vec<u8>>) -> bool {
    let l = legal(s);
    if l.is_empty() {
        return if own { margin(s) > 0 } else { margin(s) < 0 };
    }
    if !own {
        return l.into_iter().all(|p| ceiling(play(s, p), true, k, offers));
    }
    let options = if k == 0 { &l[..] } else { &offers[&s][..k] };
    options
        .iter()
        .any(|&p| ceiling(play(s, p), false, k, offers))
}
fn bytes(x: &str) -> impl Iterator<Item = u8> + '_ {
    assert_eq!(x.len() % 2, 0);
    (0..x.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&x[i..i + 2], 16).unwrap())
}
fn main() {
    let mut root = (0, 0);
    let mut counts = [0usize; 4];
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let mut t = line.split_whitespace();
        match t.next().unwrap() {
            "R" => {
                root = bytes(t.next().unwrap())
                    .fold(((1 << 28) | (1 << 35), (1 << 27) | (1 << 36)), play);
                counts[0] += 1;
            }
            "L" | "G" => {
                let x = t.next().unwrap();
                let s = bytes(x).fold(root, play);
                assert!(legal(s).is_empty());
                let mut d = margin(s) * if x.len() % 4 == 0 { 1 } else { -1 };
                if line.starts_with("G") {
                    d = d.signum()
                }
                assert_eq!(d, t.next().unwrap().parse::<i32>().unwrap());
                counts[1] += 1;
            }
            "T" => {
                let mut a = bytes(t.next().unwrap());
                assert_eq!(proof(root, true, &mut a), t.next() == Some("1"));
                assert_eq!(a.next(), None);
                counts[2] += 1;
            }
            "C" => {
                let expected = t.next().unwrap();
                let mut offers = HashMap::new();
                for kv in t.by_ref() {
                    let s = (
                        u64::from_str_radix(&kv[..16], 16).unwrap(),
                        u64::from_str_radix(&kv[16..32], 16).unwrap(),
                    );
                    let actions = bytes(&kv[32..]).collect::<Vec<_>>();
                    let opts = legal(s);
                    assert!(actions.iter().all(|p| opts.contains(p)));
                    offers.insert(s, actions);
                }
                for (k, y) in [0, 2, 3].into_iter().zip(expected.bytes()) {
                    assert_eq!(ceiling(root, true, k, &offers), y == b'1')
                }
                counts[3] += 1;
            }
            _ => panic!("unknown check"),
        }
        assert!(t.next().is_none());
    }
    println!("{counts:?}");
}
