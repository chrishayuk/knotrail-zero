//! Measure the replayed graphs. The exam never participates in growth.
use crate::args::{arg, opening_of};
use crate::direct::{Tests, LIMIT};
use crate::regression::{changes, FIXED_SEED};
use crate::study::{file, output, ARMS, FIRST, LAST, PER_STEP};
use knotrail_zero::arena::{play_match, Player, Score};
use knotrail_zero::game::C4;
use knotrail_zero::tactics::{right_moves, Level};
use knotrail_zero::teach::compose::{recursive::Graph, Composition};
use std::fs;
use std::io::{BufWriter, Write};
use std::sync::Arc;

#[derive(Default, Copy, Clone)]
struct Effect {
    changed: usize,
    helped: usize,
    harmed: usize,
}
impl Effect {
    fn record(&mut self, full: u8, without: u8, right: impl Fn(u8) -> bool) {
        if full != without {
            self.changed += 1;
            self.helped += usize::from(right(full) && !right(without));
            self.harmed += usize::from(!right(full) && right(without));
        }
    }
}

/// Remove one computation at a time, propagating the absence to descendants.
/// Also cut the whole graph from each depth upwards to catch redundant terms.
fn ablate(name: &str, model: &Composition, graph: &Graph, tests: &Tests, log: &mut impl Write) {
    let n = model.base.terms.len();
    let depths = model.depths();
    let d = &depths[n..];
    let count = d.len();
    let max = *d.iter().max().unwrap();
    let mut fired = vec![0; count];
    let mut exam = vec![Effect::default(); count + max];
    let mut tactics = exam.clone();
    let mut score = |s, correct: &dyn Fn(u8) -> bool, rows: &mut [Effect]| {
        let mut board = graph.prepare(&C4, s);
        let full = graph.decide(&mut board, |_| false);
        for (i, m) in fired.iter_mut().enumerate() {
            *m += board.active(n + i) as usize;
        }
        for (r, effect) in rows.iter_mut().enumerate() {
            let without = graph.decide(&mut board, |i| {
                if r < count {
                    r == i
                } else {
                    d[i] > r - count
                }
            });
            effect.record(full, without, correct);
        }
    };
    for q in &tests.solved {
        score(&q.s, &|mv| q.is_kept_by(mv), &mut exam);
    }
    // The sixth test needs a full line of play. It is in the main scores.
    for t in tests.open.iter().filter(|t| t.level != Level::Force) {
        score(&t.s, &|mv| t.right.contains(&mv), &mut tactics);
    }
    for (i, (a, b)) in exam.iter().zip(&tactics).enumerate() {
        if i < count {
            let link = &model.links[i];
            let born = FIRST + 1 + (i / PER_STEP) as u32;
            let uses = model
                .links
                .iter()
                .filter(|l| l.here == n + i || l.elsewhere == n + i)
                .count();
            write!(
                log,
                "{name} node {} {born} {} {} {} {uses} {}",
                n + i,
                d[i],
                link.here,
                link.elsewhere,
                fired[i]
            )
            .unwrap();
        } else {
            write!(log, "{name} cut - - {} - - - -", i - count + 1).unwrap();
        }
        writeln!(
            log,
            " {} {} {} {} {} {}",
            a.changed, a.helped, a.harmed, b.changed, b.helped, b.harmed
        )
        .unwrap();
    }
}

fn load(out: &str, seed: u64, g: u32, arm: &str) -> Composition {
    let text = fs::read_to_string(file(out, seed, g, arm)).expect("run recursive-train first");
    Composition::from_text(&text).expect("saved graph")
}

/// Calibrate on separate random streams. Time is per thread. Neither match
/// scores nor exam answers choose the opponent budget.
fn matched(player: &Player, tests: &Tests) -> (u32, Score) {
    let mut budget = 6;
    for i in 0..3 {
        let s = play_match(
            &C4,
            player,
            &Player::rollout(budget),
            100,
            opening_of(&C4),
            72_000_000 + i,
            tests.threads,
        );
        let ratio = s.ms_per_move(0) / s.ms_per_move(1);
        budget = ((budget as f64 * ratio).round() as u32).clamp(1, 1000);
    }
    (
        budget,
        play_match(
            &C4,
            player,
            &Player::rollout(budget),
            tests.pairs,
            opening_of(&C4),
            FIXED_SEED,
            tests.threads,
        ),
    )
}

