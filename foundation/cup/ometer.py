"""Instrument a scratch copy of the frozen Othello runner on macOS."""
from pathlib import Path
import shutil
import subprocess

src=Path("work/othello")
dst=Path("work/cup/o")
dst.mkdir(parents=True,exist_ok=True)
for path in src.glob("*.rs"):
    shutil.copy(path,dst)
main=dst/"main.rs"
text=main.read_text()
def replace(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)

clock=Path("search-study/twin/othello.rs").read_text()
text+="\n"+clock[clock.index("fn cpu()"):clock.index("fn ab(")]
replace("n: u32) ->","n: u32, t:f64, us:f64) ->")
replace("Config::new(n)", "Config::new(if us>0. {u32::MAX} else {n})")
replace("u.run();","if us>0. {loop {u.simulate();if u.sims>=2 && cpu()-t>=us {break}}}else{u.run();}")
replace("[a, b, role, seed, ply, n]", "[a, b, role, seed, ply, n, budget]")
replace("let (m, sims) = engine.decide(","let t=cpu(); let (m, sims) = engine.decide(")
replace("n.parse().unwrap(),","n.parse().unwrap(), t, budget.parse().unwrap(),")
replace('println!("{m} {sims}");','println!("{m} {sims} {}",cpu()-t);')
iv=Path("search-study/iv")
channels=(iv/"channels.rs").read_text()
text+='\nuse std::fs;\n'+channels[channels.index("type Weights"):channels.index("fn loss(")].replace("offset(", "historical_offset(")
weights=(iv/"results/channels/0.weights").read_text().splitlines()[5].split()[3:]
assert len(weights)==27
text+='\nconst HISTORY:Weights=['+','.join(str(float(v)) for v in weights)+'];\n'
replace("let prior = match role {", """
if role=="early" || role=="persistence" {
    let mask=self.program.mask(s,5);
    let mut best=f64::NEG_INFINITY;
    let mut action=64;
    for &m in ms {
        let score=if role=="early" {self.early.raw(&s,1<<m)}
        else {Candidate::new(&self.base[0],s,m,mask,0.).score(&HISTORY)};
        if score>best {best=score;action=m;}
    }
    return (action,0);
}
let prior = match role {""")
replace("struct Models {","struct Models {early:CompiledPolicy,program:Program,")
replace("let engine = Models {", """let engine = Models {
    early:Policy::from_text(&fs::read_to_string("search-study/iv/results/671104/1-1.policy").unwrap()).unwrap().compile(&ENV),
    program:Program::read(0),""")
main.write_text(text)
subprocess.run(["rustc","--edition=2021","-O","-Ccodegen-units=1","main.rs","-o","meter"],cwd=dst,check=True)
