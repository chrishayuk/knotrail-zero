use super::*;

/// The property that the original shortcut lacked, on a real history with a
/// carry bonus: equal moves leave equal controllers, whoever led before.
#[test]
fn a_shortcut_with_the_right_move_leaves_the_right_controller() {
    let q = Quick::new(102, 0., 0.);
    assert_ne!(q.rule().carry, 0.);
    let (mut right, mut kept, mut lost) = (0, 0, 0);
    for x in starts(&C4, Kind::Random, &[], 400, 1905001) {
        for last in 0..=NONE {
            let want = q.rule().reference(&q.a.bank, x, last);
            let (m, k, short) = q.exit(x, last, 0.);
            assert!(short);
            if m == want.0 {
                right += 1;
                assert_eq!(k, want.1);
                kept += usize::from(k == last);
                lost += usize::from(q.old(x) != want.1);
            }
        }
    }
    // The old rule, always handing over to `old`, fails on these same boards.
    assert!(
        right > 1000 && kept > 500 && lost > 500,
        "{right} {kept} {lost}"
    );
}
#[test]
fn without_a_shortcut_every_method_is_the_full_selector() {
    let q = Quick::new(1, f64::INFINITY, f64::INFINITY);
    for x in starts(&C4, Kind::Random, &[], 200, 1905002) {
        // One legal move has an infinite gap and needs no selector.
        if C4.moves(&x).as_slice().len() == 1 {
            continue;
        }
        for last in 0..=NONE {
            let (m, k) = q.rule().reference(&q.a.bank, x, last);
            assert_eq!(q.exit(x, last, q.exit), (m, k, false));
            assert_eq!(q.first(x, last, q.first), (m, k, false));
        }
    }
}
/// All six histories, all controllers. The scores decide ties, so equal
/// answers on this many boards need equal sums.
#[test]
fn one_pass_over_the_templates_gives_the_same_decision() {
    for seed in ALL {
        let q = Quick::new(seed, 0., 0.);
        for x in starts(&C4, Kind::Random, &[], 1000, 1905004) {
            let old = q.old(x);
            for last in 0..=NONE {
                let want = q.rule().reference(&q.a.bank, x, last);
                assert_eq!(q.full(x, old, last), want);
                assert_eq!(q.rule().act(&q.a.bank, x, last), want);
            }
        }
    }
}
/// Why a wrong controller is harmless in a history without the bonus.
#[test]
fn the_controller_matters_only_with_a_carry_bonus() {
    let q = Quick::new(101, 0., 0.);
    assert_eq!(q.rule().carry, 0.);
    for x in starts(&C4, Kind::Random, &[], 200, 1905003) {
        let m = q.rule().reference(&q.a.bank, x, NONE).0;
        assert!((0..NONE).all(|k| q.rule().reference(&q.a.bank, x, k).0 == m));
    }
    let q = Quick::new(102, 0., 0.);
    assert!(!q.unsafe_((3, 1), (3, 1)) && q.unsafe_((3, 1), (3, 0)) && q.unsafe_((2, 1), (3, 1)));
}
#[test]
fn the_bound_must_meet_the_limit_and_ties_stay_together() {
    assert!(upper(0, 200) > LIMIT && upper(0, 300) < LIMIT);
    assert!(upper(10, 1000) > LIMIT);
    let mut rows = vec![(4., false); 300];
    rows.extend([(2., false), (2., true), (2., true), (2., true)]);
    assert_eq!(widest(&mut rows), (4., 300, 0));
    assert_eq!(widest(&mut [(1., false); 100]).1, 0);
}
