//! Independent replay of all terminal scores, plus two Othello WDL solvers.
//! Run from the checkout root. The standalone binary uses no agent or weight.
#![allow(dead_code)]
#[path = "../othello/game.rs"]
mod game;
use game::{State, ENV};
use std::io::{self, BufRead};

fn connect(line: &str) -> i32 {
    let mut board = [[0i32; 6]; 7];
    let mut player = 1;
    for (i, x) in line.bytes().enumerate() {
        let x = (x - b'0') as usize;
        let y = board[x].iter().position(|&v| v == 0).unwrap();
        board[x][y] = player;
        for (dx, dy) in [(1, 1), (1, 0), (1, -1), (0, 1)] {
            let mut count = 1;
            for sign in [-1, 1] {
                let (mut a, mut b) = (x as i32, y as i32);
                loop {
                    a += sign * dx;
                    b += sign * dy;
                    if !(0..7).contains(&a)
                        || !(0..6).contains(&b)
                        || board[a as usize][b as usize] != player
                    {
                        break;
                    }
                    count += 1;
                }
            }
            if count >= 4 {
                assert_eq!(i + 1, line.len());
                return player;
            }
        }
        player = -player;
    }
    assert_eq!(line.len(), 42);
    0
}

fn othello(line: &str) -> State {
    let mut s = ENV.start();
    for i in (0..line.len()).step_by(2) {
        let m = u8::from_str_radix(&line[i..i + 2], 16).unwrap();
        assert!(ENV.moves(&s).as_slice().contains(&m));
        s = ENV.play(&s, m);
    }
    s
}
fn solve(s: State) -> i32 {
    if let Some(r) = ENV.outcome(&s) {
        return r as i32;
    }
    ENV.moves(&s)
        .as_slice()
        .iter()
        .map(|&a| -solve(ENV.play(&s, a)))
        .max()
        .unwrap()
}

// Independent ray scanning, board represented from the mover's perspective.
type Board = [i8; 64];
fn after(b: Board, m: usize) -> Option<Board> {
    if b[m] != 0 {
        return None;
    }
    let mut child = b.map(|x| -x);
    let mut changed = false;
    for dx in -1..=1 {
        for dy in -1..=1 {
            if dx == 0 && dy == 0 {
                continue;
            }
            let mut k = 1;
            loop {
                let x = m as i32 % 8 + dx * k;
                let y = m as i32 / 8 + dy * k;
                if !(0..8).contains(&x) || !(0..8).contains(&y) {
                    break;
                }
                match b[(8 * y + x) as usize] {
                    -1 => k += 1,
                    1 if k > 1 => {
                        for j in 0..k {
                            child[(m as i32 + j * (dx + 8 * dy)) as usize] = -1
                        }
                        changed = true;
                        break;
                    }
                    _ => break,
                }
            }
        }
    }
    changed.then_some(child)
}
fn wdl(b: Board, passed: bool) -> i32 {
    let mut best = -2;
    for i in 0..64 {
        if let Some(next) = after(b, i) {
            best = best.max(-wdl(next, false));
            if best == 1 {
                break;
            }
        }
    }
    if best >= -1 {
        best
    } else if passed {
        i32::from(b.iter().sum::<i8>()).signum()
    } else {
        -wdl(b.map(|x| -x), true)
    }
}

fn main() {
    for r in io::stdin().lock().lines() {
        let r = r.unwrap();
        let (kind, line) = r.split_once(' ').unwrap();
        match kind {
            "c" => println!("{}", connect(line)),
            "o" => println!(
                "{}",
                (ENV.outcome(&othello(line)).unwrap() as i32)
                    * if line.len() % 4 == 0 { 1 } else { -1 }
            ),
            "solve" => {
                let s = othello(line);
                assert_eq!((s.mine | s.theirs).count_ones(), 58);
                let b = std::array::from_fn(|i| {
                    ((s.mine >> i) & 1) as i8 - ((s.theirs >> i) & 1) as i8
                });
                let mut row = Vec::new();
                for a in 0..64 {
                    let z = after(b, a);
                    assert_eq!(z.is_some(), ENV.moves(&s).as_slice().contains(&(a as u8)));
                    if let Some(next) = z {
                        let value = -solve(ENV.play(&s, a as u8));
                        assert_eq!(value, -wdl(next, false));
                        row.push(format!("{a} {value}"));
                    }
                }
                assert!(row.len() >= 2);
                println!("{}", row.join(" "));
            }
            _ => panic!("bad request"),
        }
    }
}
