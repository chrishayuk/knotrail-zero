//! What is counted: retired instructions, processor time, operations.
use knotrail::compute::*;

/// Instructions this process has retired, which a busy machine changes far less
/// than times. 0 where the system does not tell.
pub fn instructions() -> u64 {
    #[cfg(target_os = "macos")]
    {
        let mut info: libc::rusage_info_v4 = unsafe { std::mem::zeroed() };
        let out = &mut info as *mut _ as *mut libc::rusage_info_t;
        if unsafe { libc::proc_pid_rusage(std::process::id() as i32, libc::RUSAGE_INFO_V4, out) }
            == 0
        {
            return info.ri_instructions;
        }
    }
    0
}
#[derive(Default)]
pub struct Tally {
    pub positions: u64,
    pub cells: u64,
    pub least: u64,
    pub examined: u64,
    pub ran: u64,
    pub time: f64,
    pub instructions: u64,
}
impl Tally {
    pub fn row(&self, name: &str) {
        let n = self.positions as f64;
        println!(
            "| {name} | {} | {:.1} | {:.1} | {:.1} | {:.1} | {:.1} | {:.2} | {:.0} |",
            self.positions,
            self.cells as f64 / n,
            self.least as f64 / n,
            self.examined as f64 / n,
            self.ran as f64 / n,
            1e6 * self.time / n,
            1e6 * self.time / self.examined.max(1) as f64,
            self.instructions as f64 / n / 1e3
        );
    }
    pub fn add(&mut self, s: Spent) {
        self.examined += s.logical.operations;
        self.ran += s.physical.operations;
    }
}
pub fn head() {
    println!("| mode | positions | cells changed | least work | examined | ran | us per position | us per operation examined | thousand instructions per position |");
    println!("|---|---:|---:|---:|---:|---:|---:|---:|---:|");
}
