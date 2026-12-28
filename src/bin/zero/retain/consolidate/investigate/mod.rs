//! Continue independent joint histories. The slow player never supplies wake
//! decisions here, so the same recorded wake trajectory serves every branch.
use super::*;
const SEEDS: [u64; 3] = [101, 102, 103];
pub(super) fn initial(seed: u64) -> Mind {
    let book = Evaluator::open(Path::new(&format!(
        "work/retention/long-{seed}/learning.knotrail"
    )))
    .unwrap();
    assert_eq!(book.progress(book.tip).unwrap().unwrap().generation, 100);
    book.mind(book.tip).unwrap()
}
pub(super) fn record(dir: &str, g: u32, fast: &Mind, batch: &[Event], key: u64) {
    save(dir, g, "wake", fast);
    let mut out = BufWriter::new(fs::File::create(format!("{dir}/{g}.batch")).unwrap());
    writeln!(out, "{key}").unwrap();
    for e in batch {
        write!(out, "{} {} {}", e.lesson.s.mine, e.lesson.s.theirs, e.value).unwrap();
        for v in &e.lesson.share {
            write!(out, " {v}").unwrap()
        }
        writeln!(out).unwrap()
    }
}
pub fn run(args: &[String]) {
    let dirs = Dirs {
        work: arg(args, "work", "work/repair".into()),
        out: arg(args, "out", "results/repair".into()),
    };
    fs::create_dir_all(&dirs.work).unwrap();
    fs::create_dir_all(&dirs.out).unwrap();
    let threads = arg(args, "threads", 9);
    let stage = arg(args, "stage", String::from("wake"));
    match stage.as_str() {
        "extend" => {
            par::map(&SEEDS, threads, |_, &s| locate::extend(&dirs, s));
        }
        "proofs" => measure::proofs(&dirs, threads),
        "matches" => measure::matches(&dirs, threads),
        "branches" => {
            par::map(&SEEDS, threads, |_, &s| locate::branches(&dirs, s));
        }
        "long" => long::run(&dirs, threads),
        "diagnostic" => {
            par::map(&SEEDS, threads, |_, &s| diagnostic::run(&dirs, s));
        }
        "single" => {
            par::map(&SEEDS, threads, |_, &s| locate::single(&dirs, s));
        }
        "wake" => {
            par::map(&SEEDS, threads, |_, &s| train(&dirs, s, "R", 500));
        }
        _ => panic!("unknown repair stage"),
    }
}

use super::repair::{pick, rehearsal};
use crate::{args::load_mind, teachers::canonical};
use knotrail_zero::strategy::{verify, verify_with_limit};
use std::collections::HashSet;
pub mod capability;
mod diagnostic;
mod locate;
mod long;
mod measure;
fn log(d: &Dirs, name: &str, columns: &str) -> BufWriter<fs::File> {
    let mut f = BufWriter::new(fs::File::create(format!("{}/{name}.txt", d.out)).unwrap());
    writeln!(f, "{columns}").unwrap();
    f
}
fn dir(d: &Dirs, seed: u64) -> String {
    format!("{}/R-{seed}-500", d.work)
}
fn read(dir: &str, g: u32, name: &str) -> Mind {
    load_mind(&format!("{dir}/{g}-{name}.model"))
}
fn check(p: &Player, s: State) -> (char, usize, String) {
    let result = verify(s, |_, t| pick(p, t));
    assert_ne!(result.0, '?');
    result
}
#[derive(Clone, Copy)]
struct Anchor {
    root: State,
    old: bool,
    calls: usize,
    slot: usize,
}
fn anchors(d: &Dirs, seed: u64) -> Vec<Anchor> {
    let path = dir(d, seed);
    let old = direct(&read(&path, 0, "slow").policy);
    let current = direct(&read(&path, 100, "slow").policy);
    let mut result = vec![];
    let mut seen = HashSet::new();
    for row in fs::read_to_string(format!("{path}/boards"))
        .unwrap()
        .lines()
        .take(12800)
    {
        let (a, b) = row.split_once(' ').unwrap();
        let root = State {
            mine: a.parse().unwrap(),
            theirs: b.parse().unwrap(),
        };
        if !seen.insert(canonical(root)) {
            continue;
        }
        let bounded = |p: &Player| verify_with_limit(root, |_, t| pick(p, t), 1024);
        let (status, calls, _) = bounded(&old);
        let was = status == 'W' && calls > 1;
        if !was {
            if status != 'F' {
                continue;
            }
            let (status, n, _) = bounded(&current);
            if status != 'W' || n < 2 {
                continue;
            }
        }
        result.push(Anchor {
            root,
            old: was,
            calls,
            slot: result.len() % 4,
        });
    }
    assert!(!result.is_empty());
    result
}
fn status(m: &Mind, panel: &[Anchor]) -> Vec<bool> {
    let p = direct(&m.policy);
    panel.iter().map(|a| check(&p, a.root).0 == 'W').collect()
}
#[derive(Clone, Copy, Default)]
struct Change {
    kept: usize,
    lost: usize,
    added: usize,
    lost_new: usize,
}
fn delta(panel: &[Anchor], before: &[bool], after: &[bool]) -> Change {
    assert_eq!(panel.len(), before.len());
    assert_eq!(panel.len(), after.len());
    let mut c = Change::default();
    for ((a, &x), &y) in panel.iter().zip(before).zip(after) {
        match (x, y) {
            (true, true) => c.kept += 1,
            (true, false) => {
                c.lost += 1;
                c.lost_new += usize::from(!a.old)
            }
            (false, true) => c.added += 1,
            _ => {}
        }
    }
    c
}
fn private(book: &mut Evaluator, m: &Mind) -> String {
    let tip = book.tip;
    let pin = book.trial_mind(m).unwrap();
    assert_eq!(book.mind(pin).unwrap(), *m);
    assert_eq!(book.tip, tip);
    hex(&pin)
}
fn improves(x: Change, best: Change) -> bool {
    x.added > x.lost
        && x.lost * 4 <= x.added
        && (x.added - x.lost > best.added - best.lost
            || (x.added - x.lost == best.added - best.lost && x.lost < best.lost))
}
fn qualify(
    book: &mut Evaluator,
    m: &Mind,
    next: &Mind,
    panel: &[Anchor],
    before: &[bool],
) -> (Mind, u32, Change) {
    let mut keep = (m.clone(), 0, Change::default());
    for pct in [25, 50, 100] {
        let mut trial = m.clone();
        trial.consolidate(next, pct as f64 / 100.);
        private(book, &trial);
        let c = delta(panel, before, &status(&trial, panel));
        if improves(c, keep.2) {
            keep = (trial, pct, c)
        }
    }
    keep
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn gate_counts_collateral_and_rejects_excess_losses() {
        let item = Anchor {
            root: C4.start(),
            old: false,
            calls: 2,
            slot: 2,
        };
        let panel = [item; 5];
        let c = delta(
            &panel,
            &[true, false, false, false, false],
            &[false, true, true, true, true],
        );
        assert_eq!((c.lost, c.lost_new, c.added), (1, 1, 4));
        assert!(improves(c, Change::default()));
        assert!(!improves(Change { added: 3, ..c }, Change::default()));
        assert!(!improves(c, c));
    }
}
