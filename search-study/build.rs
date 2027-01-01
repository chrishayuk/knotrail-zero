// Instrument a build-local copy. Keep the executable championship sources intact.
fn main() {
    let path = "../src/mcts.rs";
    println!("cargo:rerun-if-changed={path}");
    let mut s = std::fs::read_to_string(path).unwrap().replace("//!", "//");
    for (anchor, replacement) in [
        (
            "if let (0, Some(noise))",
            r#"
 if let Some(z) = crate::prior(state,self.trail.len(),chance){
 for e in edges.iter_mut(){e.prior=((e.prior+z[e.mv as usize])*0.5).max(f64::MIN_POSITIVE);}
 }
 if let (0, Some(noise))"#,
        ),
        (
            "e.q0 = -v;",
            "e.q0 = -if self.game.outcome(&child).is_none(){ crate::evaluate(&child,v) }else{v};",
        ),
    ] {
        assert_eq!(s.matches(anchor).count(), 1);
        s = s.replace(anchor, replacement);
    }
    // Separate ablation build. Uniform prior never calls a policy, and
    // a neutral leaf never prepares or reads any learned term matches.
    let mut ablation = std::fs::read_to_string(path).unwrap().replace("//!", "//");
    for (a,b) in [
        ("let turned = self.match_terms(at, model);","let turned=if crate::ablate::neutral(){0..0}else{self.match_terms(at,model)};"),
        ("Some(v) => v,\n                        None =>", "Some(v) => v, None if crate::ablate::neutral()=>0., None =>"),
        ("e.prior = policy.raw(state, self.game.landing(state, e.mv));","e.prior = if crate::ablate::uniform(){0.}else{policy.raw(state,self.game.landing(state,e.mv))};"),
    ]{
        assert_eq!(ablation.matches(a).count(),1,"{a}");
        ablation=ablation.replace(a,b);
    }
    std::fs::write(
        std::path::PathBuf::from(std::env::var("OUT_DIR").unwrap()).join("ablate.rs"),
        ablation,
    )
    .unwrap();
    std::fs::write(
        std::path::PathBuf::from(std::env::var("OUT_DIR").unwrap()).join("study.rs"),
        s,
    )
    .unwrap();
}
