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
    std::fs::write(
        std::path::PathBuf::from(std::env::var("OUT_DIR").unwrap()).join("study.rs"),
        s,
    )
    .unwrap();
}
