#### Version & BOM Discipline
- **Snapshot & Floating Versions (`P1`)**: In newly added `<dependency>` or `<plugin>` entries, the version must not contain `-SNAPSHOT`, `LATEST`, or `RELEASE` in production builds.
- **BOM Overrides & Duplicate Coordinates (`P1`/`P2`)**: Flag duplicate `<dependency>` declarations (same `groupId:artifactId`) or hardcoded `<version>` overrides on libraries already managed in `<dependencyManagement>` / Spring Boot parent BOMs unless an intentional CVE override is documented.

#### Dependency Scope & Annotation Processors
- **Test Dependencies Leaking Into Compile Scope (`P1`)**: Flag `junit-jupiter`, `junit`, `mockito-*`, `assertj-*`, `spring-boot-starter-test`, `testcontainers`, or H2/embedded test DBs added without `<scope>test</scope>`.
- **Lombok + MapStruct Processor Binding (`P1`)**: When `maven-compiler-plugin` configures `<annotationProcessorPaths>` with both Lombok and MapStruct, verify `lombok-mapstruct-binding` is present (or Lombok precedes MapStruct) so generated mappers do not silently omit fields.

#### Repository & Supply-Chain Security
- **Insecure Repositories & Credentials (`P0`/`P1`)**: Flag plaintext `http://` `<repository>` / `<pluginRepository>` URLs (require HTTPS) and hardcoded usernames/passwords/tokens in `pom.xml`.
- **Do not report** `<dependency>` entries omitting `<version>` when version management comes from a parent POM or `<dependencyManagement>`, and ignore legacy versions not on newly added lines.
