//! Evaluate only after every arm is frozen. No truth labels flow back
//! through the archive, the risk predictor or the private trial gate.
use super::*;
use crate::direct::LIMIT;
use knotrail_zero::{
    arena::play_match,
    exam::Question,
    tactics::{trace_force, Level, Task},
};
use std::collections::HashSet;
use std::io::{BufRead, BufReader};
pub(super) fn writer(out: &str, name: &str, header: &str) -> BufWriter<fs::File> {
    let mut f = BufWriter::new(fs::File::create(format!("{out}/{name}.txt")).unwrap());
    writeln!(f, "# {header}").unwrap();
    f
}
pub(super) fn roots(seen: &mut HashSet<State>, path: &str, skip: usize) -> usize {
    let mut n = 0;
    for row in BufReader::new(fs::File::open(path).unwrap()).lines() {
        let line = row.unwrap();
        let mut it = line.split_whitespace().skip(skip);
        seen.insert(canonical(State {
            mine: it.next().unwrap().parse().unwrap(),
            theirs: it.next().unwrap().parse().unwrap(),
        }));
        n += 1;
    }
    n
}
fn disjoint(work: &str, threads: usize) -> (Vec<Question>, Vec<Task>) {
    let mut seen = HashSet::new();
    for seed in 1..=3 {
        for arm in Arm::ALL {
            let path = format!("{work}/{seed}-{arm:?}/roots");
            assert_eq!(roots(&mut seen, &path, 0), STEPS * (TRAIN + HOLD));
        }
        for g in 0..15 {
            roots(&mut seen, &format!("work/retention/{seed}/{g}.lessons"), 1);
        }
    }
    for line in fs::read_to_string("results/retention/answers.txt")
        .unwrap()
        .lines()
        .skip(1)
    {
        let mut it = line.split_whitespace().skip(4);
        seen.insert(canonical(State {
            mine: it.next().unwrap().parse().unwrap(),
            theirs: it.next().unwrap().parse().unwrap(),
        }));
    }
    println!("excluded {} unique roots up to reflection", seen.len());
    super::super::population::population(threads, &mut seen, 514_832)
}
pub(crate) struct Battery {
    pub exam: Vec<Question>,
    pub tasks: Vec<Task>,
}
impl Battery {
    pub fn load(work: &str, threads: usize) -> Self {
        let (exam, tasks) = disjoint(work, threads);
        Self { exam, tasks }
    }
    pub fn solutions(&self, players: &[Player], threads: usize) -> Vec<Vec<bool>> {
        let mut result: Vec<_> = self
            .exam
            .iter()
            .map(|q| {
                players
                    .iter()
                    .map(|p| q.is_kept_by(p.choose(&C4, &q.s, &mut Rng::new(0))))
                    .collect()
            })
            .collect();
        let tasks = par::map(&self.tasks, threads, |i, t| {
            let mut paths: Vec<(Vec<(State, u8)>, bool)> = vec![];
            players
                .iter()
                .map(|p| {
                    let choose = |s: &State| p.choose(&C4, s, &mut Rng::new(0));
                    if t.level != Level::Force {
                        return t.right.contains(&choose(&t.s));
                    }
                    for (line, answer) in &paths {
                        if line.iter().all(|(s, m)| choose(s) == *m) {
                            return *answer;
                        }
                    }
                    let mut line = vec![];
                    let win = [LIMIT, 32 * LIMIT]
                        .into_iter()
                        .find_map(|budget| {
                            line.clear();
                            trace_force(&C4, &t.s, budget, i, |s| {
                                let m = choose(s);
                                line.push((*s, m));
                                m
                            })
                        })
                        .expect("unresolved defence");
                    paths.push((line, win));
                    win
                })
                .collect::<Vec<_>>()
        });
        result.extend(tasks);
        result
    }
    pub fn kind(&self, i: usize) -> usize {
        if i < self.exam.len() {
            0
        } else {
            1 + self.tasks[i - self.exam.len()].level as usize
        }
    }
    pub fn state(&self, i: usize) -> State {
        if i < self.exam.len() {
            self.exam[i].s
        } else {
            self.tasks[i - self.exam.len()].s
        }
    }
}
pub fn evaluate(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let work = arg(args, "work", WORK.to_string());
    let out = arg(args, "out", RESULT.to_string());
    let mut cases = vec![];
    for seed in 1..=3 {
        let p = source(seed, 15);
        let base = cases.len();
        cases.push((seed, "Start".to_string(), 0, direct(&p), base));
        for arm in Arm::ALL {
            let name = format!("{seed}-{arm:?}");
            let book =
                Evaluator::open(&Path::new(&work).join(&name).join("history.knotrail")).unwrap();
            let log = fs::read_to_string(format!("{out}/{name}.txt")).unwrap();
            let rows: Vec<_> = log.lines().filter(|r| !r.starts_with('#')).collect();
            assert_eq!(rows.len(), STEPS);
            let revisions = book.history().unwrap();
            for g in (20..=STEPS).step_by(20) {
                let pin = rows[g - 1].split_whitespace().last().unwrap();
                let id = revisions
                    .iter()
                    .find(|r| hex(&r.commit) == pin)
                    .unwrap()
                    .commit;
                let q = book.mind(id).unwrap().policy;
                assert_eq!(
                    q.to_text(),
                    fs::read_to_string(format!("{out}/{name}-{g}.policy")).unwrap()
                );
                assert_eq!(q.terms.len(), p.terms.len());
                for (a, b) in q.terms.iter().zip(&p.terms) {
                    assert_eq!((&a.template, a.born), (&b.template, b.born));
                }
                cases.push((seed, format!("{arm:?}"), g, direct(&q), base));
            }
        }
    }
    let battery = Battery::load(&work, threads);
    measure(&out, threads, battery, &cases, 583_211);
}
pub(super) type Case = (u64, String, usize, Player, usize);
pub(super) fn measure(out: &str, threads: usize, battery: Battery, cases: &[Case], stream: u64) {
    let players: Vec<_> = cases.iter().map(|c| c.3.clone()).collect();
    let solved = battery.solutions(&players, threads);
    let mut ledger = writer(
        out,
        "answers",
        "level mine theirs successes_in_order_of_scores_file",
    );
    for (i, row) in solved.iter().enumerate() {
        let s = battery.state(i);
        let bits: String = row.iter().map(|&x| if x { '1' } else { '0' }).collect();
        writeln!(ledger, "{} {} {} {bits}", battery.kind(i), s.mine, s.theirs).unwrap();
    }
    drop(ledger);
    let mut f=writer(out,"scores","seed arm step points wins draws losses cpu_us exam win block double prevent prepare force gained lost");
    for (j, (seed, arm, g, p, base)) in cases.iter().enumerate() {
        let score = play_match(&C4, p, &Player::rollout(100), 2401, 4, stream, threads);
        let mut counts = [0; 7];
        let (mut up, mut down) = (0, 0);
        for (i, row) in solved.iter().enumerate() {
            counts[battery.kind(i)] += usize::from(row[j]);
            up += usize::from(!row[*base] && row[j]);
            down += usize::from(row[*base] && !row[j]);
        }
        writeln!(
            f,
            "{seed} {arm} {g} {:.7} {} {} {} {:.3} {} {up} {down}",
            score.points(),
            score.wins,
            score.draws,
            score.losses,
            score.ms_per_move(0) * 1000.,
            counts.map(|x| x.to_string()).join(" ")
        )
        .unwrap();
        f.flush().unwrap();
    }
}
