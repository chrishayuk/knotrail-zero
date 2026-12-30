//! What is stored, and the arithmetic. Knotrail decides what runs.
//!
//! ```text
//! Cell x 42 ──┐
//!             ├─> Line x 69 ──┐
//! Pattern x 3 ┘               ├─> Reply x 42 ─> Column x 7 ─> Tactic
//!                      Rule ──┘
//! ```
//!
//! A Line is one place where a found pattern fits on the board. A Reply is the
//! set of different cells where a move into one cell could be finished next.
use knotrail::{compute::*, ordered2::*, pin, Id, Pin};

pub const RULE: Id = 110;
pub const TACTIC: Id = 500;
/// What a cell can hold, seen by the player to move.
pub const MINE: u64 = 1;
pub const THEIRS: u64 = 2;
pub const PLAYABLE: u64 = 3;
/// Columns, row by row from the bottom. The frozen players use eight bits to a row.
pub const WIDTH: usize = 7;
pub const CELLS: usize = 42;
/// The three masks that the discovery kept, eight bits to a row.
pub const PATTERNS: [(&str, u64); 3] = [
    ("horizontal", 0xf),
    ("vertical", 0x1010101),
    ("diagonal", 0x1020408),
];
pub fn cell(i: usize) -> Id {
    1 + i as Id
}
pub fn pattern(i: usize) -> Id {
    101 + i as Id
}
pub fn line(i: usize) -> Id {
    200 + i as Id
}
pub fn reply(i: usize) -> Id {
    300 + i as Id
}
pub fn column(i: usize) -> Id {
    400 + i as Id
}

/// Every place where a pattern or its mirror image fits: the pattern and its cells.
pub fn lines() -> Vec<(usize, Vec<usize>)> {
    let mut out: Vec<(usize, Vec<usize>)> = vec![];
    for (k, &(_, mask)) in PATTERNS.iter().enumerate() {
        let own: Vec<_> = (0..64)
            .filter(|i| mask >> i & 1 == 1)
            .map(|i| (i % 8, i / 8))
            .collect();
        let w = own.iter().map(|c| c.0).max().unwrap();
        let h = own.iter().map(|c| c.1).max().unwrap();
        for mirrored in [false, true] {
            for y in 0..6 - h {
                for x in 0..WIDTH - w {
                    let mut at: Vec<_> = own
                        .iter()
                        .map(|&(a, b)| (y + b) * WIDTH + x + if mirrored { w - a } else { a })
                        .collect();
                    at.sort_unstable();
                    if !out.iter().any(|l| l.1 == at) {
                        out.push((k, at));
                    }
                }
            }
        }
    }
    out
}

/// What a Line says: how many cells each side holds, and which can be played now.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Seen {
    pub mine: u64,
    pub theirs: u64,
    pub open: u64,
}
impl Seen {
    fn pack(self) -> u64 {
        1 << 63 | self.mine << 52 | self.theirs << 48 | self.open
    }
    /// Nothing if the pattern of the line is not held.
    pub fn read(v: u64) -> Option<Self> {
        (v >> 63 == 1).then_some(Seen {
            mine: v >> 52 & 7,
            theirs: v >> 48 & 7,
            open: v & ((1 << CELLS) - 1),
        })
    }
}
fn uint(r: &Record<'_>, name: &str) -> Result<u64, String> {
    match r.get(name) {
        Some(Value::Uint(v)) => Ok(v),
        other => Err(format!("{}: property {name} is {other:?}", r.label)),
    }
}
pub fn body(label: &str, properties: &[(&str, Value<'_>)]) -> Result<Body, String> {
    Body::new(label, 1, properties).map_err(|e| format!("{e:?}"))
}

pub struct Ops;
impl Operations for Ops {
    type Value = u64;
    type Error = String;
    fn version(&self) -> Pin {
        pin(b"knotrail-zero tactic 1")
    }
    fn identity(&self, value: &u64) -> Pin {
        pin(&value.to_le_bytes())
    }
    fn dependence(&self, _use: &Outgoing<'_>, _target: &Occurrence<'_>) -> Dependence {
        Dependence::Value
    }
    fn run(&self, call: Call<'_, u64>) -> Result<u64, String> {
        let id = call.node.id;
        let record = &call.node.record;
        let read = |i: &Input<'_, u64>| {
            i.value()
                .copied()
                .ok_or(format!("{id} has an input without a value"))
        };
        match record.label {
            "Cell" => call
                .observed
                .copied()
                .ok_or(format!("cell {id} was not observed")),
            "Pattern" => uint(record, "held"),
            "Rule" => Ok(uint(record, "mine")? << 8
                | uint(record, "theirs")? << 4
                | uint(record, "playable")?),
            "Line" => {
                let (first, cells) = call
                    .inputs
                    .split_first()
                    .ok_or("a line without a pattern")?;
                if read(first)? == 0 {
                    return Ok(0);
                }
                let mut seen = Seen {
                    mine: 0,
                    theirs: 0,
                    open: 0,
                };
                for i in cells {
                    match read(i)? {
                        MINE => seen.mine += 1,
                        THEIRS => seen.theirs += 1,
                        PLAYABLE => seen.open |= 1 << (i.edge.target - 1),
                        _ => {}
                    }
                }
                Ok(seen.pack())
            }
            // The union of the cells where the lines through this one could be finished.
            "Reply" => {
                let [rule, own, lines @ ..] = call.inputs else {
                    return Err(format!("{id} has no rule"));
                };
                if read(own)? != PLAYABLE {
                    return Ok(0);
                }
                let rule = read(rule)?;
                let mut ends = 0;
                for i in lines {
                    if let Some(s) = Seen::read(read(i)?) {
                        if s.mine << 8 | s.theirs << 4 | u64::from(s.open.count_ones()) == rule {
                            ends |= s.open;
                        }
                    }
                }
                Ok(ends & !(1 << (own.edge.target - 1)))
            }
            "Column" => call.inputs.iter().try_fold(0, |all, i| Ok(all | read(i)?)),
            // The columns that leave enough different cells to finish in.
            "Tactic" => {
                let need = uint(record, "different_cells")?;
                let mut columns = 0;
                for (x, i) in call.inputs.iter().enumerate() {
                    columns |= u64::from(u64::from(read(i)?.count_ones()) >= need) << x;
                }
                Ok(columns)
            }
            other => Err(format!("unknown operation {other}")),
        }
    }
}
