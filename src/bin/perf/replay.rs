//! ZERO-PERF-005: explanations made afterwards from a receipt.
use crate::meter::*;
use crate::setup::*;
use knotrail::compute::*;
use knotrail_zero::arena::cpu;
use knotrail_zero::game::State;
use knotrail_zero::knot::{Evaluator, Ops, OUTPUT};
use knotrail_zero::plan::{Plan, State as Values};

/// What a prepared run leaves behind: enough to run it again, and a name that
/// covers all of it. Nothing about single operations.
#[derive(Clone)]
pub struct Receipt {
    pub commit: knotrail::Pin,
    /// The rules of the operations, as the session names them.
    pub rules: knotrail::Pin,
    pub inputs: Vec<(knotrail::Id, f64)>,
    pub output: f64,
    pub name: knotrail::Pin,
}
impl Receipt {
    pub fn new(commit: knotrail::Pin, inputs: Vec<(knotrail::Id, f64)>, output: f64) -> Self {
        let mut r = Receipt {
            commit,
            rules: Operations::version(&Ops),
            inputs,
            output,
            name: [0; 32],
        };
        r.name = r.digest();
        r
    }
    pub fn digest(&self) -> knotrail::Pin {
        let mut bytes = b"knotrail-zero run 1".to_vec();
        bytes.extend(self.commit);
        bytes.extend(self.rules);
        bytes.extend((self.inputs.len() as u64).to_le_bytes());
        for (id, v) in &self.inputs {
            bytes.extend(id.to_le_bytes());
            bytes.extend(v.to_bits().to_le_bytes());
        }
        bytes.extend(self.output.to_bits().to_le_bytes());
        knotrail::pin(&bytes)
    }
}
/// Run a receipt again in a session that knows nothing else. None if the
/// receipt was altered or the output is another one.
pub fn explain(e: &Evaluator, r: &Receipt) -> Option<Session<Ops>> {
    if r.digest() != r.name || r.rules != Operations::version(&Ops) {
        return None;
    }
    let graph = e.graph(r.commit).ok()?;
    let mut session = Session::new(Ops, &graph, Options::DEFAULT).ok()?;
    session.observe(&graph, r.inputs.iter().copied()).ok()?;
    (session.value(0, OUTPUT)?.to_bits() == r.output.to_bits()).then_some(session)
}
/// Explanations made afterwards, from a receipt alone, against those that a
/// full session had at the time.
pub fn replay(x: &Setup, positions: &[(State, bool)]) {
    let graph = x.e.graph(x.e.tip).unwrap();
    let plan = Plan::new(&graph).unwrap();
    let mut state = Values::new(&plan);
    // The full session keeps provenance and goes through all positions.
    let mut full = Session::new(Ops, &graph, Options::DEFAULT).unwrap();
    let mut receipts = vec![];
    let (mut made, mut n) = ((0.0, 0u64), 0u64);
    for (s, _) in positions {
        let inputs = x.e.observation(s);
        full.observe(&graph, inputs.iter().copied())
            .map(|_| ())
            .unwrap();
        for (id, v) in &inputs {
            state.set(&plan, plan.place(*id), *v);
        }
        let out = state.settle(&plan);
        state.keep();
        // Many at once, or the clocks cost more than what they measure.
        let (start, begun) = (cpu(), instructions());
        for _ in 0..200 {
            std::hint::black_box(Receipt::new(
                x.e.tip,
                std::hint::black_box(inputs.clone()),
                out,
            ));
        }
        made.0 += (cpu() - start) / 200.0;
        made.1 += (instructions() - begun) / 200;
        receipts.push(Receipt::new(x.e.tip, inputs, out));
        n += 1;
    }
    let (mut same_value, mut same_cause, mut same_provenance, mut all) = (0u64, 0u64, 0u64, 0u64);
    let mut again = (0.0, 0u64);
    for (tick, r) in receipts.iter().enumerate() {
        let (start, begun) = (cpu(), instructions());
        let session = explain(&x.e, r).expect("a receipt that holds");
        again.0 += cpu() - start;
        again.1 += instructions() - begun;
        for id in plan.ids() {
            let (a, b) = (tick as u64, 0);
            all += 1;
            same_value += (full.value(a, *id).map(|v| v.to_bits())
                == session.value(b, *id).map(|v| v.to_bits())) as u64;
            same_cause += (full.cause(a, *id).is_some()
                && full.cause(a, *id) == session.cause(b, *id)) as u64;
            same_provenance += (full.provenance(a, *id).is_some()
                && full.provenance(a, *id) == session.provenance(b, *id))
                as u64;
        }
    }
    assert!(all == same_value && all == same_cause && all == same_provenance, "an explanation made afterwards differs: {all} results, {same_value} values, {same_cause} causes, {same_provenance} provenances");
    println!("{n} positions, {all} results of single operations explained afterwards");
    println!("the same as in the full session: values {same_value}, causes {same_cause}, provenances {same_provenance}");
    println!("a receipt with its name: {:.1} thousand instructions, {:.2} us, {} bytes if written plainly", made.1 as f64 / n as f64 / 1e3, 1e6 * made.0 / n as f64, 32 * 3 + 8 + receipts[0].inputs.len() * 16);
    println!(
        "explaining one run: {:.0} thousand instructions, {:.2} ms",
        again.1 as f64 / n as f64 / 1e3,
        1e3 * again.0 / n as f64
    );
    // One input told wrongly. How often does the output alone give it away?
    let (mut wrong, mut seen, mut named) = (0u64, 0u64, 0u64);
    for r in &receipts {
        for i in 0..r.inputs.len() {
            for other in [1.0, 2.0, 4.0] {
                if r.inputs[i].1 == other {
                    continue;
                }
                let mut bad = r.clone();
                bad.inputs[i].1 = other;
                wrong += 1;
                named += explain_name(&bad) as u64;
                for (id, v) in &bad.inputs {
                    state.set(&plan, plan.place(*id), *v);
                }
                seen += (state.settle(&plan).to_bits() != r.output.to_bits()) as u64;
                state.keep();
            }
        }
    }
    println!("one input told wrongly, {wrong} ways: the output gives it away in {seen}, the name in {named}");
}
pub fn explain_name(r: &Receipt) -> bool {
    r.digest() != r.name
}
