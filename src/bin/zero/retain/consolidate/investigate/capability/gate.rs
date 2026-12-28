use super::*;
use std::sync::Arc;

pub(super) fn route(early: &Policy, late: &Policy, k: u32) -> Player {
    if k == 0 {
        return direct(late);
    }
    if k > 42 {
        return direct(early);
    }
    Player::Phase {
        switch: k,
        early: Arc::new(early.compile(&C4)),
        late: Arc::new(late.compile(&C4)),
    }
}
fn panel(d: &Dirs, seed: u64, reference: &Player) -> Vec<Anchor> {
    let path = pairs(d, seed);
    let mut skip = HashSet::new();
    for row in fs::read_to_string(format!("{}/sets-{seed}.txt", d.out))
        .unwrap()
        .lines()
        .skip(1)
    {
        let x: Vec<_> = row.split_whitespace().collect();
        for j in [3, 6] {
            skip.insert(canonical(State {
                mine: x[j].parse().unwrap(),
                theirs: x[j + 1].parse().unwrap(),
            }));
        }
    }
    let original = anchors(&source(d, seed), seed);
    let bank = bank_for(&path, reference);
    for a in original.iter().chain(&bank).filter(|a| a.slot < 2) {
        skip.insert(canonical(a.root));
    }
    let rows: Vec<_> = bank
        .iter()
        .chain(&original)
        .filter(|a| a.slot == 2 && skip.insert(canonical(a.root)))
        .map(|a| Anchor {
            old: check(reference, a.root).0 == 'W',
            ..*a
        })
        .collect();
    assert!(rows.iter().any(|a| a.old));
    rows
}
struct Candidate {
    label: &'static str,
    k: u32,
    model: Policy,
    kept: usize,
    added: usize,
    size: usize,
    points: u32,
}
impl Candidate {
    fn key(&self) -> (u32, usize, usize, std::cmp::Reverse<usize>) {
        (
            self.points,
            self.added,
            self.kept,
            std::cmp::Reverse(self.size),
        )
    }
    fn evaluate(&mut self, p: &Policy, g: u32, pairs: usize) {
        let opponent = Player::rollout(64);
        let score = play_match(
            &C4,
            &route(&self.model, p, self.k),
            &opponent,
            pairs,
            6,
            1301000 + u64::from(g) * 10 + u64::from(pairs == 512),
            1,
        );
        self.points = score.wins * 2 + score.draws;
    }
}
pub(super) fn run(d: &Dirs, seed: u64) {
    let path = folder(d, seed);
    let external = pairs(d, seed);
    let reference = read(&path, 100, "reference");
    let panel = panel(d, seed, &direct(&reference.policy));
    let protected = panel.iter().filter(|a| a.old).count();
    let mut scores = log(
        d,
        &format!("screen-{seed}"),
        "step model switch reference kept added points_x2_of_512",
    );
    let mut log = log(
        d,
        &format!("publish-{seed}"),
        "step gate early switch protected kept added points_x2_of_2048 terms commit",
    );
    let mut books = ["single", "route"].map(|name| {
        let mut b = Evaluator::create(Path::new(&format!("{path}/{name}.knotrail")), &C4).unwrap();
        b.install_mind(&reference, "reference").unwrap();
        b
    });
    for g in (200..=500).step_by(100) {
        let mut candidates = vec![];
        for label in [
            "reference",
            "start",
            "sleep",
            "base",
            "flat",
            "joint",
            "grow",
        ] {
            let m = match label {
                "reference" => reference.clone(),
                "start" => read(&external, 0, "slow"),
                "sleep" => read(&external, g, "slow"),
                _ => read(&path, g, label),
            };
            let splits = if label == "reference" {
                vec![0]
            } else {
                (4..=40).step_by(4).chain([43]).collect()
            };
            for k in splits {
                let p = route(&m.policy, &reference.policy, k);
                let mut kept = 0;
                let mut added = 0;
                for a in &panel {
                    if check(&p, a.root).0 == 'W' {
                        if a.old {
                            kept += 1
                        } else {
                            added += 1
                        }
                    }
                }
                let size = m.policy.terms.len()
                    + if k > 0 && k <= 42 {
                        reference.policy.terms.len()
                    } else {
                        0
                    };
                let mut c = Candidate {
                    label,
                    k,
                    model: m.policy.clone(),
                    kept,
                    added,
                    size,
                    points: 0,
                };
                let ok = kept * 10 >= protected * 9;
                if ok {
                    c.evaluate(&reference.policy, g, 128)
                }
                writeln!(
                    scores,
                    "{g} {label} {k} {protected} {kept} {added} {}",
                    if ok { c.points as i32 } else { -1 }
                )
                .unwrap();
                if ok {
                    candidates.push(c)
                }
            }
        }
        candidates.sort_by_key(|x| std::cmp::Reverse(x.key()));
        for (gate, book) in ["single", "route"].into_iter().zip(&mut books) {
            let mut finalists: Vec<_> = candidates
                .iter_mut()
                .filter(|x| gate == "route" || matches!(x.k, 0 | 43))
                .take(4)
                .collect();
            for c in &mut finalists {
                c.evaluate(&reference.policy, g, 512)
            }
            let win = finalists.into_iter().max_by_key(|c| c.key()).unwrap();
            let m = Mind {
                model: Default::default(),
                policy: win.model.clone(),
            };
            private(book, &m);
            let id = book
                .install_mind(&m, &format!("{g} {gate} {} switch {}", win.label, win.k))
                .unwrap();
            assert_eq!(book.mind(id).unwrap(), m);
            save(&path, g, gate, &m);
            writeln!(
                log,
                "{g} {gate} {} {} {protected} {} {} {} {} {}",
                win.label,
                win.k,
                win.kept,
                win.added,
                win.points,
                win.size,
                hex(&id)
            )
            .unwrap();
        }
        log.flush().unwrap()
    }
}
pub(super) fn load(d: &Dirs, seed: u64, g: u32, gate: &str) -> Player {
    let path = folder(d, seed);
    let m = read(&path, g, gate);
    let reference = read(&path, 100, "reference");
    let text = fs::read_to_string(format!("{}/publish-{seed}.txt", d.out)).unwrap();
    let f: Vec<_> = text
        .lines()
        .skip(1)
        .map(|l| l.split_whitespace().collect::<Vec<_>>())
        .find(|x| x[0] == g.to_string() && x[1] == gate)
        .unwrap();
    route(&m.policy, &reference.policy, f[3].parse().unwrap())
}
