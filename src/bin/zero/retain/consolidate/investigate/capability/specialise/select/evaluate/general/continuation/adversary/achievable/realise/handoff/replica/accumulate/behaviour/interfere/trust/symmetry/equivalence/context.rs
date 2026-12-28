use super::*;
mod exam;
mod memory;
mod source;
use knotrail_zero::{
    policy::{CompiledPolicy, Policy},
    teach::{self, Lesson},
};
fn previous() -> Dirs {
    Dirs {
        out: "results/equivalence".into(),
        work: "work/equivalence".into(),
    }
}
fn prepare(d: &Dirs, threads: usize) {
    let old = previous();
    let mut seen = blocked(&old);
    assert_eq!(seen.len(), 7_215_291);
    let xs = panels(&old, &mut seen, threads);
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/spent", d.work)).unwrap());
    for x in xs {
        writeln!(f, "{} {}", x.mine, x.theirs).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize, stage: &str) {
    match stage {
        "train" => {
            par::map(&ALL, threads, |_, &s| memory::train(d, s));
        }
        "diagnose" => {
            let xs = read_states(&format!("{}/spent", d.work));
            assert_eq!(xs.len(), 2400);
            par::map(&ALL, threads, |_, &s| source::diagnose(d, s, &xs));
        }
        "route" => {
            par::map(&ALL, threads, |_, &s| source::train(d, s));
        }
        "exclude" => exam::exclude(d),
        "play" => exam::play(d, threads),
        "exam" => exam::seal(d, threads),
        "progress" => {
            let xs = read_states(&format!("{}/spent", d.work));
            assert_eq!(xs.len(), 2400);
            par::map(&ALL, threads, |_, &s| exam::progress(d, s, &xs));
        }
        "prepare" => prepare(d, threads),
        _ => panic!("unknown context stage"),
    }
}
