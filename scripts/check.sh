#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cargo fmt --all -- --check
cargo clippy --workspace --locked --offline --all-targets -- -D warnings
cargo clippy --workspace --locked --offline --all-targets --features iron-cola-b0-facade-probe/leaf -- -D warnings
cargo test --workspace --locked --offline
cargo test --workspace --locked --offline --no-default-features
cargo test --workspace --locked --offline --no-default-features --features iron-cola-b0-facade-probe/leaf
cargo doc --workspace --locked --offline --all-features --no-deps --target-dir target/b0-doc
python3 scripts/check_architecture.py --doc-dir "$PWD/target/b0-doc/doc"
python3 scripts/test_architecture.py
