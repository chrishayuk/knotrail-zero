//! The experiments. Each prints plain lines and, where asked, writes files.
mod args;
mod generations;
mod history;
mod learning;
mod matches;
mod measures;
mod moments;
mod policy;
mod regression;
mod removal;
mod solved;
mod stored;
mod truth;
use history::{fork, frozen_policy, joint, replay};
use learning::{ceiling, export, learn_loop};
use matches::{arena, ladder};
use measures::{curves, ladder_of_tactics};
use moments::moments;
use policy::{equal_time, every_exploration, learn_policy, policy_arena, versus};
use regression::{against_fixed, exam, experience, rejudge, round_robin};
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
        Some("rejudge") => rejudge(rest),
        Some("against-fixed") => against_fixed(rest),
        Some("round-robin") => round_robin(rest),
        Some("curves") => curves(rest),
        Some("tactics") => ladder_of_tactics(rest),
        Some("joint") => joint(rest),
        Some("fork") => fork(rest),
        Some("frozen-policy") => frozen_policy(rest),
        Some("replay") => replay(rest),
        Some("exam") => exam(rest),
        Some("experience") => experience(rest),
        Some("compress") => compress(rest),
        Some("ceiling") => ceiling(rest),
        Some("search-whole") => search(rest, "whole"),
        Some("search-save") => search(rest, "save"),
        Some("search-resume") => search(rest, "resume"),
        _ => eprintln!("zero truth | learn | show | arena | ablate | ladder | solved | export | examine | moments | learn-policy | policy-arena | equal-time | every-exploration | versus | rejudge | against-fixed | round-robin | curves | tactics | joint | fork | frozen-policy | replay | exam | experience | compress | ceiling | search-whole | search-save | search-resume"),
    }
}
