//! A fixed rollout teacher, nested training sets and ordinary Zero revisions.
use super::*;
const DIR: &str = "search-study/iv/results";
pub(super) fn put(name: &str, data: String) {
    let p = format!("{DIR}/{name}");
    if let Ok(old) = fs::read_to_string(&p) {
        assert_eq!(old, data)
    } else {
        fs::write(p, data).unwrap()
    }
}
pub fn train(seed: u64) {
    fs::create_dir_all(format!("{DIR}/{seed}")).unwrap();
    let cfg = Play {
        games: 384,
        sims: 1024,
        warm: 12,
        wander: 0.05,
        threads: 1,
        prove: false,
        noise: None,
    };
    let raw = selfplay::self_play(
        &ENV,
        Side {
            kind: arena::Kind::Rollout,
            model: None,
            policy: None,
        },
        Past::NONE,
        &[],
        &cfg,
        seed,
        0,
    );
    let mut blocks: [Vec<teach::Lesson>; 5] = Default::default();
    let mut seen = String::new();
    for r in raw {
        if ENV.ply(&r.s) == 16 {
            seen += &format!("{} {}\n", r.s.mine, r.s.theirs)
        }
        let n = ENV.moves(&r.s).n as usize;
        if n < 2 {
            continue;
        }
        let total: u32 = r.visits.iter().sum();
        assert_eq!(total, cfg.sims - 1);
        blocks[r.game as usize / 80].push(teach::Lesson {
            s: r.s,
            share: r.visits[..n]
                .iter()
                .map(|&v| v as f64 / total as f64)
                .collect(),
        });
    }
    put(&format!("{seed}/roots.txt"), seen);
    let valid = std::mem::take(&mut blocks[4]);
    let mut lessons = vec![];
    let mut parent = Policy::default();
    let cfg = teach::Cfg::new(1);
    let mut report = String::from("generation,arm,train,validation,terms,kl,bytes\n");
    for (j, block) in blocks.into_iter().take(4).enumerate() {
        lessons.extend(block);
        let g = (j + 1) as u32;
        let mut children = vec![parent.clone()];
        for k in 1..=3 {
            let (p, _) = teach::revise(
                &ENV,
                &parent,
                &lessons,
                &valid,
                &cfg,
                g,
                seed * 10000 + g as u64 * 100 + k * 20,
            );
            children.push(p);
        }
        for (i, p) in children.iter().enumerate() {
            let txt = p.to_text();
            let kl = teach::judge(&ENV, p, &valid, 1).0;
            report += &format!(
                "{g},{i},{},{},{},{kl},{}\n",
                lessons.len(),
                valid.len(),
                p.terms.len(),
                txt.len()
            );
            put(&format!("{seed}/{g}-{i}.policy"), txt);
        }
        parent = children.remove(1);
        println!("trained {seed} {g}");
    }
    put(&format!("{seed}/trace.csv"), report);
}
