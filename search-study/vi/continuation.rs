//! A private branch competes against its own frozen starting scorer.
//! The callback sees the stored starting states, generic rules, fitted
//! programme and policy text. It never calls the assessment binary.
use super::*;
use crate::game::{State, ENV};
use crate::policy::{CompiledPolicy, Policy};
use crate::relations::Rules;
const TEST_GAMES: Id = 550;
const ORDINALS: Id = 551;
const OPPONENT: Id = 552;
const CODE: Id = 553;
const ACCEPTANCE: Id = 554;
const ORIGINAL: Id = 555;

fn bytes(xs: &[i32]) -> Vec<u8> {
    xs.iter().map(|v| *v as u8).collect()
}

struct Match {
    rules: Rules,
    base: CompiledPolicy,
    programme: Vec<[i32; 4]>,
}
impl Match {
    fn scores(&self, s: State, player: bool) -> Vec<i32> {
        let mask = if player {
            self.rules.complete(s.mine, s.theirs, 0, 64, true)
        } else {
            0
        };
        let mut act = Vec::with_capacity(self.programme.len());
        ENV.moves(&s)
            .as_slice()
            .iter()
            .map(|&a| {
                assert!(a < 64);
                let mut z = (self.base.raw(&s, 1 << a) * FIX).round() as i32;
                if player {
                    act.clear();
                    let row = probe(a as usize, s.mine, s.theirs, mask, false);
                    for &[l, r, g, w] in &self.programme {
                        let v = if g < 0 || act[g as usize] != 0 {
                            count(&row, l as usize, r as usize)
                        } else {
                            0
                        };
                        act.push(v);
                        z += v * w;
                    }
                }
                z
            })
            .collect()
    }
    fn game(&self, mut s: State, mut player: bool) -> i32 {
        for _ in 0..=121 {
            if let Some(outcome) = ENV.outcome(&s) {
                return 1 + if player {
                    outcome as i32
                } else {
                    -(outcome as i32)
                };
            }
            let options = ENV.moves(&s);
            let moves = options.as_slice();
            let a = if moves.len() == 1 {
                moves[0]
            } else {
                let values = self.scores(s, player);
                moves[(0..values.len())
                    .max_by_key(|&i| (values[i], std::cmp::Reverse(i)))
                    .unwrap()]
            };
            s = ENV.play(&s, a);
            player = !player;
        }
        panic!("unbounded play")
    }
}
pub fn games(x: &[&V]) -> V {
    let policy = String::from_utf8(bytes(x[5])).unwrap();
    let code = bytes(x[6]);
    let evaluator = Match {
        base: Policy::from_text(&policy).unwrap().compile(&ENV),
        rules: Rules::new(
            x[7..15]
                .iter()
                .map(|r| std::array::from_fn(|i| r[i] as i8 as i32))
                .collect(),
        ),
        programme: code
            .as_chunks::<16>()
            .0
            .iter()
            .map(|t| {
                std::array::from_fn(|j| i32::from_le_bytes(t[j * 4..j * 4 + 4].try_into().unwrap()))
            })
            .collect(),
    };
    let boards = words(x[2])
        .zip(words(x[3]))
        .map(|(mine, theirs)| State { mine, theirs })
        .collect::<Vec<_>>();
    let mut ans = vec![];
    let mut start = 0;
    let mut selected = bytes(x[4])
        .as_chunks::<4>()
        .0
        .iter()
        .map(|&b| u32::from_le_bytes(b) as usize)
        .collect::<Vec<_>>();
    assert_eq!(selected.len(), 128);
    selected.reverse();
    for (i, &n) in x[1].iter().enumerate() {
        let end = start + n as usize;
        if selected.last() == Some(&i) {
            assert!(i >= x[15][0] as usize);
            let s = boards[i];
            assert_eq!(evaluator.scores(s, true), x[0][start..end]);
            ans.push(evaluator.game(s, true));
            ans.push(evaluator.game(s, false));
            selected.pop();
        }
        start = end;
    }
    assert_eq!(ans.len(), 256);
    ans
}
fn compile(g: &Graph<'_>) -> Vec<u8> {
    let mut code = vec![];
    for &id in &links(g, ASK)[8..] {
        let n = g.get(id).unwrap();
        let t = [
            u(&n.record, "left") as i32,
            u(&n.record, "right") as i32,
            integer(&n.record, "gate"),
            integer(&g.get(id + 1).unwrap().record, "weight"),
        ];
        for v in t {
            code.extend(v.to_le_bytes())
        }
    }
    code
}
pub fn augment(g: &Graph<'_>, terms: &[i32], rate: i32) -> Edit {
    let mut buf = compile(g);
    for &[a, b, c, w] in terms.as_chunks::<4>().0 {
        for v in [a, b, c, w * rate / 2] {
            buf.extend(v.to_le_bytes())
        }
    }
    column(CODE, &buf)
}
pub fn enrol(r: &mut Repository, st: &mut Store<'_>, a: &[String]) {
    let head = r.head("main").unwrap().unwrap();
    let g = Graph::open(st, head).unwrap();
    assert_eq!(u(&g.get(TICK).unwrap().record, "value"), 0);
    let mut inputs = vec![CURRENT, SIZES, 1, 2, ORDINALS, OPPONENT, CODE];
    inputs.extend(800..808);
    inputs.push(BOUND);
    let edits = [
        column(ORDINALS, &fs::read(&a[3]).unwrap()),
        column(OPPONENT, &fs::read(&a[4]).unwrap()),
        column(CODE, &compile(&g)),
        constant(ACCEPTANCE, a[5].parse().unwrap()),
        node(TEST_GAMES, "vi_games", &[]),
        row(TEST_GAMES, &inputs),
    ];
    let c = commit(st, &[head], &edits).unwrap();
    let tip = r.publish("main", &c, &[]).unwrap();
    c.admit(st).unwrap();
    let original = evaluate(st, tip, &[TEST_GAMES], vec![]);
    let c = commit(st, &[tip], &[column(ORIGINAL, &bytes(&original[0]))]).unwrap();
    let now = r.publish("main", &c, &[]).unwrap();
    c.admit(st).unwrap();
    report(st, now);
}
fn outcomes(st: &Store<'_>, tip: Pin) -> V {
    let s = evaluate(st, tip, &[TEST_GAMES], vec![]).pop().unwrap();
    println!(
        "games {}",
        s.iter()
            .map(|&n| char::from(b'0' + n as u8))
            .collect::<String>()
    );
    s
}
pub struct Judge {
    method: Id,
    best: i32,
    base: i32,
    original: V,
}
impl Judge {
    pub fn new(st: &Store<'_>, tip: Pin, g: &Graph<'_>) -> Self {
        let original = evaluate(st, tip, &[ORIGINAL], vec![]).pop().unwrap();
        let total = outcomes(st, tip).iter().sum();
        Self {
            method: u(&g.get(ACCEPTANCE).unwrap().record, "value"),
            best: total,
            base: total,
            original,
        }
    }
    pub fn consider(&mut self, st: &Store<'_>, p: Pin, improves: bool) -> bool {
        let z = outcomes(st, p);
        let total = z.iter().sum::<i32>();
        let original = self.original.iter().filter(|&&v| v == 2).count();
        let retained = self
            .original
            .iter()
            .zip(&z)
            .filter(|&(&a, &b)| a == 2 && b == 2)
            .count();
        match self.method {
            0 => improves,
            1 => {
                if total > self.base && (total > self.best || total == self.best && improves) {
                    self.best = total;
                    true
                } else {
                    false
                }
            }
            2 => improves && total >= self.base && 20 * retained >= 19 * original,
            _ => panic!(),
        }
    }
}
