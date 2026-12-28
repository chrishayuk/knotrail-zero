//! The experiments. Each prints plain lines and, where asked, writes files.
mod args;
mod compare;
mod context;
mod depth;
mod direct;
mod generations;
mod history;
mod learning;
mod matches;
mod measures;
mod moments;
mod policy;
mod recursive;
mod regression;
mod removal;
mod retain;
mod solved;
mod stored;
mod study;
mod teachers;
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
        Some("retain-trace") => retain::trace(rest),
        Some("retain-long") => retain::long(rest),
        Some("retain-fit") => retain::fit_arms(rest),
        Some("retain-test") => retain::evaluate(rest),
        Some("retain-games") => retain::games(rest),
        Some("retain-orders") => retain::repeat(rest),
        Some("retain-confirm") => retain::confirm(rest),
        Some("select") => retain::consolidate::investigate::capability::specialise::select::run(rest),
        Some("specialise") => retain::consolidate::investigate::capability::specialise::run(rest),
        Some("route") => retain::consolidate::investigate::capability::route::run(rest),
        Some("capability") => retain::consolidate::investigate::capability::run(rest),
        Some("repair") => retain::consolidate::investigate::run(rest),
        Some("consolidate") => retain::consolidate::run(rest),
        Some("strategy-slow") => retain::rehearsal::future::strategy::consolidate(rest),
        Some("strategy-fit") => retain::rehearsal::future::strategy::conditional(rest),
        Some("strategy-confirm") => retain::rehearsal::future::strategy::confirm(rest),
        Some("strategy-trace") => retain::rehearsal::future::strategy::trace(rest),
        Some("strategy-proof") => retain::rehearsal::future::strategy::proof(rest),
        Some("strategy-groups") => retain::rehearsal::future::strategy::groups(rest),
        Some("future-streams") => retain::rehearsal::future::streams(rest),
        Some("future-select") => retain::rehearsal::future::select(rest),
        Some("future-confirm") => retain::rehearsal::future::confirm(rest),
        Some("future-reacquire") => retain::rehearsal::future::reacquire(rest),
        Some("future-force") => retain::rehearsal::future::force(rest),
        Some("future-whole") => retain::rehearsal::future::whole(rest),
        Some("future-test") => retain::rehearsal::future::evaluate(rest),
        Some("future-rank") => retain::rehearsal::future::ranking(rest),
        Some("future-pairs") => retain::rehearsal::future::pairs(rest),
        Some("rehearse-test") => retain::rehearsal::evaluate(rest),
        Some("context-test") => context::evaluate(rest),
        Some("context-fit") => context::train(rest),
        Some("context-matches") => context::matches(rest),
        Some("rehearse") => retain::rehearsal::train(rest),
        Some("retain-data") => retain::data(rest),
        Some("direct") => direct::direct(rest),
        Some("direct-ladder") => direct::ladder(rest),
        Some("depth") => depth::depth(rest),
        Some("withdraw") => teachers::withdraw(rest),
        Some("teachers") => teachers::teachers(rest),
        Some("recursive-train") => study::train(rest),
        Some("recursive-test") => recursive::evaluate(rest),
        Some("compare") => compare::compare(rest),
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
        _ => eprintln!("zero truth | learn | show | arena | ablate | ladder | solved | export | examine | moments | learn-policy | policy-arena | equal-time | every-exploration | versus | rejudge | against-fixed | round-robin | curves | retain-data | retain-trace | retain-long | retain-fit | retain-test | retain-games | retain-orders | retain-confirm | context-fit | context-test | context-matches | select | specialise | route | capability | repair | consolidate | strategy-slow | strategy-fit | strategy-confirm | strategy-trace | strategy-proof | strategy-groups | future-pairs | future-rank | future-test | future-whole | future-force | future-reacquire | future-confirm | future-select | future-streams | rehearse | rehearse-test | direct | direct-ladder | depth | teachers | withdraw | recursive-train | recursive-test | compare | tactics | joint | fork | frozen-policy | replay | exam | experience | compress | ceiling | search-whole | search-save | search-resume"),
    }
}
