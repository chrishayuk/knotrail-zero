//! Frozen experts, sparse conditional revisions and independent qualification.
use super::*;
use knotrail_zero::policy::{
    cell_of, fits,
    regions::{Plan, Rule},
};
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::Arc,
};
mod assess;
mod learn;
fn archive() -> Dirs {
    Dirs {
        work: "work/capability".into(),
        out: "results/capability".into(),
    }
}
fn file(d: &Dirs, seed: u64, g: u32, id: &str) -> String {
    format!("{}/players/{seed}-{g}-{id}.zero", d.out)
}
fn save_plan(d: &Dirs, seed: u64, g: u32, id: &str, p: &Plan) {
    let text = p.encode();
    assert_eq!(&Plan::decode(&text).unwrap(), p);
    fs::write(file(d, seed, g, id), text).unwrap()
}
fn player(p: &Plan) -> Player {
    Player::Regions(Arc::new(p.compile(&C4)))
}
fn plan(d: &Dirs, seed: u64, g: u32, id: &str) -> Plan {
    Plan::decode(&fs::read_to_string(file(d, seed, g, id)).unwrap()).unwrap()
}
fn boards(seed: u64) -> Vec<State> {
    fs::read_to_string(format!("{}/boards", pairs(&archive(), seed)))
        .unwrap()
        .lines()
        .map(|line| {
            let (a, b) = line.split_once(' ').unwrap();
            State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }
        })
        .collect()
}
fn plain(p: Policy) -> Plan {
    Plan {
        base: p,
        changes: vec![],
        rule: Rule::Leaf(0),
    }
}
fn hits(p: &Policy, s: State) -> Vec<usize> {
    let moves = C4.moves(&s);
    let xy: Vec<_> = moves
        .as_slice()
        .iter()
        .map(|&m| cell_of(&C4, C4.landing(&s, m)))
        .collect();
    p.terms
        .iter()
        .map(|t| {
            xy.iter()
                .filter(|&&(x, y)| fits(&C4, &t.template, &s, x, y))
                .count()
        })
        .collect()
}
fn play(d: &Dirs, args: &[String]) {
    let seed = arg(args, "seed", 101);
    let method = arg(args, "method", String::from("tree"));
    let g = arg(args, "step", 500);
    let history = arg(args, "moves", String::new());
    let p = player(&plan(d, seed, g, &method));
    let mut s = C4.start();
    for c in history.bytes() {
        assert!(
            (b'1'..=b'7').contains(&c)
                && C4.outcome(&s).is_none()
                && C4.moves(&s).as_slice().contains(&(c - b'1'))
        );
        s = C4.play(&s, c - b'1');
    }
    assert!(C4.outcome(&s).is_none());
    println!(
        "{method} seed {seed} step {g}, column {}, zero simulations",
        1 + pick(&p, s)
    );
}
pub fn run(args: &[String]) {
    let d = Dirs {
        work: arg(args, "work", "work/route".into()),
        out: arg(args, "out", "results/route".into()),
    };
    fs::create_dir_all(format!("{}/players", d.out)).unwrap();
    let threads = arg(args, "threads", 8);
    match arg(args, "stage", String::from("fit")).as_str() {
        "fit" => {
            par::map(&ALL, threads, |_, &s| learn::fit(&d, s));
        }
        "play" => play(&d, args),
        "term" => learn::term(&d),
        "open" => assess::open(&d, threads),
        "matches" => assess::matches(&d, threads),
        "sealed" => assess::sealed(&d, threads),
        _ => panic!("unknown route stage"),
    }
}
