#### Cargo Manifest Hygiene
- **Wildcard & Unpinned Dependencies (`P1`)**: Avoid introducing wildcard dependency versions (`*`) or unpinned `git` dependencies without an explicit `rev` or `tag` in production crates.
- **Section Scoping (`P1`/`P2`)**: Keep dependencies in the narrowest appropriate section (`[dependencies]`, `[dev-dependencies]`, `[build-dependencies]`, or `[target.'cfg(...)'.dependencies]`); flag test-only crates placed under `[dependencies]`.
- **Workspace Inheritance (`P2`)**: Prefer `workspace = true` inheritance in multi-crate repositories when the surrounding workspace manifest defines shared dependencies or lints.

#### Edition, MSRV, Features & Lint Suppressions
- **Edition & Resolver (`P2`)**: New crates should declare an explicit `edition`; library crates in MSRV-governed repos should declare `rust-version`; workspace roots should use `resolver = "2"` (or `"3"` on edition 2024).
- **Additive Feature Flags (`P1`/`P2`)**: Features must be strictly additive (`feat/dep` without disabling behavior); avoid heavy default features such as `tokio = { features = ["full"] }` inside reusable library crates when minimal features suffice.
- **Blanket `[lints]` Suppressions (`P1`)**: Flag newly added `[lints.rust]` / `[lints.clippy]` rules disabling `unsafe_code = "allow"` or muting correctness/concurrency lints crate-wide without an explicit rationale.

#### Release, Metadata & Exclusions
- **Published Crate Hygiene (`P2`)**: Published crates should declare accurate `license`/`license-file`, `description`, `repository`, and `include`/`exclude` filters so credentials, fixtures, or build artifacts are not packaged.
- **Do not report** `workspace = true` fields lacking explicit versions, intra-workspace `path = "../..."` sibling crate dependencies, or test-helper/panic utilities under `[dev-dependencies]`.
