//! The evaluator in Knotrail against the definition, and a search as a graph.
use knotrail::ordered2::{commit, Durability, Graph, Repository, Store, Verify};
use knotrail_zero::dump::{DumpEdge, DumpNode, SearchDump};
use knotrail_zero::game::{Game, State, C4, TTT};
use knotrail_zero::knot::*;
use knotrail_zero::mcts::{Config, Leaf, Search};
use knotrail_zero::model::{Model, Pred, Template, Term};
use knotrail_zero::rng::Rng;
use std::path::PathBuf;

fn dir(name: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("knotrail-zero-test-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d
}
fn random_term(rng: &mut Rng, born: u32) -> Term {
    let n = 1 + rng.below(4);
    let mut preds: Vec<Pred> = vec![];
    while preds.len() < n {
        let p = Pred {
            dy: rng.below(4) as i8,
            dx: rng.below(4) as i8 - 1,
            mask: 1 + rng.below(14) as u8,
        };
        if !preds.iter().any(|q| q.dy == p.dy && q.dx == p.dx) {
            preds.push(p);
        }
    }
    Term {
        template: Template::canonical(preds),
        weight: rng.unit() - 0.5,
        born,
    }
}
fn random_model(rng: &mut Rng, terms: usize) -> Model {
    let mut m = Model {
        bias: rng.unit() - 0.5,
        terms: vec![],
    };
    for i in 0..terms {
        m.terms.push(random_term(rng, i as u32));
    }
    m
}
/// Another model that shares terms with the first: new weights, a term gone,
/// a new one, one twice, two in the other order.
fn changed(rng: &mut Rng, m: &Model, round: u32) -> Model {
    let mut m = m.clone();
    m.bias = rng.unit() - 0.5;
    for t in &mut m.terms {
        if rng.below(2) == 0 {
            t.weight = rng.unit() - 0.5;
        }
    }
    if m.terms.len() > 3 {
        m.terms.remove(rng.below(m.terms.len()));
        let (a, b) = (rng.below(m.terms.len()), rng.below(m.terms.len()));
        m.terms.swap(a, b);
    }
    m.terms.push(random_term(rng, 100 + round));
    if round.is_multiple_of(2) {
        let mut twin = m.terms[0].clone();
        twin.weight = -0.0;
        m.terms.push(twin);
    }
    m
}
fn same(a: &Model, b: &Model) -> bool {
    a.bias.to_bits() == b.bias.to_bits()
        && a.terms.len() == b.terms.len()
        && a.terms.iter().zip(&b.terms).all(|(x, y)| {
            x.template == y.template && x.born == y.born && x.weight.to_bits() == y.weight.to_bits()
        })
}
/// Play random games and compare the three evaluators at every position, the
/// last one of each game included. Returns the positions compared.
fn compare(e: &Evaluator, run: &mut Run, model: &Model, rng: &mut Rng, games: usize) -> u64 {
    let game = e.game;
    let compiled = model.compile(&game);
    let mut n = 0;
    for _ in 0..games {
        let mut s = game.start();
        loop {
            let want = model.raw(&game, &s).to_bits();
            assert_eq!(compiled.raw(&s).to_bits(), want);
            assert_eq!(
                run.raw(e, &s).unwrap().to_bits(),
                want,
                "after {n} positions"
            );
            n += 1;
            if game.outcome(&s).is_some() {
                break;
            }
            let moves = game.moves(&s);
            s = game.play(&s, moves.m[rng.below(moves.n as usize)]);
        }
    }
    n
}

fn equal_on(game: Game, name: &str, rounds: u32, games: usize) {
    let d = dir(name);
    let file = d.join("eval.knot");
    let mut rng = Rng::new(11);
    let mut e = Evaluator::create(&file, &game).unwrap();
    let mut installed = vec![Model::default()];
    let mut model = random_model(&mut rng, 12);
    // One session that follows every install, and a new one for each.
    let mut long = Run::tracing(&e, e.tip).unwrap();
    let mut positions = compare(&e, &mut long, &Model::default(), &mut rng, 2);
    for round in 0..rounds {
        let tip = e.install(&model, &format!("round {round}")).unwrap();
        assert_eq!(tip, e.tip);
        assert!(same(&e.model(tip).unwrap(), &model));
        let mut run = Run::new(&e, tip).unwrap();
        positions += compare(&e, &mut run, &model, &mut rng, games);
        long.revise(&e, tip).unwrap();
        positions += compare(&e, &mut long, &model, &mut rng, 3);
        installed.push(model.clone());
        model = changed(&mut rng, &model, round);
    }
    let history = e.history().unwrap();
    assert_eq!(history.len(), installed.len());
    drop(e);
    // From the file alone.
    let e = Evaluator::open(&file).unwrap();
    assert_eq!(e.game, game);
    assert_eq!(e.history().unwrap(), history);
    assert_eq!(history[0].why, format!("created for {}", game.name));
    for (i, r) in history.iter().enumerate() {
        assert!(
            same(&e.model(r.commit).unwrap(), &installed[i]),
            "commit {i}"
        );
        if i > 0 {
            assert_eq!(r.why, format!("round {}", i - 1));
        }
    }
    assert_eq!(e.tip, history.last().unwrap().commit);
    let mut run = Run::new(&e, e.tip).unwrap();
    positions += compare(&e, &mut run, installed.last().unwrap(), &mut rng, 5);
    println!(
        "{}: {positions} positions equal bit for bit over {} commits",
        game.name,
        history.len()
    );
    let _ = std::fs::remove_dir_all(&d);
}
#[test]
fn the_graph_gives_the_bits_of_the_definition_on_tic_tac_toe() {
    equal_on(TTT, "ttt", 8, 25);
}
#[test]
fn the_graph_gives_the_bits_of_the_definition_on_connect_four() {
    equal_on(C4, "c4", 5, 12);
}

#[test]
fn a_trial_is_not_published() {
    let d = dir("trial");
    let file = d.join("eval.knot");
    let mut rng = Rng::new(5);
    let mut e = Evaluator::create(&file, &C4).unwrap();
    let a = random_model(&mut rng, 8);
    let b = changed(&mut rng, &a, 1);
    let tip = e.install(&a, "a").unwrap();
    let mut run = Run::new(&e, tip).unwrap();
    compare(&e, &mut run, &a, &mut rng, 2);
    let trial = e.trial(&b).unwrap();
    assert_eq!(e.tip, tip);
    assert_ne!(trial, tip);
    assert!(same(&e.model(trial).unwrap(), &b));
    assert!(same(&e.model(tip).unwrap(), &a));
    // The same session on the trial, and back.
    run.revise(&e, trial).unwrap();
    compare(&e, &mut run, &b, &mut rng, 2);
    run.revise(&e, tip).unwrap();
    compare(&e, &mut run, &a, &mut rng, 2);
    // A session of its own on the trial.
    let mut other = Run::new(&e, trial).unwrap();
    compare(&e, &mut other, &b, &mut rng, 2);
    // A second trial and an install after a trial both start at the tip.
    let c = changed(&mut rng, &b, 2);
    let second = e.trial(&c).unwrap();
    assert!(same(&e.model(second).unwrap(), &c));
    let next = e.install(&c, "c").unwrap();
    let mut third = Run::new(&e, next).unwrap();
    compare(&e, &mut third, &c, &mut rng, 2);
    assert_eq!(e.history().unwrap().len(), 3);
    drop(e);
    let e = Evaluator::open(&file).unwrap();
    let history = e.history().unwrap();
    assert_eq!(
        history.iter().map(|r| r.why.as_str()).collect::<Vec<_>>(),
        ["created for connect-four", "a", "c"]
    );
    assert!(history
        .iter()
        .all(|r| r.commit != trial && r.commit != second));
    // The trial was only in memory.
    assert!(e.graph(trial).is_err());
    let _ = std::fs::remove_dir_all(&d);
}

#[test]
fn a_term_is_removed_and_restored() {
    for game in [TTT, C4] {
        let d = dir(&format!("ablate-{}", game.name));
        let file = d.join("eval.knot");
        let mut rng = Rng::new(9);
        let mut e = Evaluator::create(&file, &game).unwrap();
        let full = random_model(&mut rng, 10);
        let tip = e.install(&full, "full").unwrap();
        let state = e.graph(tip).unwrap().state();
        let mut run = Run::new(&e, tip).unwrap();
        compare(&e, &mut run, &full, &mut rng, 3);
        let mut less = full.clone();
        less.terms.remove(4);
        assert!(same(&e.without(4).unwrap(), &less));
        let ablated = e.ablate(4).unwrap();
        assert!(same(&e.model(ablated).unwrap(), &less));
        run.revise(&e, ablated).unwrap();
        compare(&e, &mut run, &less, &mut rng, 3);
        // Taken back: the very graph of before, as a new commit.
        let back = e.revert(ablated, "restore term 4").unwrap();
        assert!(same(&e.model(back).unwrap(), &full));
        assert_eq!(e.graph(back).unwrap().state(), state);
        run.revise(&e, back).unwrap();
        compare(&e, &mut run, &full, &mut rng, 3);
        // The other way: remove another term and install the full model again.
        let ablated = e.ablate(0).unwrap();
        assert_eq!(e.model(ablated).unwrap().terms.len(), 9);
        let again = e.install(&full, "restore term 0").unwrap();
        assert!(same(&e.model(again).unwrap(), &full));
        run.revise(&e, again).unwrap();
        compare(&e, &mut run, &full, &mut rng, 3);
        assert!(e.without(10).is_err());
        drop(run);
        drop(e);
        let e = Evaluator::open(&file).unwrap();
        let history = e.history().unwrap();
        assert_eq!(history.len(), 6);
        assert!(history[2].why.starts_with("ablate term 4: "));
        assert_eq!(history[3].why, "restore term 4");
        assert!(history[4].why.starts_with("ablate term 0: "));
        assert_eq!(history[5].why, "restore term 0");
        assert!(same(&e.model(history[2].commit).unwrap(), &less));
        assert!(same(&e.model(e.tip).unwrap(), &full));
        // An install after a reopening and a revert still gets numbers of its own.
        let mut e = e;
        let more = changed(&mut rng, &full, 1);
        let tip = e.install(&more, "more").unwrap();
        let mut run = Run::new(&e, tip).unwrap();
        compare(&e, &mut run, &more, &mut rng, 3);
        let _ = std::fs::remove_dir_all(&d);
    }
}

fn odd(rng: &mut Rng) -> f64 {
    match rng.below(12) {
        0 => -0.0,
        1 => f64::MIN_POSITIVE / 8.0,
        2 => f64::NAN,
        3 => f64::NEG_INFINITY,
        4 => f64::from_bits(rng.draw() >> 2),
        _ => (rng.unit() - 0.5) * 1000.0,
    }
}
fn bits(d: &SearchDump) -> Vec<u64> {
    let mut out = vec![d.rng, d.sims, d.root.0, d.root.1, d.nodes.len() as u64];
    out.extend(d.game.bytes().map(u64::from));
    for n in &d.nodes {
        out.extend([n.mine, n.theirs, n.path, n.n as u64, n.edges.len() as u64]);
        for e in &n.edges {
            out.extend([
                e.mv as u64,
                e.n as u64,
                e.w.to_bits(),
                e.prior.to_bits(),
                e.q0.to_bits(),
            ]);
        }
    }
    out
}
/// Positions of a game in the order of a search from the start, each once.
fn synthetic(game: &Game, most: usize, rng: &mut Rng, tree: bool) -> SearchDump {
    let mut states: Vec<State> = vec![game.start()];
    let mut seen: std::collections::HashSet<State> = states.iter().copied().collect();
    let mut at = 0;
    while at < states.len() && states.len() < most {
        let s = states[at];
        at += 1;
        if game.outcome(&s).is_some() {
            continue;
        }
        for &m in game.moves(&s).as_slice() {
            let c = game.play(&s, m);
            if states.len() < most && (tree || seen.insert(c)) {
                states.push(c);
            }
        }
    }
    let mut dump = SearchDump {
        game: game.name.into(),
        rng: rng.draw() | 1 << 63,
        sims: rng.draw(),
        root: (0, 0),
        nodes: vec![],
    };
    for s in &states {
        let mut node = DumpNode {
            mine: s.mine,
            theirs: s.theirs,
            path: if tree { rng.draw() | 1 } else { 0 },
            n: rng.draw() as u32,
            edges: vec![],
        };
        if game.outcome(s).is_none() {
            for &m in game.moves(s).as_slice() {
                // Some moves were never tried.
                if rng.below(5) > 0 {
                    node.edges.push(DumpEdge {
                        mv: m,
                        n: rng.draw() as u32,
                        w: odd(rng),
                        prior: odd(rng),
                        q0: odd(rng),
                    });
                }
            }
        }
        dump.nodes.push(node);
    }
    dump
}
#[test]
fn a_search_is_a_graph_and_comes_back_exactly() {
    let d = dir("search");
    let file = d.join("search.knot");
    let mut rng = Rng::new(3);
    let shared = synthetic(&C4, 5000, &mut rng, false);
    let tree = synthetic(&C4, 3000, &mut rng, true);
    let small = synthetic(&TTT, 700, &mut rng, false);
    assert_eq!(
        (shared.nodes.len(), tree.nodes.len(), small.nodes.len()),
        (5000, 3000, 700)
    );
    save_search(&file, "shared", &shared).unwrap();
    save_search(&file, "tree", &tree).unwrap();
    for (name, dump) in [("shared", &shared), ("tree", &tree)] {
        let back = load_search(&file, name).unwrap();
        assert_eq!(bits(&back), bits(dump), "{name}");
    }
    // Moves lead to the occurrence of the position after them.
    {
        let repository = Repository::open(&file, Durability::System).unwrap();
        let store = repository.load(Verify::Now).unwrap();
        let g = Graph::open(&store, repository.head("shared").unwrap().unwrap()).unwrap();
        let (mut to_position, mut to_search) = (0, 0);
        for (i, n) in shared.nodes.iter().enumerate() {
            let row = g.row(NODES + i as u64).unwrap();
            assert_eq!(row.uses().len(), n.edges.len());
            for (u, e) in row.uses().iter().zip(&n.edges) {
                let child = C4.play(
                    &State {
                        mine: n.mine,
                        theirs: n.theirs,
                    },
                    e.mv,
                );
                let place = shared
                    .nodes
                    .iter()
                    .position(|c| (c.mine, c.theirs) == (child.mine, child.theirs));
                match place.filter(|_| i < 300) {
                    Some(j) => assert_eq!(u.target, NODES + j as u64),
                    None if i < 300 => assert_eq!(u.target, SEARCH),
                    None => {}
                }
                if u.target == SEARCH {
                    to_search += 1;
                } else {
                    to_position += 1;
                }
            }
        }
        assert!(
            to_position > 4000 && to_search > 0,
            "{to_position} {to_search}"
        );
        let g = Graph::open(&store, repository.head("tree").unwrap().unwrap()).unwrap();
        assert!(g
            .row(NODES)
            .unwrap()
            .uses()
            .iter()
            .all(|u| u.target == SEARCH));
        println!("search: 5000 positions, {to_position} moves to stored positions, {to_search} to others");
    }
    // Saving again writes only what differs, and the graph is the one that
    // giving everything makes.
    {
        let cfg = Config::new(1500);
        let mut search = Search::new(C4, C4.start(), Leaf::Rollout, cfg, Rng::new(4));
        let path = d.join("again.knot");
        let sizes: Vec<u64> = (0..3)
            .map(|k| {
                if k < 2 {
                    (0..1500).for_each(|_| search.simulate());
                }
                let dump = search.dump();
                save_search(&path, "main", &dump).unwrap();
                assert_eq!(bits(&load_search(&path, "main").unwrap()), bits(&dump));
                let repository = Repository::open(&path, Durability::System).unwrap();
                let store = repository.load(Verify::Now).unwrap();
                let saved = Graph::open(&store, repository.head("main").unwrap().unwrap())
                    .unwrap()
                    .state();
                let mut fresh = Store::new();
                let all = commit(&fresh, &[], &search_edits(&dump, 0).unwrap())
                    .unwrap()
                    .admit(&mut fresh)
                    .unwrap();
                assert!(
                    saved == Graph::open(&fresh, all).unwrap().state(),
                    "another graph than from nothing"
                );
                std::fs::metadata(&path).unwrap().len()
            })
            .collect();
        // The third save changes nothing, so it must cost next to nothing.
        assert!(
            (sizes[2] - sizes[1]) * 10 < sizes[1] - sizes[0],
            "{sizes:?}"
        );
        let mut back =
            Search::restore(C4, Leaf::Rollout, cfg, &load_search(&path, "main").unwrap());
        (0..500).for_each(|_| back.simulate());
        (0..500).for_each(|_| search.simulate());
        assert_eq!(back.dump(), search.dump());
    }
    // A later, smaller search under the same name replaces the first.
    save_search(&file, "shared", &small).unwrap();
    assert_eq!(bits(&load_search(&file, "shared").unwrap()), bits(&small));
    assert_eq!(bits(&load_search(&file, "tree").unwrap()), bits(&tree));
    assert!(load_search(&file, "none").is_err());
    let _ = std::fs::remove_dir_all(&d);
}
