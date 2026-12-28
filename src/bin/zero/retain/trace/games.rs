//! Match outcomes are stochastic observations, not correct-move labels.
//! Find the first worsening result relative to generation five, then replay
//! that game with just the first divergent move forced back.
use super::*;
use knotrail_zero::{arena::shuffled_openings, rng::Rng};
use std::collections::BTreeMap;

struct Played {
    points: u8,
    line: Line,
}
fn play(opening: &[u8], seed: u64, i: usize, p: &Player, change: Option<(State, u8)>) -> Played {
    let mut s = opening.iter().fold(C4.start(), |s, &m| C4.play(&s, m));
    let mut rng = Rng::of(seed, 2, i as u64);
    let mut me = i.is_multiple_of(2);
    let mut line = vec![];
    let other = Player::rollout(100);
    loop {
        if let Some(v) = C4.outcome(&s) {
            return Played {
                points: (1. + if me { v } else { -v }) as u8,
                line,
            };
        }
        let m = if me {
            let mv = match change {
                Some((board, m)) if board == s => m,
                _ => p.choose(&C4, &s, &mut rng),
            };
            line.push((s, mv));
            mv
        } else {
            other.choose(&C4, &s, &mut rng)
        };
        s = C4.play(&s, m);
        me = !me;
    }
}
fn divergence(left: &Played, right: &Played) -> (State, u8, u8) {
    let (&(s, a), &(t, b)) = left
        .line
        .iter()
        .zip(&right.line)
        .find(|(x, y)| x != y)
        .unwrap();
    assert_eq!(s, t);
    (s, a, b)
}
struct Game {
    points: Vec<u8>,
    loss: Option<(usize, State, u8, u8, u8)>,
}
pub fn games(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let all: Vec<_> = (5..=15).map(|g| source(3, g)).collect();
    let base = all.last().unwrap();
    let w: Vec<_> = all.iter().map(|p| weights(p, base.terms.len())).collect();
    let diff = changes(&all, &w);
    let indices: Vec<_> = (0..all.len())
        .filter(|&i| i == 0 || all[i] != all[i - 1])
        .collect();
    let players: Vec<_> = indices.iter().map(|&i| direct(&all[i])).collect();
    let mut outcomes = log(
        "game-changes",
        "match_seed generation wins draws losses worse_than_g5 better_than_g5",
    );
    let mut drops=log("game-losses","match_seed game opening half_points_at_distinct_policies first_drop state_id forced_old_move_half_points");
    let mut states=log("game-positions","state_id generation mine theirs old_move new_move changes_restoring_old_move largest_margin_shift_term shift");
    let mut seen = BTreeMap::new();
    for seed in 81001..=81005 {
        let lines = shuffled_openings(&C4, 4, seed);
        let ids: Vec<_> = (0..2 * lines.len()).collect();
        let records = par::map(&ids, threads, |i, _| {
            let opening = &lines[i / 2];
            let runs: Vec<_> = players
                .iter()
                .map(|p| play(opening, seed, i, p, None))
                .collect();
            let points: Vec<_> = runs.iter().map(|r| r.points).collect();
            let loss = if points.last().unwrap() < &points[0] {
                let k = points.iter().position(|&x| x < points[0]).unwrap();
                let (s, a, b) = divergence(&runs[k - 1], &runs[k]);
                let fixed = play(opening, seed, i, &players[k], Some((s, a)));
                Some((indices[k], s, a, b, fixed.points))
            } else {
                None
            };
            Game { points, loss }
        });
        for (k, &g) in indices.iter().enumerate() {
            let counts = [2, 1, 0].map(|x| {
                records
                    .iter()
                    .filter(|r| r.points[k] == x)
                    .count()
                    .to_string()
            });
            let down = records.iter().filter(|r| r.points[k] < r.points[0]).count();
            let up = records.iter().filter(|r| r.points[k] > r.points[0]).count();
            writeln!(
                outcomes,
                "{seed} {} {} {down} {up}",
                g + 5,
                counts.join(" ")
            )
            .unwrap();
        }
        for (i, r) in records.iter().enumerate() {
            let Some((g, s, a, b, forced)) = r.loss else {
                continue;
            };
            let next = seen.len();
            let id = *seen.entry((g, s)).or_insert_with(|| {
                let mut ctx = Context::default();
                assert_eq!(ctx.choose(s, base, &w[g - 1]), a);
                assert_eq!(ctx.choose(s, base, &w[g]), b);
                let mut repairs = vec![];
                let mut top = (0, 0.);
                for d in diff.iter().filter(|d| d.g == g) {
                    let name = d.i.map_or_else(|| d.name.clone(), |i| i.to_string());
                    if ctx.choose(s, base, &d.at) == a {
                        repairs.push(name)
                    }
                    if let Some(i) = d.i {
                        let on = |m| {
                            ctx.active[&s]
                                .iter()
                                .find(|x| x.0 == m)
                                .unwrap()
                                .1
                                .contains(&i) as i32
                        };
                        let shift = (on(b) - on(a)) as f64 * (w[g][i] - w[g - 1][i]);
                        if shift > top.1 {
                            top = (i, shift)
                        }
                    }
                }
                let repair = if repairs.is_empty() {
                    "-".into()
                } else {
                    repairs.join(",")
                };
                writeln!(
                    states,
                    "{next} {} {} {} {a} {b} {repair} {} {:.6}",
                    g + 5,
                    s.mine,
                    s.theirs,
                    top.0,
                    top.1
                )
                .unwrap();
                next
            });
            let digits = |xs: &[u8]| xs.iter().map(|x| char::from(b'0' + x)).collect::<String>();
            writeln!(
                drops,
                "{seed} {i} {} {} {} {id} {forced}",
                digits(&lines[i / 2]),
                digits(&r.points),
                g + 5
            )
            .unwrap();
        }
        outcomes.flush().unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use knotrail_zero::arena::play_match;
    #[test]
    fn individual_match_replay_agrees_with_the_arena() {
        let p = direct(&Policy::default());
        let lines = shuffled_openings(&C4, 4, 17);
        let m = play_match(&C4, &p, &Player::rollout(100), 12, 4, 17, 2);
        let mut counts = [0; 3];
        for i in 0..24 {
            counts[play(&lines[i / 2], 17, i, &p, None).points as usize] += 1
        }
        assert_eq!(counts, [m.losses, m.draws, m.wins]);
    }
}
