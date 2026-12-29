"""Assemble the prior verified port in a separate research directory."""

from pathlib import Path
import subprocess
import runpy

root = Path("search-study/iv")
out = Path("work/iv/port")
out.mkdir(parents=True, exist_ok=True)
# Use the original port's source checks and rules adaptation.
runpy.run_path("search-study/iii/port.py", init_globals={"port_destination": out})
for name in ["study", "panel", "channels"]:
    if (root / f"{name}.rs").exists():
        (out / f"{name}.rs").write_bytes((root / f"{name}.rs").read_bytes())
driver = Path("search-study/iii/crossgame.rs").read_text().split("fn main()")[0]
driver += """mod study;
mod panel; mod channels;
fn main(){
 let mut args=std::env::args().skip(1);
 match args.next().unwrap().as_str(){
 "train"=>study::train(args.next().unwrap().parse().unwrap()),
 "lessons"=>channels::lessons(args.next().unwrap().parse().unwrap()),
 "channel"=>channels::matches(args.next().unwrap().parse().unwrap()),
 _=>panel::run(),
 }
}
"""
(out / "main.rs").write_text(driver)
subprocess.run(
    ["rustc", "--edition=2021", "-C", "codegen-units=1", "-O", "main.rs", "-o", "play"],
    cwd=out,
    check=True,
)
