#### Obvious Typos or Spelling Errors
- Spelling errors in variable names, method names, or class names at their declaration sites (confirm by searching for naming conventions of similar identifiers via repository search / `codegraph_*`)
- Strings in log messages or exception messages containing spelling errors that affect readability
- Do not report spelling errors at reference sites, as these are typically determined by the declaration

#### Dead Code
- Code blocks that can never be reached (e.g., branches where the condition is always false, code after a return statement)
- Variables that are declared but never read or referenced
- Large blocks of commented-out code (with no apparent intent to preserve)

#### Logic Error Detection
- Incorrect if-condition logic (use `read_file` to examine surrounding context and confirm expected logic)
- Boundary condition handling errors (pay special attention to index and array length checks)
- Misuse of boolean logic operators (precedence and short-circuit evaluation issues)
- Obvious infinite loops or recursion without termination conditions
- Use of return/break/continue where exiting is not intended
- Missing break statements in switch cases causing unintended fall-through
- Intentional fall-through lacking explanatory comments
- Code patterns that may cause NPE (confirm risk by inspecting the data source call chain using `read_file` and repository search)
- Missing parentheses in logical expressions that may cause execution order to differ from intent

#### Severe Performance Issues
- Database queries executed inside loops (inspect the callee via `read_file` / repository search to confirm whether the method call involves database operations)
- N+1 query problems (suggest batch query optimizations)
- Processing large datasets without pagination (use `read_file` to understand data scale and processing context)
- Inefficient algorithm implementations in nested loops (O(n^2) or higher complexity where a more optimal solution exists)

#### Thread Safety Issue Detection
Only flag thread safety issues in the following cases:
- **Race conditions**: A "check-then-act" pattern exists where intermediate state may be altered by another thread
- **Non-atomic compound operations**: Multi-step operations that require atomicity but lack synchronization mechanisms
- **Unsafe lazy initialization**: Double-checked locking defects in singleton patterns or cache implementations
- **Concurrent writes to thread-unsafe collections**: Modifications to non-thread-safe collections such as ArrayList or HashMap in a multi-threaded environment

Do not report in the following cases:
- **Local variables within methods**: These are inherently thread-safe, as each thread has its own copy
- **Single-threaded context usage**: No evidence of multi-threaded invocation (confirm by searching for relevant call contexts)
- **Read-only operations**: Even with non-thread-safe data structures, if only read operations are performed
- **Immutable objects**: References to final fields pointing to immutable objects
- **Proper synchronization already in place**: Code already uses synchronized, Lock, atomic classes, or other correct synchronization mechanisms
- **Components designed for single-threaded use**: Such as the building phase of a Builder pattern, temporary data transfer objects, etc.

#### Google Java Style, Effective Java (3rd Ed.) & Modern Java 17/21 Idioms
Respect repository-local `checkstyle.xml`, `pmd.xml`, Spotless, and `.editorconfig` rules first when present; otherwise apply these authoritative conventions (treat correctness/contract hazards as P1 blocking and purely stylistic items as P2 advisory):
- **`@Override` & Object Contracts (*Effective Java* Items 10–14, 40)**: Require `@Override` on every overridden superclass/interface method; overriding `equals` without `hashCode` (or violating symmetry/transitivity, or mutating keys stored in `HashMap`/`HashSet`) is a P1 bug.
- **Null Safety & `Optional` Discipline (*Effective Java* Item 55, Google Java Style)**: Validate non-null parameters at public boundaries (`Objects.requireNonNull`); return empty collections/arrays instead of `null` (*Item 54*); use `Optional<T>` strictly as a return type—never for fields, method parameters, or collections—and never call `Optional.get()` without proving presence (`orElseThrow`, `map`, `ifPresent`).
- **`try-with-resources` & Resource Safety (*Effective Java* Item 9)**: Always close `AutoCloseable` streams, JDBC connections/statements/result sets, HTTP responses, and `Files.walk`/`Files.lines` streams with `try-with-resources` rather than manual `finally` blocks.
- **Numeric, Currency & String Pitfalls (*Effective Java* Items 60–61)**: Never use `float`/`double` or `new BigDecimal(double)` for monetary/exact decimal calculations—use `BigDecimal.valueOf(...)` or `new BigDecimal(String)`; guard boxed primitive unboxing (`Integer`/`Long`/`Boolean`) against `NullPointerException`; specify `StandardCharsets.UTF_8` / `Locale.ROOT` explicitly on byte conversions and case folding.
- **Streams, Immutability & Modern Java 17/21 (*Effective Java* Items 17, 45–48)**: Keep Stream pipeline lambdas pure and side-effect-free (do not mutate external `ArrayList`/`HashMap` inside `forEach`/`map`); prefer `List.of`/`Map.of`/`Set.of`, `record` value carriers, `sealed` hierarchies, and exhaustive pattern-matching `switch` expressions where supported by the project's Java target.
- **Structured / Parameterized Logging (SLF4J)**: Use parameterized placeholders (`log.info("Processed item {}", id)`) rather than string concatenation, pass `Throwable` as the final argument (`log.error("Failed for {}", id, ex)`), and never log secrets, tokens, or credentials.

