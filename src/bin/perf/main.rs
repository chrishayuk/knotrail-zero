//! ZERO-PERF: three workloads of Knotrail Zero for the engine.
//!
//!     perf observe MODEL [GAMES]     ZERO-PERF-001, sparse changes of a full state
//!     perf probe MODEL [GAMES]       ZERO-PERF-002, speculative moves taken back
//!     perf views MODEL [GAMES]       ZERO-PERF-004, both sides kept, and a prepared plan
//!     perf replay MODEL [GAMES]      explanations made afterwards from a receipt
//!     perf storage [SIMS] [SAVES]    what the bytes of ZERO-PERF-003 are
//!     perf sparse [SIMS] [SAVES]     the same, giving only what differs
//!     perf checkpoint [SIMS] [SAVES] ZERO-PERF-003, saving a growing search
//!     perf record COUNT SEED FILE    choose positions for ZERO-PERF-006
//!     perf trials FILE MODEL         all moves of recorded positions, our evaluator
//!     perf compaction FILE           a loop's repository before and after compaction
//!     perf spin MODEL MODE SECONDS   one mode of 001 in a loop, for a profiler
//!
//! Times are processor time of the calling thread. Every value is compared with
//! the compiled evaluator bit for bit, and a difference ends the run.
mod checkpoint;
mod compaction;
mod least;
mod meter;
mod observe;
mod probe;
mod recorded;
mod replay;
mod setup;
mod storage;
mod views;
use checkpoint::checkpoint;
use compaction::compaction;
use meter::head;
use observe::{observe, plain, MODES};
use probe::probe;
use recorded::{record, trials, trials_head};
use replay::replay;
use setup::{games, setup};
use std::time::Instant;
use storage::{sparse, storage};
use views::views;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let number = |i: usize, or: usize| args.get(i).map_or(or, |a| a.parse().expect("a number"));
    match args.first().map(String::as_str) {
        Some("observe") => {
            let x = setup(&args[1]);
            let positions = games(&x.game, number(2, 10));
            head();
            for mode in MODES {
                observe(&x, mode, &positions).row(mode);
            }
            plain(&x, &positions);
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("probe") => {
            let x = setup(&args[1]);
            probe(&x, &games(&x.game, number(2, 4)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("views") => {
            let x = setup(&args[1]);
            views(&x, &games(&x.game, number(2, 10)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("replay") => {
            let x = setup(&args[1]);
            replay(&x, &games(&x.game, number(2, 10)));
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        Some("record") => record(number(1, 224), number(2, 1) as u64, &args[3]),
        Some("trials") => {
            trials_head();
            trials(&args[2], &args[1]);
        }
        Some("compaction") => compaction(&args[1]),
        Some("sparse") => sparse(number(1, 10_000) as u32, number(2, 3)),
        Some("storage") => storage(number(1, 10_000) as u32, number(2, 3)),
        Some("checkpoint") => checkpoint(number(1, 10_000) as u32, number(2, 3)),
        Some("spin") => {
            let x = setup(&args[1]);
            let positions = games(&x.game, 10);
            let start = Instant::now();
            while start.elapsed().as_secs() < number(3, 10) as u64 {
                observe(&x, &args[2], &positions);
            }
            let _ = std::fs::remove_dir_all(&x.dir);
        }
        _ => eprintln!(
            "usage: perf observe|probe|views|replay|checkpoint|storage|sparse|record|trials|compaction|spin"
        ),
    }
}
