// Independent grid replay including complete strategies and failed guarantees.
use std::io;
#[derive(Clone, Copy, Default)]
struct Grid {
    board: [[i8; 6]; 7],
    n: u8,
    winner: i8,
}
impl Grid {
    fn play(mut self, c: u8) -> Self {
        assert!(!self.done());
        let x = c as usize;
        let y = self.board[x].iter().position(|v| *v == 0).unwrap();
        let player = if self.n % 2 == 0 { 1 } else { -1 };
        self.n += 1;
        self.board[x][y] = player;
        for (dx, dy) in [(0, 1), (1, 0), (1, 1), (1, -1)] {
            for offset in -3..=0 {
                if (offset..offset + 4).all(|t| {
                    let i = x as i32 + t * dx;
                    let j = y as i32 + t * dy;
                    (0..7).contains(&i)
                        && (0..6).contains(&j)
                        && self.board[i as usize][j as usize] == player
                }) {
                    self.winner = player;
                    return self;
                }
            }
        }
        self
    }
    fn done(&self) -> bool {
        self.n == 42 || self.winner != 0
    }
    fn win(self, choices: &mut impl Iterator<Item = u8>, player: i8) -> bool {
        if self.done() {
            return self.winner == player;
        }
        if (self.n % 2 == 0) == (player == 1) {
            return self.play(choices.next().unwrap()).win(choices, player);
        }
        (0..7)
            .filter(|x| self.board[*x][5] == 0)
            .all(|x| self.play(x as u8).win(choices, player))
    }
}
fn path(s: &str) -> impl Iterator<Item = u8> + '_ {
    assert_eq!(s.len() % 2, 0);
    (0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap())
}
fn main() {
    let mut count = [0usize; 3];
    let mut root = Grid::default();
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let mut fields = line.split_whitespace();
        let op = fields.next().unwrap();
        let mut p = path(fields.next().unwrap());
        let player = if root.n % 2 == 0 { 1 } else { -1 };
        match op {
            "R" => {
                root = p.fold(Grid::default(), Grid::play);
                assert!(!root.done());
                count[0] += 1
            }
            "G" => {
                let b = p.fold(root, Grid::play);
                assert!(b.done());
                assert_eq!(
                    player * b.winner,
                    fields.next().unwrap().parse::<i8>().unwrap()
                );
                count[1] += 1
            }
            "T" => {
                assert_eq!(root.win(&mut p, player), fields.next().unwrap() == "1");
                assert!(p.next().is_none());
                count[2] += 1
            }
            _ => panic!(),
        }
        assert!(fields.next().is_none())
    }
    println!("{count:?}")
}
