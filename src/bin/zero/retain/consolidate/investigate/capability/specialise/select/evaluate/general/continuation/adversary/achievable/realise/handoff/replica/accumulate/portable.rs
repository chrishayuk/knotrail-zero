//! One portable direct player per training history. No dependence on the
//! study's scratch data at play time. Never infer ownership from a move alone.
use super::*;
const MAGIC: &str = "accumulate-v1";
const MODES: [&str; 4] = ["ab", "hab", "strict", "free"];
struct Pack {
    player: Shared,
    plans: [Plan; 4],
}
fn numbers(row: &str, n: usize) -> Option<Vec<f64>> {
    let values: Vec<_> = row
        .split_whitespace()
        .map(|t| t.parse::<f64>().ok().filter(|x| x.is_finite()))
        .collect::<Option<_>>()?;
    (values.len() == n).then_some(values)
}
fn digits(text: &str) -> Option<Plan> {
    if text.len() != CELLS {
        return None;
    }
    let mut p = Plan([0; CELLS]);
    for (j, b) in text.bytes().enumerate() {
        if !(b'0'..=b'4').contains(&b) {
            return None;
        }
        p.0[j] = b - b'0'
    }
    Some(p)
}
impl Pack {
    fn text(&self) -> String {
        let b = &self.player.a.b;
        let mut parts = vec![
            MAGIC.to_string(),
            encode(&b.ps, &b.old),
            self.player.a.entry.text(),
        ];
        let row = |v: &[f64]| v.iter().map(f64::to_string).collect::<Vec<_>>().join(" ");
        for c in &self.player.extra {
            parts.push(match c {
                None => "off".into(),
                Some(c) => format!("{}\n{}\n{}", c.cut, row(&c.weights), row(&c.gate)),
            })
        }
        for p in self.plans {
            parts.push(p.0.iter().map(|n| char::from(b'0' + *n)).collect())
        }
        parts.join("\n---\n") + "\n"
    }
    fn parse(text: &str) -> Option<Self> {
        let mut parts = text.strip_suffix('\n')?.split("\n---\n");
        if parts.next()? != MAGIC {
            return None;
        }
        let (ps, old) = decode(parts.next()?)?;
        if ps.len() != NONE {
            return None;
        }
        let b = Bank::new(ps, old.clone(), old);
        let entry = Rule::parse(parts.next()?, b.width())?;
        let mut extra = std::array::from_fn(|_| None);
        for item in &mut extra {
            let t = parts.next()?;
            if t == "off" {
                continue;
            }
            let mut rows = t.lines();
            let cut = rows.next()?.parse::<f64>().ok().filter(|n| n.is_finite())?;
            let weights = numbers(rows.next()?, b.weights.len())?;
            let gate = numbers(rows.next()?, WIDTH + 2 * b.width())?;
            if rows.next().is_some() {
                return None;
            }
            *item = Some(Extra { cut, weights, gate })
        }
        let mut plans = [Plan([0; CELLS]); 4];
        for p in &mut plans {
            *p = digits(parts.next()?)?
        }
        if parts.next().is_some() {
            return None;
        }
        Some(Self {
            player: Shared {
                a: Agent { b, entry },
                extra,
            },
            plans,
        })
    }
    fn act(&self, mode: usize, x: State, k: usize) -> Move {
        self.plans[mode].act(&self.player.options(x, k))
    }
}
pub(super) fn export(d: &Dirs, threads: usize) {
    let folder = format!("{}/players", d.out);
    fs::create_dir(&folder).unwrap();
    let records = par::map(&ALL, threads, |_, &s| {
        let pack = Pack {
            player: Shared::new(s),
            plans: [
                Plan::fixed(&[2, 3]),
                Plan::fixed(&[1, 2, 3]),
                Plan::read(d, s, "strict-500"),
                Plan::read(d, s, "free-500"),
            ],
        };
        let text = pack.text();
        let path = format!("{folder}/{s}.zero");
        fs::write(&path, &text).unwrap();
        let loaded = Pack::parse(&fs::read_to_string(&path).unwrap()).unwrap();
        assert_eq!(loaded.text(), text);
        let separate = PlayerSet::new(&parent(), s);
        let (sample, _) = learn::panel(&separate.prior.a.b, s);
        let mut checked = 0;
        for (x, _) in sample {
            for k in 0..=NONE {
                let c = loaded.player.options(x, k);
                for j in 0..4 {
                    assert_eq!(c.actions[j], separate.act(j, x, k))
                }
                for j in 0..4 {
                    assert_eq!(
                        pack.plans[j].act(&pack.player.options(x, k)),
                        loaded.plans[j].act(&c)
                    );
                    checked += 1
                }
            }
        }
        (s, text.len(), checked)
    });
    let mut table = log(d, "portable", "history file_bytes decisions_checked");
    for (s, n, k) in records {
        writeln!(table, "{s} {n} {k}").unwrap()
    }
}
pub(super) fn apply(x: State, m: u8) -> State {
    assert!(
        C4.outcome(&x).is_none() && C4.moves(&x).as_slice().contains(&m),
        "illegal move"
    );
    C4.play(&x, m)
}
pub(super) fn column(c: u8) -> u8 {
    assert!((b'1'..=b'7').contains(&c), "columns are 1 through 7");
    c - b'1'
}
pub(super) fn recommend(d: &Dirs, args: &[String]) {
    let s = arg(args, "history", 101u64);
    let file = arg(args, "file", format!("{}/players/{s}.zero", d.out));
    let pack = Pack::parse(&fs::read_to_string(file).unwrap()).expect("invalid accumulated player");
    let arm = arg(args, "arm", String::from("ab"));
    let mode = MODES
        .iter()
        .position(|&v| v == arm)
        .expect("expected ab, hab, strict or free");
    let mut x = C4.start();
    for c in arg(args, "start", String::new()).bytes() {
        x = apply(x, column(c))
    }
    let mut owner = NONE;
    for c in arg(args, "replies", String::new()).bytes() {
        let (m, k) = pack.act(mode, x, owner);
        x = apply(apply(x, m), column(c));
        owner = k
    }
    assert!(C4.outcome(&x).is_none(), "terminal position");
    let (m, k) = pack.act(mode, x, owner);
    println!("arm {arm} move {} owner {k}", m + 1)
}
#[test]
fn route_data_must_be_complete_and_bounded() {
    assert!(digits(&"4".repeat(CELLS)).is_some());
    assert!(digits(&"5".repeat(CELLS)).is_none());
    assert!(digits("0").is_none());
    assert!(numbers("NaN", 1).is_none())
}

pub(super) fn load_bank(file: &str) -> Shared {
    Pack::parse(&fs::read_to_string(file).unwrap())
        .expect("invalid bank")
        .player
}
