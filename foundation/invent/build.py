"""Adapt the verified INVENT-009 executable in scratch without editing Learn."""

from pathlib import Path
import hashlib, os, subprocess, shutil

src = Path(
    os.environ.get(
        "INVENT009", "../../../knotrail-learn-qualification/LEARN-INVENT-009"
    )
)
base = src / "research/experiments/learn/derive/src/bin"
work = Path("work/invent/engine")
work.mkdir(exist_ok=True, parents=True)
folder = work / "transform"
folder.mkdir(exist_ok=True)
for name, pin in (
    (
        "transform.rs",
        "0374fc187de6560c4da1cdf270e19a8331916ef405feb2785b22dc1b67567fe6",
    ),
    (
        "transform/library.rs",
        "a3fbc3970525bdaef03d3e150b3ce38e4088ca2c7d52afbe6b26fc234fcdc68d",
    ),
    (
        "transform/plan.rs",
        "a081996b06b1ea6b0980496af5ee7a0402797f020dd4872de4a9b64f434377c8",
    ),
):
    assert hashlib.sha256((base / name).read_bytes()).hexdigest() == pin
shutil.copyfile(base / "transform/library.rs", folder / "library.rs")
# Reuse native discovery order, support, capture, binding and composition.
plan = (base / "transform/plan.rs").read_text()
plan = (
    plan[: plan.index("    let mut demand_order")]
    + Path("foundation/invent/credit.rs").read_text()
)
plan = (
    plan[: plan.index("    let mut probes")] + plan[plan.index("    let catalogue") :]
)
plan = plan[: plan.index("    let mut checks")] + plan[plan.index("    // Each half") :]
(folder / "plan.rs").write_text(plan)
main = (base / "transform.rs").read_text()
main = main.replace(
    "    let binary = |a: i64, b: i64|",
    """    if kind=="zero_mux"{return Ok(if x!=0 {y} else {z})}
    let binary = |a: i64, b: i64|""",
)
main = main.replace("if old == e.labels {", 'if e.vocabulary!="zero_mux" {')
a = main.index("        let expected = if rows")
b = main.index('            return Err("cold trial parity', a)
main = (
    main[:a]
    + """        let wiring:Option<Wiring>=serde_json::from_value(rows[i]["selected"].clone())?;
        let expected=e.inputs.iter().map(|&x|compute(&e.vocabulary,apply(wiring.unwrap_or(SAME),x))).collect::<Result<Vec<_>>>()?;
        if execute(&changed,id,&e.inputs)?!=expected {
"""
    + main[b:]
)
(work / "transform.rs").write_text(main.split("#[cfg(test)]")[0])
toml = Path("foundation/alpha/Cargo.toml").read_text()
toml = toml.replace("zero-foundation-alpha", "zero-invent-transform").replace(
    "../../work/alpha-learn", "../../alpha-learn"
)
toml = (
    toml[: toml.index("[lib]")]
    + """[[bin]]
name="zero-invent-transform"
path="transform.rs"

"""
    + toml[toml.index("[dependencies]") :]
)
(work / "Cargo.toml").write_text(toml)
(work / "Cargo.lock").write_text(
    Path("foundation/alpha/Cargo.lock")
    .read_text()
    .replace("zero-foundation-alpha", "zero-invent-transform")
)
subprocess.run(
    [
        "cargo",
        "build",
        "--offline",
        "--locked",
        "-j1",
        "--manifest-path",
        work / "Cargo.toml",
        "--target-dir",
        "target",
    ],
    check=True,
)
