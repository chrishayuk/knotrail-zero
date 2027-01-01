//! What one generation of a course learned from. The games of a generation
//! follow from its player and its seed, so they are played again here.
//! training LOOP.knot GENERATION SEED THREADS OUT RESERVE PLAYER...
//! One line in OUT for each position of the games that taught: the game, the
//! cells from below (1 is the side to move, 2 the other), the share of the
//! search that each column got, and then the chances that the votes of each
//! PLAYER give to the columns. A column that is full has a minus.
use knotrail_zero::{
    game::C4,
    general::{
        course,
        mind::{Mind, Ready},
        play,
        store::Book,
        Rules,
    },
    policy::softmax,
};
use std::{collections::HashSet, env, fmt::Write, fs, path::Path};

fn main() {
    let a: Vec<String> = env::args().collect();
    let n = |i: usize| a[i].parse::<u64>().unwrap();
    let (g, k) = (&C4, n(2));
    let cfg = course::Cfg::new(n(3), n(4) as usize).first;
    let line = |l: &str, mirror: bool| {
        l.bytes().fold(g.start(), |s, c| {
            let c = (c - b'0') as u16;
            Rules::play(g, &s, if mirror { 6 - c } else { c })
        })
    };
    let reserve: HashSet<_> = fs::read_to_string(&a[6])
        .unwrap()
        .lines()
        .flat_map(|l| [line(l, false), line(l, true)])
        .collect();
    let file = Path::new(&a[1]);
    let book = Book::open(file, &Book::read(file).unwrap()).unwrap();
    let mind = book.mind(book.history().unwrap()[k as usize]).unwrap();
    let games = play::lessons(g, &mind, &cfg.play, &reserve, n(3) * 10_000 + k);
    let read = |f: &String| Mind::from_text(&fs::read_to_string(f).unwrap()).unwrap();
    let players: Vec<Ready> = a[7..].iter().map(|f| Ready::new(g, &read(f))).collect();
    let (mut out, mut taught) = (String::new(), 0);
    for (i, game) in games.iter().enumerate().filter(|(i, _)| i % 10 > 0) {
        taught += game.len();
        for l in game {
            let mut cells = vec![0; g.cells()];
            g.look(&l.s, &mut cells);
            write!(out, "{i} ").unwrap();
            cells.iter().for_each(|c| write!(out, "{c}").unwrap());
            let mut tell = |p: &[f64]| {
                for c in 0..7 {
                    let at = l.moves.iter().position(|&m| m == c);
                    let said = at.map_or("-".into(), |i| format!("{:.3}", p[i]));
                    write!(out, "{}{said}", if c == 0 { ' ' } else { ',' }).unwrap();
                }
            };
            tell(&l.share.iter().map(|x| *x as f64).collect::<Vec<_>>());
            for r in &players {
                let mut v = r.scores(g, &l.s, &l.moves, usize::MAX);
                softmax(&mut v);
                tell(&v);
            }
            out.push('\n');
        }
    }
    fs::write(&a[5], out).unwrap();
    println!("generation {k}: {} games, {taught} lessons", games.len());
}
