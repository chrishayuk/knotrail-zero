//! Shared historical move computations and prospective selection experiments.
use super::*;
use knotrail_zero::policy::specialists::Dictionary;
mod evaluate;
mod oracle;
mod sealed;
fn archive() -> Dirs {
    Dirs {
        work: "work/capability".into(),
        out: "results/capability".into(),
    }
}
fn history(s: u64) -> Vec<Policy> {
    let cap = archive();
    let path = pairs(&cap, s);
    let book = Evaluator::open(Path::new(&format!("{path}/history.knotrail"))).unwrap();
    let commits: HashMap<_, _> = book
        .history()
        .unwrap()
        .into_iter()
        .map(|r| (hex(&r.commit), r.commit))
        .collect();
    let mut policies = vec![];
    for row in fs::read_to_string(format!("{}/R-{s}-500.txt", source(&cap, s).out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let f: Vec<_> = row.split_whitespace().collect();
        let g = f[0].parse::<u32>().unwrap();
        if g % 5 == 0 {
            let p = book.mind(commits[f[11]]).unwrap().policy;
            if g % 25 == 0 {
                assert_eq!(p, read(&path, g, "slow").policy)
            }
            policies.push(p)
        }
    }
    assert_eq!(policies.len(), 100);
    policies
}
fn open_roots() -> Vec<State> {
    fs::read_to_string("results/repair/roots.txt")
        .unwrap()
        .lines()
        .skip(1)
        .map(|l| {
            let f: Vec<_> = l.split_whitespace().collect();
            State {
                mine: f[2].parse().unwrap(),
                theirs: f[3].parse().unwrap(),
            }
        })
        .collect()
}
pub fn run(args: &[String]) {
    let d = Dirs {
        work: arg(args, "work", "work/specialise".into()),
        out: arg(args, "out", "results/specialise".into()),
    };
    fs::create_dir_all(&d.out).unwrap();
    fs::create_dir_all(&d.work).unwrap();
    let threads = arg(args, "threads", 8);
    match arg(args, "stage", String::from("oracle")).as_str() {
        "oracle" => oracle::run(&d, threads),
        "sealed" => sealed::run(&d, threads, arg(args, "key", 0u64)),
        "matches" => evaluate::matches(&d, threads),
        "proof" => evaluate::proof(&d, threads),
        "profile" => profile::run(&d, threads),
        "play" => play_one(&d, args),
        "train" => mentor::train(&d, threads),
        _ => panic!("unknown stage"),
    }
}
use knotrail_zero::policy::specialists::Selector;
mod mentor;
pub(in crate::retain::consolidate) use mentor::Mentor;
fn encode(ps: &[Policy], rule: &Selector) -> String {
    let mut text = format!("specialists-v1 {} {}\n", ps.len(), rule.text());
    let latest = ps.last().unwrap();
    text += &latest.to_text();
    for p in &ps[..ps.len() - 1] {
        let weights = p
            .terms
            .iter()
            .zip(&latest.terms)
            .map(|(a, b)| {
                assert_eq!(a.template, b.template);
                assert_eq!(a.born, b.born);
                a.weight.to_string()
            })
            .collect::<Vec<_>>()
            .join(" ");
        text += &format!("prior {weights}\n")
    }
    text
}
fn decode(text: &str) -> Option<(Vec<Policy>, Selector)> {
    let (header, body) = text.split_once('\n')?;
    let (n, tree) = header.strip_prefix("specialists-v1 ")?.split_once(' ')?;
    let n = n
        .parse::<usize>()
        .ok()
        .filter(|&n| (1..=128).contains(&n))?;
    let mut rows = body.split("prior ");
    let last = Policy::from_text(rows.next()?)?;
    if last.terms.is_empty() || last.terms.iter().any(|t| !t.weight.is_finite()) {
        return None;
    }
    let rule = Selector::parse(tree, n, last.terms.len())?;
    let mut ps = vec![];
    for row in rows {
        let mut p = Policy::default();
        for (i, v) in row.split_whitespace().enumerate() {
            let mut t = last.terms.get(i)?.clone();
            t.weight = v.parse::<f64>().ok().filter(|w| w.is_finite())?;
            p.terms.push(t)
        }
        if p.terms.is_empty() {
            return None;
        }
        ps.push(p)
    }
    ps.push(last);
    (ps.len() == n).then_some((ps, rule))
}
use std::sync::Arc;
mod profile;
fn routed(dict: &Arc<Dictionary>, rule: Selector) -> Player {
    Player::Specialists(dict.clone(), rule)
}
fn load(d: &Dirs, s: u64, g: u32, id: &str) -> (Vec<Policy>, Selector) {
    let file = format!("{}/players/{id}-{s}-{g}.zero", d.out);
    decode(&fs::read_to_string(file).unwrap()).unwrap()
}
fn play_one(d: &Dirs, args: &[String]) {
    let s = arg(args, "seed", 101);
    let g = arg(args, "step", 500);
    let (ps, rule) = load(d, s, g, &arg(args, "arm", "teacher".to_string()));
    let dict = Dictionary::new(&C4, &ps);
    let mut board = C4.start();
    for c in arg(args, "moves", String::new()).bytes() {
        assert!(
            (b'1'..=b'7').contains(&c)
                && C4.outcome(&board).is_none()
                && C4.moves(&board).as_slice().contains(&(c - b'1'))
        );
        board = C4.play(&board, c - b'1');
    }
    assert!(C4.outcome(&board).is_none());
    let i = rule.select(&dict, &C4, &board);
    let step = if i + 1 == ps.len() { g } else { 100 * i as u32 };
    println!(
        "policy from step {step}, column {}, zero simulations",
        dict.choose(&C4, &board, i) + 1
    );
}

pub mod select;
