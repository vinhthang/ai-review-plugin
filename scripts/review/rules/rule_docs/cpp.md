#### C++ Review Principles
> Favor precision over recall: report only real lifetime, UB, concurrency, ownership, or API defects introduced in the changed code and verified in surrounding callers. Respect repository-local `.clang-format`, `.clang-tidy`, and CMake/Meson warning flags first; treat UB, memory safety, and concurrency bugs as P0/P1 blocking and idiom polish as P2 advisory.

Before flagging non-local ownership, lifetime, or threading issues, inspect callers, destructors, and lock scopes via `read_file` and repository search (`rg` / `ast-grep` / `codegraph_*`). Do not duplicate formatting or warning diagnostics already emitted by `clang-tidy` or `cppcheck` unless the diff causes a concrete runtime consequence.

#### Lifetime, Ownership & Dangling Views
- **Dangling non-owning views (`P0`/`P1`)**: Returning or storing `std::string_view`, `std::span`, or `const T&` bound to a temporary (`std::string`, function return value, concatenated expression) or a short-lived local buffer causes use-after-free.
- **Container iterator/reference invalidation (`P1`)**: Holding iterators, pointers, or references across `std::vector::push_back`/`emplace_back`/`erase`/`rehash`, or mutating `std::unordered_map` while iterating.
- **RAII & Rule of 0 / 3 / 5 (`P1`)**: Classes owning raw pointers, file descriptors, or C handles (`fopen`, `malloc`, OS handles) without custom destructor + deleted/implemented copy/move operations (or `std::unique_ptr` with custom deleter); polymorphic base classes missing a `virtual` (or `protected` non-virtual) destructor when deleted through base pointers.
- **Do not report** raw non-owning observer pointers (`T*`) or `std::string_view`/`std::span` parameters when lifetime strictly outlives the synchronous call.

#### Undefined Behavior, Bounds & Numeric Conversions
- **Out-of-bounds & unchecked spans (`P0`/`P1`)**: Indexing C arrays, `std::vector`, or `std::span` with unvalidated sizes, off-by-one loops, or `memcpy`/`memmove` with null/overlapping/oversized byte counts.
- **Signed/unsigned narrowing & overflow (`P1`)**: Comparing signed `int` with `size_t`, implicit narrowing (`size_t` -> `int`/`uint32_t`), signed integer overflow (UB), shifting negative values or by `>=` bit width, or `std::atoi` on untrusted input instead of `std::from_chars`.
- **Strict aliasing & uninitialized reads (`P1`)**: Type-punning via `reinterpret_cast<T*>` instead of `std::bit_cast` / `std::memcpy`, uninitialized class/struct members read before assignment, or dereferencing `std::optional` (`*opt` / `.value()`) without checking `has_value()`.

#### Concurrency & Synchronization
- **Lock ordering & guard lifetime (`P1`)**: Acquiring multiple mutexes in inconsistent order across paths (use `std::scoped_lock(m1, m2)`), holding locks across blocking I/O or user callbacks, or constructing an unnamed lock guard (`std::lock_guard<std::mutex>(m);`) that immediately destructs.
- **Condition variables & atomics (`P1`)**: `cv.wait(lock)` without a predicate loop (spurious wakeups / missed notifications), or unsynchronized concurrent read/write on non-atomic shared state.
- **Do not report** local stack state or single-threaded components without evidence of concurrent access.

#### Modern C++17/20 & CppCoreGuidelines Conventions
- **Value passing, `const` & error contracts (`P2`)**: Mark non-mutating member functions `const`; pass read-only non-trivial types by `const T&` (or `std::string_view`/`std::span` for contiguous views); avoid `catch (...)` that swallows exceptions silently without logging/rethrowing or `noexcept` violations that call `std::terminate`.
- **Dead code & spelling (`P2`)**: Flag unreachable branches, unread locals, and declaration-site identifier typos only in changed hunks.
