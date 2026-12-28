//! Continue with five frozen policies. The training process never reads
//! either the examination cache or its outcome table.
use super::*;
fn previous() -> Dirs {
    Dirs {
        work: "work/generalise".into(),
        out: "results/generalise".into(),
    }
}
fn archive(d: &Dirs, threads: usize) {
    let mut cache = panels::archive(&previous(), threads, 1);
    let key = fs::read_to_string("results/generalise/stream.txt")
        .unwrap()
        .trim()
        .parse()
        .unwrap();
    let final_panel = draw(&mut cache.used, key, threads);
    cache.panels.push(("sealed", final_panel));
    for (name, roots) in cache.panels.into_iter().skip(2) {
        let mut f = BufWriter::new(fs::File::create(format!("{}/{name}", d.work)).unwrap());
        for x in roots {
            writeln!(f, "{} {}", x.mine, x.theirs).unwrap()
        }
    }
    let mut excluded: Vec<_> = cache.used.into_iter().collect();
    excluded.sort_unstable();
    let mut f = BufWriter::new(fs::File::create(format!("{}/exclude", d.work)).unwrap());
    for x in excluded {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize, stage: &str, _args: &[String]) {
    match stage {
        s if s.starts_with("continue-adv-") => adversary::run(threads, s, _args),
        "continue-archive" => archive(d, threads),
        "continue-sealed" => examine::sealed(d, threads),
        "continue-curve" => guided::curve(d, threads),
        "continue-play" => guided::play(d, _args),
        "continue-locate" => examine::locate(d, threads),
        "continue-train" => {
            fs::create_dir_all(format!("{}/rules", d.out)).unwrap();
            let jobs: Vec<_> = ARMS
                .into_iter()
                .flat_map(|arm| ALL.map(|s| (s, arm)))
                .collect();
            par::map(&jobs, threads, |_, &(s, id)| train::train(d, s, id));
        }
        _ => panic!("unknown CONTINUE stage"),
    }
}

mod policy;
use policy::*;
mod train;
const ARMS: [&str; 3] = ["middle", "random", "reverse"];
fn path(d: &Dirs, id: &str, s: u64, g: usize) -> String {
    format!("{}/rules/{id}-{s}-{g}.txt", d.out)
}
mod adversary;
mod examine;
mod guided;
