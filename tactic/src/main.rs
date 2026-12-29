//! zero-tactic MOVES [FILE]: explain one position, and keep the repository in FILE.
//! zero-tactic check: read positions, and compare the graph with the frozen Zero III.
use std::io::{stdin, BufRead};
use std::path::PathBuf;
use zero_iii::parse;
use zero_tactic::{graph::PATTERNS, Part, Tactic};

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let keep = args.get(1).map(PathBuf::from);
    let file = keep.clone().unwrap_or_else(|| {
        std::env::temp_dir().join(format!("zero-tactic-{}.knotrail", std::process::id()))
    });
    if file.exists() {
        return Err(format!("{} exists already", file.display()));
    }
    let mut t = Tactic::create(&file)?;
    let done = match args.first().map(String::as_str) {
        Some("check") => check(&mut t),
        Some(moves) => explain(&mut t, moves),
        None => Err("usage: zero-tactic MOVES [FILE] | zero-tactic check".into()),
    };
    if keep.is_none() {
        let _ = std::fs::remove_file(&file);
    }
    done
}
fn check(t: &mut Tactic) -> Result<(), String> {
    let (mut n, mut spoke, mut changed) = (0, 0, 0);
    for l in stdin().lock().lines() {
        let l = l.map_err(|e| e.to_string())?;
        let a = t.look(parse(&l).ok_or(format!("not an open position: {l}"))?)?;
        if !a.same {
            return Err(format!("the graph and Zero III differ at {l}"));
        }
        n += 1;
        spoke += usize::from(a.prefers.is_some_and(|p| !p.is_empty()));
        changed += usize::from(a.before != a.after);
    }
    println!("{n} positions: the graph gives the scores of Zero III, bit for bit. The tactic spoke in {spoke} and changed {changed} moves.");
    Ok(())
}
fn explain(t: &mut Tactic, moves: &str) -> Result<(), String> {
    let say = |what: &str, a: &zero_tactic::Answer| {
        println!(
            "{what}: column {}. {} of {} operations ran.",
            a.after + 1,
            a.cost.ran,
            a.cost.examined
        )
    };
    let a = t.look(parse(moves).ok_or("not an open position")?)?;
    say("With the tactic", &a);
    for x in a.prefers.iter().flatten() {
        for c in t.chances(*x as usize) {
            println!(
                "  column {}: a {} line, finished in column {}",
                x + 1,
                PATTERNS[c.pattern].0,
                c.finish % 7 + 1
            );
        }
    }
    say("Took out the tactic", &t.switch(Part::Tactic)?);
    say("Put it back", &t.switch(Part::Tactic)?);
    for (k, p) in PATTERNS.iter().enumerate() {
        say(
            &format!("Took out the {} pattern", p.0),
            &t.switch(Part::Pattern(k))?,
        );
        t.switch(Part::Pattern(k))?;
    }
    println!("{} commits.", t.history.len());
    Ok(())
}
