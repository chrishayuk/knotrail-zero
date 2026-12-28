//! Historical interventions on the direct move policy. Never publish to the
//! source repository. Every input is recoverable from its Knotrail revision.
use crate::args::arg;
use knotrail_zero::{cycle::lessons, game::C4};
use std::{
    fs,
    io::{BufWriter, Write},
};

pub fn data(args: &[String]) {
    let threads = arg(args, "threads", 8);
    let root = arg(args, "root", String::from("work/experiments"));
    for seed in [3, 1, 2] {
        let mut c = crate::study::pilot(&root, seed, threads);
        let dir = format!("work/retention/{seed}");
        fs::create_dir_all(&dir).unwrap();
        let mut revisions = BufWriter::new(fs::File::create(format!("{dir}/history.txt")).unwrap());
        for r in c.book.history().unwrap() {
            let Some(at) = c.book.progress(r.commit).unwrap() else {
                continue;
            };
            if at.part != c.setup.last_part() || at.generation > 15 {
                continue;
            }
            let p = c.book.mind(r.commit).unwrap().policy;
            writeln!(
                revisions,
                "{} {} {}",
                at.generation,
                knotrail_zero::knot::hex(&r.commit),
                p.terms.len()
            )
            .unwrap();
            fs::write(format!("{dir}/{}.policy", at.generation), p.to_text()).unwrap();
        }
        drop(revisions);
        for g in 0..15 {
            let samples = c.experience(g).unwrap();
            let mut file = BufWriter::new(fs::File::create(format!("{dir}/{g}.lessons")).unwrap());
            for hold in [false, true] {
                for l in lessons(&C4, samples, hold) {
                    write!(file, "{} {} {}", u8::from(hold), l.s.mine, l.s.theirs).unwrap();
                    for p in l.share {
                        write!(file, " {p}").unwrap();
                    }
                    writeln!(file).unwrap();
                }
            }
            println!("seed {seed} generation {g} {} samples", samples.len());
        }
    }
}
mod trace;
pub use trace::{games, trace};

use knotrail_zero::{arena::Player, policy::Policy};
use std::sync::Arc;

fn source(seed: u64, g: usize) -> Policy {
    let text = fs::read_to_string(format!("work/retention/{seed}/{g}.policy")).unwrap();
    Policy::from_text(&text).unwrap()
}
fn direct(p: &Policy) -> Player {
    Player::Direct(Arc::new(p.compile(&C4)))
}
const OUT: &str = "results/retention";
fn log(name: &str, header: &str) -> BufWriter<fs::File> {
    fs::create_dir_all(OUT).unwrap();
    let mut f = BufWriter::new(fs::File::create(format!("{OUT}/{name}.txt")).unwrap());
    writeln!(f, "# {header}").unwrap();
    f
}
mod population;
pub use population::long;
pub(crate) mod methods;
pub use methods::{fit_arms, repeat};
mod eval;
pub use eval::{confirm, evaluate};
pub mod consolidate;
pub mod rehearsal;