#### Java Coding Conventions, Checkstyle & Spring/Lombok Hygiene
Honor repository-local `checkstyle.xml`, Spotless (`pom.xml` / `build.gradle`), `pmd.xml`, and `.editorconfig` first; when deterministic linters did not run on the diff, check these rules on changed lines (`P1` for runtime/JPA/concurrency hazards, `P2` for pure style):
- **Imports & Dependencies (`AvoidStarImport`, `P2`, or `P1` if shaded/wrong test runner)**: Avoid wildcard imports (`import pkg.*;`); never import shaded or internal transitive packages (`*.shaded.*`, `*.internal.*`, `com.google.common.annotations.VisibleForTesting` in prod); do not mix JUnit 4 (`org.junit.Test`/`Assert`) or `org.apache.commons.lang.*` (v2) into JUnit 5 (`org.junit.jupiter.*`) / `commons-lang3` codebases.
- **Naming & Constant Immutability (`P2`, `P1` if mutable shared state)**: Reserve `UPPER_SNAKE_CASE` strictly for deeply immutable `static final` constants (`Collections.unmodifiable*`, `List.of`, primitives, `String`, `Pattern`); mutable `static final` collections/arrays are shared-state hazards (`P1`) or must use `lowerCamelCase` when intentionally internal; treat acronyms as words (`HttpClient`, `OrderXmlParser`, `customerId`).
- **Dependency Injection, Visibility & Utility Classes (`P2`)**: Prefer constructor injection with `private final` fields (`@RequiredArgsConstructor` or explicit constructor) over `@Autowired` field injection in production beans; mark static-only utility classes `final` with a `private` constructor; avoid non-`private` mutable fields.
- **Lombok & JPA `@Entity` Discipline (`P1` Blocking)**: Never place `@Data`, default `@EqualsAndHashCode`, or unexcluded `@ToString` on JPA `@Entity` classes—lazy associations trigger N+1 fetches, `LazyInitializationException`, recursive `StackOverflowError`, or broken `Set`/`Map` hash codes when `@GeneratedValue` IDs assign post-persist. Use `@Getter`/`@Setter`, `@ToString.Exclude` on relations, and ID/natural-key `equals`/`hashCode`.
- **Braces, Modifiers & Magic Literals (`P2`)**: Always use `{}` braces on `if`, `else`, `for`, and `while` bodies (`NeedBraces`); follow canonical JLS modifier order (`public protected private abstract default static final`); keep overloaded methods adjacent; extract domain magic numbers/strings into named constants or typed `@ConfigurationProperties`.
- **Exception & Interrupt Discipline (`P1` Blocking)**: Never swallow `InterruptedException` without calling `Thread.currentThread().interrupt()` (unless rethrowing); never catch `Throwable` or `Error` around application logic; never leave empty `catch` blocks without explicit justification.
- **Do not report** minor line-wrapping, indentation, or import-sorting differences when Spotless/Checkstyle ran cleanly on the file, and do not flag `@Autowired` field injection inside `@SpringBootTest` / `@WebMvcTest` test classes where field injection is idiomatic.

#### Java / Spring Boot Test Hygiene & Annotation Discipline
When reviewing `*Test.java`, `*UnitTest.java`, `*IntegrationTest.java`, or `*ContractTest.java` files in Java / Spring Boot microservices, strictly enforce the following 5 rules (flag violations as P1 blocking issues):
1. **Single Test-Group Annotation per Test Class**:
   - A test class must declare **at most one** test-group annotation: `@UnitTest`, `@IntegrationTest`, or `@ContractTest`.
   - Never combine 2 test-group annotations in any combination (e.g., `@UnitTest` + `@IntegrationTest` or `@IntegrationTest` + `@ContractTest`), as this causes the test class to execute twice in CI pipelines.
