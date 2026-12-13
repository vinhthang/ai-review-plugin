#### Version & Reproducibility Hygiene
- **Snapshot & Dynamic Versions (`P1`)**: Avoid introducing `-SNAPSHOT`, dynamic `+` ranges (`1.2.+`), `latest.integration`, or `latest.release` on newly added production dependencies; use pinned versions or `gradle/libs.versions.toml` entries.

#### Configuration Scope & Public ABI Boundaries
- **Test Libraries in Production Configurations (`P1`)**: Flag `junit`, `mockito`, `mockk`, `assertj`, `testcontainers`, or test starters declared with `implementation` / `api` instead of `testImplementation` / `testRuntimeOnly` (or dedicated test-fixture/integration-test configurations).
- **Leaky `api` Dependencies (`P2`)**: In `java-library` modules, prefer `implementation` over `api` unless the dependency's types appear in the module's exported public signatures.

#### Annotation Processors, Version Catalogs & Security
- **Annotation Processor Pairing (`P1`)**: Verify compile-only code generators (Lombok, MapStruct, Dagger) pair `compileOnly` with `annotationProcessor` (or `ksp`), plus `testCompileOnly` / `testAnnotationProcessor` when used in tests.
- **Insecure Repositories (`P0`/`P1`)**: Flag `allowInsecureProtocol = true`, plaintext `http://` repository URLs, or hardcoded credentials in `build.gradle` / `build.gradle.kts`.
- **Do not report** versionless dependencies managed via `platform(...)`, `enforcedPlatform(...)`, or Spring Dependency Management BOMs, and ignore version numbers not on newly added lines.
