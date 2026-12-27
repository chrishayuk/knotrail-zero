//! The arithmetic of the evaluation, as Knotrail calls it.
use super::names::*;
use super::record::*;
use knotrail::{compute::*, ordered2::*, pin, Pin};

/// The arithmetic of the evaluation. Knotrail decides what runs.
pub struct Ops;
impl Operations for Ops {
    type Value = f64;
    type Error = String;
    fn version(&self) -> Pin {
        pin(VERSION)
    }
    fn identity(&self, value: &f64) -> Pin {
        pin(&value.to_bits().to_le_bytes())
    }
    fn dependence(&self, _use: &Outgoing<'_>, _target: &Occurrence<'_>) -> Dependence {
        Dependence::Value
    }
    fn run(&self, call: Call<'_, f64>) -> Result<f64, String> {
        let read = |i: &Input<'_, f64>| {
            i.value()
                .copied()
                .ok_or(format!("{} has an input without a value", call.node.id))
        };
        match call.node.record.label {
            label::CELL => call
                .observed
                .copied()
                .ok_or(format!("cell {} was not observed", call.node.id)),
            label::MATCH => {
                for i in call.inputs {
                    let mask = uint(&i.edge.record, property::MASK)?;
                    // The first cell that fails decides, and the rest is not read.
                    if read(i)? as u64 & mask == 0 {
                        return Ok(0.0);
                    }
                }
                Ok(1.0)
            }
            label::TERM => {
                let mut count = 0u32;
                for i in call.inputs {
                    count += (read(i)? != 0.0) as u32;
                }
                Ok(float(&call.node.record, property::WEIGHT)? * count as f64)
            }
            label::OUTPUT => {
                let mut sum = float(&call.node.record, property::BIAS)?;
                for i in call.inputs {
                    sum += read(i)?;
                }
                Ok(sum)
            }
            label::MOVE_TERM => float(&call.node.record, property::WEIGHT),
            label::PLACED => {
                let (weight, tests) = call
                    .inputs
                    .split_last()
                    .ok_or(format!("{} has no weight", call.node.id))?;
                for i in tests {
                    let mask = uint(&i.edge.record, property::MASK)?;
                    if read(i)? as u64 & mask == 0 {
                        return Ok(0.0);
                    }
                }
                read(weight)
            }
            label::MOVE => {
                let mut sum = 0.0;
                for i in call.inputs {
                    sum += read(i)?;
                }
                Ok(sum)
            }
            label::BOARD | label::POLICY | label::LEARNING => Ok(0.0),
            other => Err(format!("unknown operation {other}")),
        }
    }
}