2. **Strict `@ContractTest` Scope**:
   - `@ContractTest` is reserved exclusively for contract tests that verify interaction between **2 or more services**.
   - Never annotate single-service unit, controller, or repository integration tests with `@ContractTest`.
3. **Explicit Testcontainer Startup in `@IntegrationTest`**:
   - Use `@IntegrationTest` only when verifying real database/cache interaction or when logic cannot be covered by unit tests.
   - Every `@IntegrationTest` class that interacts with databases/caches must explicitly start its required Testcontainers in `@BeforeAll` (e.g., `PostgresTestContainer.runContainer()`, `RedisTestContainer.runContainer()`, `MongoTestContainer.runContainer()`). Never rely on containers implicitly left running by a previous test class, and never commit `@Disabled("...requires testcontainers")` on an `@IntegrationTest`.
4. **No Repository or Internal DB-Service Mocking in `@IntegrationTest`**:
   - In `@IntegrationTest`, never use `mock()`, `@Mock`, `@MockBean`, or `@MockitoBean` for database repositories (`*Repository`) or internal DB-backed domain services under test — `@IntegrationTest` must verify real DB interaction.
   - If repositories are mocked, the test is a unit test and must use `@UnitTest` without booting a full Spring/DB context.
   - In `@IntegrationTest`, mocks are restricted strictly to external boundaries not needed for testing the service logic (Feign clients, external HTTP calls, Pulsar clients/producers/consumers, external config/initializers).
5. **Centralized `application-test.yaml` with `@ActiveProfiles("test")`**:
   - Do not repeat common infrastructure-disabling properties (such as `"spring.cloud.consul.enabled=false"`, `"spring.cloud.discovery.enabled=false"`, `"vedge.otel.sdk.disabled=true"`) inline inside `@SpringBootTest(properties = {...})` across individual test classes.
   - Define shared test properties once in `src/test/resources/application-test.yaml` (or `application-test.properties`) and annotate the test class with `@ActiveProfiles("test")`.

#### Distributed Microservices, Spring Transactions & Event-Bus Hazards
Flag confirmed violations in changed hunks as `P0`/`P1` blocking issues after verifying callers:
- **Naked Dual-Writes & Phantom Events (`P0`/`P1`)**: Calling `pulsarTemplate.send(...)`, `kafkaTemplate.send(...)`, or mutating Feign clients inside or immediately after a `@Transactional` DB write without a Transactional Outbox (`FOR UPDATE SKIP LOCKED`) or `TransactionalEventListener(phase = AFTER_COMMIT)` risks silent state divergence on rollback or broker failure.
- **Spring AOP Proxy Self-Invocation (`P1`)**: Calling a `@Transactional`, `@Async`, `@Retryable`, or `@Cacheable` method via `this.method()` on the same bean silently bypasses the Spring proxy (no transaction, retry, or async boundary).
- **Check-Then-Act Without DB/Cache Atomicity (`P1`)**: Implementing idempotent writes via `existsBy...()` followed by `save()` without a unique DB constraint or atomic `INSERT ... ON CONFLICT` / Redis `SET NX` invites TOCTOU duplicate processing under concurrent pods.
- **Swallowed Broker / Feign Failures (`P1`)**: Catching `Exception` around async publishes or downstream HTTP calls and logging-only without DLQ routing, outbox retry state, or propagation.
- **Breaking Event / REST Schema Evolution (`P1`)**: Renaming, re-typing, or dropping non-optional DTO/Avro/Protobuf fields without preserving backward-compatible defaults or staging an Expand-and-Contract rollout.
- **Missing W3C `traceparent` Propagation (`P2`/`P1`)**: Producing or consuming Pulsar/Kafka batches without per-message trace context extraction (never bind an entire message batch to a single parent span).
- **Java 21 Virtual Thread Pinning & `ThreadLocal` Bloat (`P1`/`P2`)**: Holding `synchronized` monitor locks across blocking socket, JDBC, or file I/O on virtual threads pins carrier threads on Java 21–23 (use `ReentrantLock` for blocking guards); avoid pooling virtual threads in fixed-size pools or storing heavy mutable buffers in per-virtual-thread `ThreadLocal`s.
