// First free opponent choice after each offered action, in the additional eight tapes.
fn partition(s: State, seed: u64, seat: usize, tape: u64, rng: &mut Rng) -> u8 {
    let mut replies = ENV.moves(&s).as_slice().to_vec();
    assert!(replies.len() > 1);
    replies.sort_by_key(|a| Rng::of(seed, 100 + seat as u64, *a as u64).draw());
    let half = if tape < 13 { 0 } else { 1 };
    let group: Vec<u8> = replies.into_iter().skip(half).step_by(2).collect();
    group[rng.below(group.len())]
}
