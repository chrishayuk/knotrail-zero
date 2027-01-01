// Expose root statistics without changing the frozen engine or its priors.
use std::io::{self, BufRead};
use zero_iii::{parse, Engine, Role};
fn main() {
    let mut engine = Engine::new(Role::Guided);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (n, s) = line.split_once(' ').unwrap();
        let d = engine.decide(parse(s).unwrap(), n.parse().unwrap(), || false);
        print!("{}", d.action);
        for (a, count, q) in d.moves {
            print!(" {a} {count} {q:.8}");
        }
        println!();
    }
}
