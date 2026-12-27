//! The experiments. Each prints plain lines and, where asked, writes files.
mod args;
mod learning;
mod matches;
mod moments;
mod policy;
mod removal;
mod solved;
mod stored;
mod truth;
use learning::{ceiling, export, learn_loop};
use matches::{arena, ladder};
use moments::moments;
use policy::{equal_time, every_exploration, learn_policy, policy_arena, versus};
use removal::{ablate, compress, show};
use solved::solved;
use stored::{examine, search};
use truth::truth;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let rest = &args[1.min(args.len())..];
    match args.first().map(|s| s.as_str()) {
        Some("truth") => truth(rest),
        Some("learn") => learn_loop(rest),
        Some("show") => show(rest),
        Some("arena") => arena(rest),
        Some("ablate") => ablate(rest),
        Some("ladder") => ladder(rest),
        Some("solved") => solved(rest),
        Some("export") => export(rest),
        Some("examine") => examine(rest),
        Some("moments") => moments(rest),
        Some("learn-policy") => learn_policy(rest),
        Some("equal-time") => equal_time(rest),
        Some("every-exploration") => every_exploration(rest),
        Some("versus") => versus(rest),
        Some("policy-arena") => policy_arena(rest),
        Some("compress") => compress(rest),
        Some("ceiling") => ceiling(rest),
        Some("search-whole") => search(rest, "whole"),
        Some("search-save") => search(rest, "save"),
        Some("search-resume") => search(rest, "resume"),
        _ => eprintln!("zero truth | learn | show | arena | ablate | ladder | solved | export | examine | moments | learn-policy | policy-arena | equal-time | every-exploration | versus | compress | ceiling | search-whole | search-save | search-resume"),
    }
}