pub fn evaluate(args: &[String]) {
    let out = output(args);
    let to = arg(args, "effects", format!("{out}/effects.txt"));
    let mut log = BufWriter::new(fs::File::create(to).unwrap());
    writeln!(log,"# seed gen arm type index born depth here elsewhere users fired exam_changed helped harmed tactics_changed helped harmed").unwrap();
    let tests = Tests::suite(args);
    println!("# {} solved positions, {} open tasks, {} opening pairs. Gains and losses relative to the starting policy. Time in microseconds per move.",tests.solved.len(),tests.open.len(),tests.pairs);
    println!("# seed gen arm weights depth points30 points100 vs_flat kept win block double prevent prepare force tactical_gains tactical_losses double_gains double_losses cpu_budget points_cpu direct_us opponent_us");
    for seed in 1..=3 {
        let mut baseline = vec![];
        let mut prior = vec![vec![]; ARMS.len()];
        for g in FIRST..=LAST {
            let mut flat = None;
            for (index, &(arm, _)) in ARMS.iter().enumerate() {
                let arm = if g == FIRST { "start" } else { arm };
                let model = load(&out, seed, g, arm);
                let name = format!("{seed} {g} {arm}");
                let graph = Arc::new(model.compile(&C4));
                let player = Player::Graph(graph.clone());
                if !model.links.is_empty() {
                    let inputs: Vec<_> =
                        model.links.iter().map(|l| (l.here, l.elsewhere)).collect();
                    assert!(inputs.starts_with(&prior[index]));
                    prior[index] = inputs;
                    ablate(&name, &model, &graph, &tests, &mut log);
                }
                let kept = tests
                    .solved
                    .iter()
                    .filter(|q| {
                        let mv = graph.choose(&C4, &q.s);
                        assert_eq!(mv, model.choose(&C4, &q.s));
                        q.is_kept_by(mv)
                    })
                    .count();
                let right = right_moves(&C4, &player, &tests.open, LIMIT, tests.threads);
                if g == FIRST {
                    baseline = right.clone();
                }
                let (gain, loss) = changes(&baseline, &right);
                let level = |l: Level, r: &[bool]| {
                    tests
                        .open
                        .iter()
                        .zip(r)
                        .filter(|(t, _)| t.level == l)
                        .map(|(_, b)| *b)
                        .collect::<Vec<_>>()
                };
                let (dg, dl) = changes(
                    &level(Level::Double, &baseline),
                    &level(Level::Double, &right),
                );
                let counts =
                    Level::ALL.map(|l| level(l, &right).iter().filter(|&&b| b).count().to_string());
                let points = |other: &Player| {
                    play_match(
                        &C4,
                        &player,
                        other,
                        tests.pairs,
                        opening_of(&C4),
                        FIXED_SEED,
                        tests.threads,
                    )
                    .points()
                };
                let against = flat
                    .as_ref()
                    .map(|p| format!("{:.4}", points(p)))
                    .unwrap_or_else(|| "-".into());
                if index == 0 {
                    flat = Some(player.clone());
                }
                let (budget, time) = matched(&player, &tests);
                let depths = model.depths();
                println!("{name} {} {} {:.4} {:.4} {against} {kept} {} {gain} {loss} {dg} {dl} {budget} {:.4} {:.3} {:.3}",depths.len(),depths.iter().max().unwrap(),points(&Player::rollout(30)),points(&Player::rollout(100)),counts.join(" "),time.points(),time.ms_per_move(0)*1000.,time.ms_per_move(1)*1000.);
                if g == FIRST {
                    break;
                }
            }
        }
    }
    log.flush().unwrap();
}
