set -eu
cargo build --locked --release --offline -j2 --manifest-path foundation/gap/Cargo.toml --target-dir target
