use std::io::{self, BufRead};
use zero_iii::{parse, Engine, Role};
fn cpu() -> f64 {
    let mut t = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    assert_eq!(
        unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut t) },
        0
    );
    1e6 * t.tv_sec as f64 + t.tv_nsec as f64 / 1e3
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let role = match args[1].as_str() {
        "direct" | "filter" => Role::Direct,
        "meter" | "guided" => Role::Guided,
        "champion" => Role::Champion,
        _ => panic!("unknown role"),
    };
    let sims = args.get(2).map_or(100, |s| s.parse::<u32>().unwrap());
    let mut engine = Engine::new(role);
    for row in io::stdin().lock().lines() {
        let row = row.unwrap();
        let (param, line) = row.split_once(' ').unwrap_or(("0", &row));
        let s = parse(line).expect("invalid or finished position");
        if args[1] == "meter" {
            let budget = param.parse::<f64>().unwrap();
            let start = cpu();
            let d = engine.decide(s, u32::MAX, || cpu() - start >= budget);
            println!("{} {} {}", d.action, d.sims, cpu() - start);
        } else if args[1] == "filter" {
            let z = engine.scores(&s, false);
            let mut a = 0;
            for i in 1..7 {
                if z[i] > z[a] {
                    a = i;
                }
            }
            println!("{a} 0");
        } else {
            let start = cpu();
            let d = engine.decide(s, sims, || false);
            println!("{} {}", d.action, cpu() - start);
        }
    }
}
