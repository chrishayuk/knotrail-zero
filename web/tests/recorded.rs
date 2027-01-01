//! The browser's engine against what the studies recorded.
use serde_json::Value;
use std::fs;
use zero_web::ask;

fn read(name: &str) -> Vec<u8> {
    fs::read(format!("{}/players/{name}", env!("CARGO_MANIFEST_DIR"))).unwrap()
}
fn send(head: &str, body: &[u8]) -> Value {
    let said = ask(&[head.as_bytes(), b"\n", body].concat());
    let v: Value = serde_json::from_str(&said).unwrap_or_else(|e| panic!("{head}: {e}: {said}"));
    assert!(v.get("error").is_none(), "{head}: {v}");
    v
}
fn say(head: &str) -> Value {
    send(head, b"")
}
fn cases() -> Value {
    serde_json::from_slice(&read("cases.json")).unwrap()
}

#[test]
fn computation_176_breaks_18_wins_and_restores_3() {
    send("load studied", &read("studied.model"));
    let (mut broke, mut restored) = (0, 0);
    for c in cases()["removals"].as_array().unwrap() {
        let at = c["at"].as_str().unwrap();
        let with = &say(&format!("prove studied - {at} 5000000"))["status"];
        let gone = &say(&format!("prove studied p176 {at} 5000000"))["status"];
        assert_eq!((with, gone), (&c["on"], &c["off"]), "{at}");
        broke += (with == "W" && gone == "F") as u32;
        restored += (with == "F" && gone == "W") as u32;
    }
    assert_eq!((broke, restored), (18, 3));
}

#[test]
fn only_the_handoff_wins_three_positions() {
    for c in cases()["handoffs"].as_array().unwrap() {
        let text = String::from_utf8(read(&format!("pair-{}.zero", c["seed"]))).unwrap();
        let (head, rest) = text.split_once('\n').unwrap();
        assert_eq!(head, format!("regions-v1 p{} l1 l0", c["split"]));
        for (rule, status) in [(head, "W"), ("regions-v1 l1", "F"), ("regions-v1 l0", "F")] {
            send("pair it", format!("{rule}\n{rest}").as_bytes());
            let at = c["at"].as_str().unwrap();
            assert_eq!(say(&format!("prove it - {at} 5000000"))["status"], status, "{rule} {at}");
        }
    }
}

#[test]
fn the_network_is_the_one_that_was_trained() {
    let all: Value = serde_json::from_slice(&fs::read(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/network.json")).unwrap()).unwrap();
    for (name, rows) in all.as_object().unwrap() {
        send(&format!("net {name}"), &read(&format!("{name}.net")));
        let net = zero_web::net::Net::read(&read(&format!("{name}.net"))).unwrap();
        for r in rows.as_array().unwrap() {
            let line = r["line"].as_str().unwrap();
            let at = if line.is_empty() { "-" } else { line };
            let (logits, value) = net.predict(&zero_web::position(at).unwrap());
            for (a, b) in logits.iter().zip(r["logits"].as_array().unwrap()) {
                assert!((*a as f64 - b.as_f64().unwrap()).abs() < 1e-4, "{name} {line}");
            }
            assert!((value as f64 - r["value"].as_f64().unwrap()).abs() < 1e-4);
            for (i, sims) in [1, 16, 60].iter().enumerate() {
                say(&format!("think n {name} - {at} 1"));
                let said = say(&format!("step n {sims} 100000 0"));
                assert_eq!(said["best"], r["choices"][i], "{name} {line} {sims}");
                if *sims == 60 {
                    for m in said["moves"].as_array().unwrap() {
                        assert_eq!(m["visits"], r["visits"][m["move"].as_u64().unwrap() as usize]);
                    }
                }
            }
        }
    }
}

#[test]
fn knotrail_gives_the_same_bits_and_a_search_is_the_library_s() {
    use knotrail_zero::{game::C4, mind::Mind, rng::Rng};
    let text = String::from_utf8(read("guided.model")).unwrap();
    send("load guided", text.as_bytes());
    let mind = Mind::from_text(&text).unwrap();
    for at in ["-", "3324", "550136"] {
        say(&format!("think z guided - {at} 7"));
        // Only playouts draw random numbers, so any generator gives the same choice.
        let mut rng = Rng::new(1);
        let best = say("step z 100 100000 40")["best"].as_u64().unwrap() as u8;
        assert_eq!(best, mind.player(&C4, 100).choose(&C4, &zero_web::position(at).unwrap(), &mut rng));
    }
}

#[test]
fn bad_requests_are_refused() {
    for bad in ["board 9", "board 3333333", "board @1,1", "board @256,0", "explain nobody - 3", "nonsense"] {
        assert!(ask(bad.as_bytes()).contains("error"), "{bad}");
    }
    assert_eq!(say("board @0,8+3")["cells"][3], 1);
}
