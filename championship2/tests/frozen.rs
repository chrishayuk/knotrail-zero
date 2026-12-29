use knotrail_zero::game::C4;
use zero_iii::{parse, Engine, Role};

#[test]
fn panel_replays_with_declared_budgets() {
    for role in [Role::Direct, Role::Guided, Role::Champion] {
        let mut e = Engine::new(role);
        let mut f = Engine::new(role);
        let mut y = 0;
        let mut baseline = Engine::new(Role::Direct);
        for line in include_str!("../../results/championship2/openings.txt").lines() {
            let s = parse(line).unwrap();
            let d = e.decide(s, 100, || false);
            assert!(C4.moves(&s).as_slice().contains(&d.action));
            assert!(d.scores[d.action as usize].is_finite());
            assert_eq!(f.decide(s, 100, || false).action, d.action);
            if role == Role::Direct {
                assert_eq!(d.sims, 0);
                assert!(d.moves.is_empty());
            } else {
                assert_eq!(d.moves.iter().map(|m| m.1).sum::<u32>(), 99);
                assert_eq!(d.sims, 100);
                let end = f.decide(s, 100, || true);
                assert_eq!(end.sims, 1);
                assert_eq!(end.action, baseline.decide(s, 0, || false).action);
            }
            y += 1;
        }
        assert_eq!(y, 512);
    }
}

#[test]
fn bad_or_terminal_inputs_are_refused() {
    for s in ["0101010", "01010103", "7", "-", "0000000", "x", "😅"] {
        assert!(parse(s).is_none());
    }
}
