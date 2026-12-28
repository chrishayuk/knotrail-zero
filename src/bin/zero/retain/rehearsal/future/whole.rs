//! Off-policy control. Reconstruct the exact Uniform self-play stream.
//! Both experimental students see the same games and the same live memory.
use super::*;
use knotrail_zero::arena::play_match;
const METHODS: [&str; 2] = ["Scattered", "Whole"];
struct Game {
    priority: u64,
    lessons: Vec<Lesson>,
}
#[derive(Default)]
struct Games(Vec<Game>);
impl Games {
    fn admit(&mut self, paths: Vec<Vec<Lesson>>, mut rng: Rng) {
        self.0.extend(paths.into_iter().map(|lessons| Game {
            priority: rng.draw(),
            lessons,
        }));
        self.0.sort_by_key(|g| g.priority);
        let mut left = CAP;
        self.0.retain(|g| {
            if left >= g.lessons.len() {
                left -= g.lessons.len();
                true
            } else {
                false
            }
        });
        assert!(left < 42);
    }
    fn draw(&self, key: u64) -> [Vec<Lesson>; 2] {
        let mut ids: Vec<_> = (0..self.0.len()).collect();
        shuffle(&mut ids, key);
        let flat: Vec<_> = ids.iter().flat_map(|&i| self.0[i].lessons.iter()).collect();
        // The random offset on a ring gives every position the same probability
        // of inclusion in both arms, including the two boundary games.
        let start = Rng::new(key ^ 1).below(flat.len());
        let mut linked: Vec<_> = (0..64)
            .map(|j| flat[(start + j) % flat.len()].clone())
            .collect();
        shuffle(&mut linked, key ^ 2);
        let mut positions: Vec<_> = (0..flat.len()).collect();
        shuffle(&mut positions, key ^ 3);
        let single = positions[..64].iter().map(|&j| flat[j].clone()).collect();
        [single, linked]
    }
}
fn lessons(path: Vec<Event>) -> Vec<Lesson> {
    path.into_iter().map(|e| e.l).collect()
}
fn train(dir: &ConfigDir, seed: u64) {
    let holder = source(seed, 15);
    let base = format!("stream-{seed}-Uniform");
    let book = Evaluator::open(Path::new(&format!("{}/{base}.knotrail", dir.work))).unwrap();
    let history = book.history().unwrap();
    let records = fs::read_to_string(format!("{}/{base}.txt", dir.out)).unwrap();
    let ids: Vec<_> = records
        .lines()
        .skip(1)
        .map(|r| r.split_whitespace().last().unwrap())
        .collect();
    let mut check = String::from("# mine theirs\n");
    let mut remember = |s: State| {
        check.push_str(&format!("{} {}\n", s.mine, s.theirs));
    };
    let mut memory = Games::default();
    let mut rng = Rng::of(seed, 982_100, 0);
    let cp = holder.compile(&C4);
    let mut init = vec![];
    let mut n = 0;
    while n < CAP {
        let path = game(&cp, rng.draw());
        for e in &path {
            remember(e.l.s)
        }
        n += path.len() / 4 * 4;
        init.push(lessons(path));
    }
    memory.admit(init, Rng::new(rng.draw()));
    let mut players = [holder.clone(), holder.clone()];
    let mut books = METHODS.map(|arm| dir.book(&format!("stream-{seed}-{arm}"), &holder));
    let mut f = assess::writer(
        &dir.out,
        &format!("history-{seed}"),
        "step entries games scattered_pin whole_pin",
    );
    for g in 1..=100 {
        let policy = if g == 1 {
            holder.clone()
        } else {
            let pin = history
                .iter()
                .find(|r| hex(&r.commit) == ids[g - 2])
                .unwrap()
                .commit;
            book.mind(pin).unwrap().policy
        };
        let cp = policy.compile(&C4);
        let mut rng = Rng::of(seed, 982_101, g as u64);
        let mut recent = vec![];
        let mut complete = vec![];
        while recent.len() < 256 {
            let (path, end) = episode(&cp, rng.draw(), 256 - recent.len());
            for e in &path {
                remember(e.l.s);
                recent.push(e.l.clone())
            }
            if end {
                complete.push(lessons(path))
            }
        }
        let mut other = Rng::of(seed, 982_102, g as u64);
        let draws = memory.draw(other.draw());
        let count: usize = memory.0.iter().map(|a| a.lessons.len()).sum();
        let games = memory.0.len();
        memory.admit(complete, Rng::new(other.draw()));
        let key = other.draw();
        for (j, past) in draws.into_iter().enumerate() {
            let mut data = recent.clone();
            data.extend(past);
            assert_eq!(data.len(), 320);
            fit(
                &C4,
                &mut players[j],
                &data,
                &Cfg {
                    passes: 2,
                    rate: 0.012,
                    ..Cfg::new(1)
                },
                key,
            );
            publish(&mut books[j], &players[j], g);
        }
        writeln!(
            f,
            "{g} {count} {games} {} {}",
            hex(&books[0].tip),
            hex(&books[1].tip)
        )
        .unwrap();
    }
    assert_eq!(
        check,
        fs::read_to_string(format!("{}/{base}.txt", dir.work)).unwrap()
    );
    for (arm, player) in METHODS.iter().zip(players) {
        fs::write(
            format!("{}/stream-{seed}-{arm}-100.policy", dir.out),
            player.to_text(),
        )
        .unwrap()
    }
}
pub fn whole(args: &[String]) {
    let dir = ConfigDir::new(args);
    par::map(&[1, 2, 3], dir.threads, |_, &seed| train(&dir, seed));
    let mut cases = vec![];
    for seed in 1..=3 {
        for arm in METHODS {
            let path = format!("{}/stream-{seed}-{arm}", dir.work);
            let e = Evaluator::open(Path::new(&format!("{path}.knotrail"))).unwrap();
            let p = e.mind(e.tip).unwrap().policy;
            assert_eq!(
                p.to_text(),
                fs::read_to_string(format!("{}/stream-{seed}-{arm}-100.policy", dir.out)).unwrap()
            );
            cases.push((seed, arm, direct(&p)));
        }
    }
    // Reuse the exact external assessment. Uniform roots were already excluded.
    let mut seen = test::seen(&dir);
    for seed in 1..=3 {
        test::adapt(&dir, seed, &[], &mut seen);
    }
    let (exam, tasks) = crate::retain::population::population(dir.threads, &mut seen, 982_104);
    let battery = assess::Battery { exam, tasks };
    let solved = battery.solutions(
        &cases.iter().map(|c| c.2.clone()).collect::<Vec<_>>(),
        dir.threads,
    );
    let ledger = fs::read_to_string(format!("{}/answers.txt", dir.out)).unwrap();
    let mut rows = assess::writer(&dir.out, "whole-answers", "level mine theirs bits");
    for (i, line) in ledger.lines().skip(1).enumerate() {
        let state = battery.state(i);
        let prefix = format!("{} {} {} ", battery.kind(i), state.mine, state.theirs);
        assert!(line.starts_with(&prefix));
        let bits: String = solved[i]
            .iter()
            .map(|&b| if b { '1' } else { '0' })
            .collect();
        writeln!(rows, "{prefix}{bits}").unwrap()
    }
    let mut log = assess::writer(
        &dir.out,
        "whole",
        "seed arm wins draws losses solved double force",
    );
    for (i, (seed, name, p)) in cases.iter().enumerate() {
        let sc = play_match(&C4, p, &Player::rollout(100), 2401, 4, 982_106, dir.threads);
        let count = |k| {
            solved
                .iter()
                .enumerate()
                .filter(|(j, row)| battery.kind(*j) == k && row[i])
                .count()
        };
        writeln!(
            log,
            "{seed} {name} {} {} {} {} {} {}",
            sc.wins,
            sc.draws,
            sc.losses,
            count(0),
            count(3),
            count(6)
        )
        .unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_students_draw_64_distinct_positions_from_the_same_store() {
        let mut bank = Games::default();
        let paths = (0..110)
            .map(|i| {
                (0..10)
                    .map(|j| Lesson {
                        s: State {
                            mine: 10 * i + j,
                            theirs: 0,
                        },
                        share: vec![1.],
                    })
                    .collect()
            })
            .collect();
        bank.admit(paths, Rng::new(100));
        assert_eq!(bank.0.len(), 102);
        for batch in bank.draw(119) {
            assert_eq!(batch.len(), 64);
            assert_eq!(batch.iter().map(|l| l.s).collect::<HashSet<_>>().len(), 64);
        }
    }
}
