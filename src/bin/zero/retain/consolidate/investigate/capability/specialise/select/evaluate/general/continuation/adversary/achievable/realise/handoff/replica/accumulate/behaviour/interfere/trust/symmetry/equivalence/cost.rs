//! Post-freeze implementation check using only the spent panels.
//! Time alternating orders over the same boards. Validate outside the timers.
use super::*;

fn fused(p: &Shared, x: State, k: usize) -> Options {
    let y = reflect(x);
    p.rank(x, k, false, None, Some((&diagnose::scores(p, y), x > y)))
}
pub(super) fn run(d: &Dirs) {
    let xs = read_states(&format!("{}/spent", d.work));
    assert_eq!(xs.len(), 2400);
    let mut out = log(d, "cost", "history comparisons calls unfused_us fused_us");
    for s in ALL {
        let p = bank(s);
        let mut total = 0;
        for &x in &xs {
            for y in [x, reflect(x)] {
                for k in 0..=NONE {
                    let a = shared(&p, y, k);
                    let b = fused(&p, y, k);
                    assert_eq!((a.key, a.actions, a.solos), (b.key, b.actions, b.solos));
                    total += 1
                }
            }
        }
        let mut times = [0.; 2];
        for pass in 0..6 {
            for j in 0..2 {
                let i = (pass + j) % 2;
                let t = cpu();
                for &x in &xs {
                    std::hint::black_box(if i == 0 {
                        shared(&p, x, pass)
                    } else {
                        fused(&p, x, pass)
                    });
                }
                times[i] += (cpu() - t) * 1e6;
            }
        }
        writeln!(
            out,
            "{s} {total} {} {:.3} {:.3}",
            xs.len() * 6,
            times[0],
            times[1]
        )
        .unwrap()
    }
}
