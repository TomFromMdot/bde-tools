# BDE Alignment Checklist & Simplexx++ Roadmap

> **Purpose:** Assess how well Simplexx++ (`extend/`) integrates with Bloomberg's
> BDE architecture — the package-component hierarchy, physical design principles,
> coding standards, and build system. Identify gaps, plan remediation, and chart
> a future direction.
>
> **Sources:**
> - [BDE C++ Coding Standards](https://bloomberg.github.io/bde/knowledge_base/coding_standards.html)
> - [BDE-Style Repository Layout](https://bloomberg.github.io/bde-tools/bbs/reference/bde_repo_layout.html)
> - [BDE Build System Overview](https://bloomberg.github.io/bde-tools/bbs/reference/overview.html)
> - [BDE White Papers](https://bloomberg.github.io/bde/white_papers/index.html)
> - [Large-Scale C++ Software Design](http://www.amazon.com/Large-Scale-Software-Design-John-Lakos/dp/0201633620) (Lakos)

---

## Compliance Scale

Each item is rated on this scale:

| Level | Meaning |
|---|---|
| **Not supported** | Simplexx++ has no capability for this |
| **Partial** | Simplexx++ has basic support but doesn't fully conform |
| **Full** | Simplexx++ output matches BDE requirements |
| **Idiomatic** | Simplexx++ output follows BDE best practices, not just requirements |

---

## 1. Physical Layout & Naming

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 1.1 | UOR is either a package group or a standalone package (Rule 2.1.1) | **Full** | `new` creates UOR directory with proper structure |
| 1.2 | Package group name == 3-letter unique mnemonic (Rule 2.1.2) | **Not supported** | Simplexx++ allows arbitrary names; doesn't enforce 3-letter rule |
| 1.3 | Package name = group name + 1-3 letter mnemonic (Rule 2.1.3) | **Not supported** | No naming convention enforcement |
| 1.4 | Standalone package prefix: `m_` (application), `a_` (adapter) (Rule 2.2.2) | **Not supported** | Standalone packages get no prefix |
| 1.5 | Application `.mem` is empty; `.m.cpp` auto-detected as MAIN_SOURCE | **Full** | Fixed in recent commit |
| 1.6 | Component name = `packagename_componentname` (Rule 3.1.3) | **Partial** | Component name = package name only (e.g., `mylib` not `mylib_component`) |
| 1.7 | Component triad: `.h` + `.cpp` + `.t.cpp` (Rule 3.1.4) | **Full** | All three files generated for libraries |
| 1.8 | Globally unique component names (Rule 3.1.3) | **Partial** | No registry or uniqueness check |
| 1.9 | Physical directories: `groups/`, `standalone/`, `applications/` | **Partial** | Simplexx++ puts UOR at project root, not in groups/standalone/applications subdirectory |
| 1.10 | Third-party packages in `thirdparty/` | **Not supported** | No third-party package metadata creation |

### Commentary

Simplexx++ prioritizes simplicity over strict naming conventions. A junior
developer can create `myapp` without worrying about `m_` prefixes or 3-letter
group mnemonics. This is both a strength (low barrier to entry) and a gap
(incompatible with enterprise BDE repositories).

**Recommendation:** Add optional `--bde-compliant-names` flag that enforces
proper prefixes and 3-letter group names. Keep the default lenient for
learning/experimentation.

---

## 2. Metadata (.mem, .dep, .t.dep)

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 2.1 | `.mem` lists member components or packages | **Full** | Generated with proper format |
| 2.2 | `.dep` lists allowed dependencies | **Full** | Generated with package/vcpkg deps |
| 2.3 | `.t.dep` lists test-only dependencies | **Full** | Generated with skeleton |
| 2.4 | Vcpkg deps go to CMakeLists.txt NOT .dep (B1 fix) | **Full** | Correctly bypasses BDE `.dep` for vcpkg |
| 2.5 | Package dep file only references intra-group packages (not external UORs) | **Partial** | Generated correctly for intra-group deps; vcpkg deps handled via CMake not `.dep` |
| 2.6 | Group `.dep` references external package groups | **Partial** | Generated but minimal |
| 2.7 | Application `.dep` lists library dependencies | **Full** | Generated from vcpkg deps |

### Commentary

Metadata generation is one of Simplexx++'s strongest areas. The `.mem`,
`.dep`, and `.t.dep` files are correctly formatted and placed. The main gap
is the lack of proper inter-UOR dependency resolution — if a project depends
on an external BDE library, that should be reflected in the `.dep` file
(rather than just CMake `find_package`).

---

## 3. Component Structure (.h / .cpp / .t.cpp)

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 3.1 | Header prologue: filename + `-*-C++-*-` at column 79 (Rule 4.2) | **Partial** | Simple comment header present, but no language tag at column 79 |
| 3.2 | Include guard: `INCLUDED_COMPONENTNAME` (Rule 4.2.3) | **Partial** | Uses `COMPONENTNAME_H` instead of `INCLUDED_COMPONENTNAME` |
| 3.3 | Namespace: `BloombergLP::packagename` (Rule 3.3) | **Partial** | Uses only `namespace packagename` — missing `BloombergLP` outer namespace |
| 3.4 | `using namespace` only in test drivers and `.m.cpp` (Rule 3.3.5) | **Full** | Not used in production headers/sources |
| 3.5 | Include directives use angle brackets only (Rule 4.3.4) | **Partial** | Generated code uses angle brackets correctly, but relative includes may appear |
| 3.6 | Include groups: same package → other packages → system (Rule 4.3.5) | **Partial** | Not organized into groups |
| 3.7 | No forward declarations across packages (Rule 4.4.3) | **N/A** | Generated code doesn't use forward declarations |
| 3.8 | Inline definitions section in header (Rule 4.5) | **Not supported** | No INLINE DEFINITIONS section generated |
| 3.9 | Epilogue with copyright notice (Rule 4.6) | **Partial** | No copyright notice in generated files |
| 3.10 | `.cpp` includes own `.h` as first line of code (Rule 5.5) | **Partial** | Generated correctly, but not strictly "first substantive line" |
| 3.11 | Implementation notes in `.cpp` (Rule 5.4) | **Not supported** | No implementation notes section |
| 3.12 | Local definitions in anonymous namespace (Rule 3.2.5) | **Not supported** | Generated code has no local definitions |
| 3.13 | Class sections: TYPES, DATA, FRIENDS, CREATORS, MANIPULATORS, ACCESSORS (Rule 6.2) | **Partial** | Minimal class with `public:` only — no categorized sections |
| 3.14 | Data member naming: `d_` for non-static, `s_` for static, `_p` for pointers (Rule 6.5.3) | **Not supported** | Generated classes have no data members |
| 3.15 | Allocator data member named `d_allocator_p` placed last (Rule 6.5.4) | **Not supported** | No allocator awareness in generated code |
| 3.16 | `protected:` discouraged; only `public:` and `private:` (Rule 6.2.1) | **Full** | Generated code uses only `public:` |
| 3.17 | Component-level documentation: @PURPOSE, @CLASS, @USAGE, @THROWS, @MT_SAFETY (Rule 8) | **Not supported** | Generated comments are minimal |
| 3.18 | Class nomenclature: thread safety section (Rule 9.2) | **Not supported** | No thread safety documentation |
| 3.19 | Exception safety documentation (Rule 9.3) | **Not supported** | No exception safety documentation |

### Commentary

This is the biggest gap. BDE has extremely detailed requirements for component
structure — from namespace conventions through documentation sections to
class layout. Simplexx++ generated code would not pass a BDE code review.

However, this level of rigor is **intentional** — the generated code is
a *starting scaffold*, not a production artifact. The question is whether
Simplexx++ should produce "BDE-ready" scaffolds or "learning-friendly"
ones. Currently it prioritizes the latter.

**Design tension:** The full BDE component structure has ~40 lines of
boilerplate before any actual code. For a junior developer creating a
10-line component, this is overwhelming. We need different scaffolding
templates for "learning mode" vs "production mode."

---

## 4. Build System Integration (CMake)

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 4.1 | `find_package(BdeBuildSystem REQUIRED)` | **Full** | Correctly generated |
| 4.2 | `add_library(${target} STATIC)` before `bbs_setup_target_uor` | **Full** | Correct order established empirically |
| 4.3 | `add_executable(${target})` without sources for apps | **Full** | Fixed in recent commit |
| 4.4 | `bbs_setup_target_uor` auto-discovers `.m.cpp` as MAIN_SOURCE | **Full** | Verified end-to-end |
| 4.5 | Top-level CMakeLists.txt with `add_subdirectory(uor)` | **Full** | Generated correctly |
| 4.6 | `enable_testing()` before `add_subdirectory` | **Full** | Generated correctly |
| 4.7 | CMake flag: `-DVCPKG_MANIFEST_MODE=ON` for vcpkg projects | **Full** | Passed when vcpkg deps exist |
| 4.8 | CMake flag: `-DCMAKE_TOOLCHAIN_FILE=...` for vcpkg chaining | **Full** | Chaining logic works |
| 4.9 | UFID flags fully mapped (safe, safe2, asan, msan, tsan, ubsan, fuzz, pic, etc.) | **Partial** | Only `dbg`/`opt`, `64`, `cppXX` flags mapped |
| 4.10 | UPLID auto-detection via `bbs_build_env` | **Full** | Delegated to BBS |
| 4.11 | Ninja / Unix Makefiles generator selection | **Full** | Defaults to Ninja |

### Commentary

Build system integration is solid. The CMake scaffolding correctly follows
BDE conventions. The main gap is UFID flag coverage — Simplexx++ simplifies
UFID to just `buildtype_bitness_standard`, missing many useful flags like
`safe` (assertions), `asan` (address sanitizer), `pic` (position-independent
code), etc. The UFID should be treated as composable flags, not a fixed
triple.

---

## 5. Application Support (.m.cpp)

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 5.1 | `.m.cpp` contains only `#include`, `main()`, and internal-linkage entities (Rule 2.2.4) | **Full** | Generated `.m.cpp` follows this |
| 5.2 | `.mem` is empty for applications | **Full** | Fixed in recent commit |
| 5.3 | `add_executable(${target})` without `.m.cpp` in arguments | **Full** | Fixed in recent commit |
| 5.4 | Companion library (`${target}_lib`) auto-created by BBS | **Full** | Verified via BBS |
| 5.5 | Application depends on libraries via `.dep` file | **Full** | Generated for vcpkg deps |
| 5.6 | No package group → executable conversion | **Full** | BBS errors correctly on this |

### Commentary

Application support was recently fixed and now matches BDE conventions.
The `.m.cpp` pattern is correctly implemented with empty `.mem` and proper
`add_executable()`.

---

## 6. Package Groups

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 6.1 | Group `.mem` lists member packages | **Full** | Generated correctly |
| 6.2 | Per-package `.mem` lists member components | **Full** | Generated correctly |
| 6.3 | Intra-group dependencies in `.dep` files | **Full** | Correctly generated (e.g., second package depends on first) |
| 6.4 | Group-level `.dep` for external UOR dependencies | **Partial** | Generated but minimal content |
| 6.5 | `bbs_setup_target_uor` handles group → library | **Full** | Verified end-to-end |
| 6.6 | Promote standalone → package group | **Full** | `manage promote` works correctly |

### Commentary

Package group support is comprehensive and correct. The promote flow
(standalone → group) is well-implemented, moving files and creating
metadata properly.

---

## 7. Allocator Awareness

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 7.1 | AA types accept user-supplied allocator on construction | **Not supported** | Generated classes have no allocator plumbing |
| 7.2 | Allocator stored as `d_allocator_p` (last data member) | **Not supported** | No allocator data member |
| 7.3 | `bslma::Allocator` usage for memory management | **Not supported** | Generated code uses bare `new`/`delete` (if any) |
| 7.4 | `bslma::ManagedPtr` for RAII with custom deleters | **Not supported** | No smart pointer usage in generated code |

### Commentary

Allocator awareness is a cornerstone of Bloomberg's C++ ecosystem but is
completely absent from Simplexx++ generated code. This is the single biggest
gap for production readiness.

**Philosophical question:** Should Simplexx++ introduce allocator concepts
early (making them visible to learners) or hide them (reducing cognitive
load)? The BDE white papers argue that "Allocator-Aware" design should be
learned early as it fundamentally changes how C++ code is structured.

---

## 8. Defensive Programming

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 8.1 | Precondition checks via `BSLS_ASSERT` / `BSLS_ASSERT_SAFE` | **Not supported** | No defensive checks in generated code |
| 8.2 | `BSLS_REVIEW` for invariant violations | **Not supported** | No review checks |
| 8.3 | `BSLS_ASSERT_OPT` for always-on checks | **Not supported** | No assertion levels used |
| 8.4 | Contracts documentation in comments | **Not supported** | No precondition/postcondition documentation |

### Commentary

BDE treats defensive programming as essential infrastructure. The `bsls_assert`
component provides an assertion framework with configurable levels
(`OPT` → always on, `DBG` → debug only, `SAFE` → extra checks). Simplexx++
should generate code with at minimum `BSLS_ASSERT_SAFE` guards on public
methods.

---

## 9. Testing

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 9.1 | Test driver with numbered test cases (case 1, 2, 3...) | **Partial** | Generated `.t.cpp` has basic structure but only one case |
| 9.2 | `bslim::TestUtil` ASSERT / ASSERTV macros | **Not supported** | Uses raw `std::exit` and `std::cout` |
| 9.3 | `bslma::TestAllocator` for memory leak detection | **Not supported** | No allocator testing |
| 9.4 | Negative testing via `BSLS_ASSERTTEST` | **Not supported** | No negative test patterns |
| 9.5 | Test case dispatch loop with `while (loop) switch (test)` | **Partial** | Basic dispatch present |
| 9.6 | No `.t.cpp` for application projects (circular dependency) | **Full** | Correctly not generated |

### Commentary

The test driver is functional but rudimentary. BDE test drivers typically
have 10-30+ cases testing different aspects, with `ASSERT`/`ASSERTV` macros
from `bslim_testutil`, allocator test guards, and negative testing.
Simplexx++ generates a single-case test that's sufficient for learning but
not for production.

---

## 10. Documentation Standards

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 10.1 | Component-level `@PURPOSE` section | **Not supported** | No purpose documentation |
| 10.2 | Component-level `@CLASS` section listing all classes | **Not supported** | No class listing |
| 10.3 | Component-level `@USAGE` section with code example | **Not supported** | No usage example |
| 10.4 | Class-level thread safety classification (Rule 9.2) | **Not supported** | No thread safety note |
| 10.5 | Class-level exception safety guarantee (Rule 9.3) | **Not supported** | No exception safety documentation |
| 10.6 | Function-level documentation: what it does, returns, UB (Rule 10) | **Partial** | Basic comments but not full BDE style |
| 10.7 | Inline function documentation in implementation file | **Not supported** | No function-level docs in `.cpp` |
| 10.8 | Markdown markup in documentation (Section 12) | **Not supported** | No Markdown in generated comments |

### Commentary

BDE's documentation standards are rigorous and would be the most intimidating
part for new developers. A single component's header can have 50+ lines of
documentation before any code. Simplexx++ deliberately omits this to keep
scaffolds approachable.

---

## 11. Tooling & CLI Integration

| # | BDE Rule / Convention | Status | Notes |
|---|---|---|---|
| 11.1 | `bbs_build_env` integration for env computation | **Full** | Complete env set/show/shell workflow |
| 11.2 | `bbs_build configure/build/install` integration | **Full** | Flat commands wrapping bbs_build |
| 11.3 | Workspace builds (multiple sub-projects) | **Partial** | `--workspace` flag creates workspace structure |
| 11.4 | UFID override support | **Full** | `-u` flag on configure/build |
| 11.5 | Profile selection | **Full** | `-p` flag and `env list` |
| 11.6 | vcpkg bootstrap & integration | **Full** | `vcpkg bootstrap`, toolchain chaining |
| 11.7 | Component/package CRUD via `manage` | **Full** | Complete add/remove/list workflow |
| 11.8 | Global state tracking | **Full** | `status` command, `~/.simplexx/` state |

### Commentary

The CLI tooling is Simplexx++'s strongest feature. It successfully wraps BBS
complexity behind a clean interface. The `tutorial` command is unique — BDE
itself doesn't have an interactive tutorial, making this a differentiator.

---

## 12. Pedagogical Challenges

This section documents specific aspects of BDE that create learning barriers,
and how Simplexx++ addresses (or should address) them.

### 12.1 Barrier: Boilerplate Overhead

**Problem:** A minimal BDE component requires ~80 lines of documentation,
namespace boilerplate, include guards, and structural scaffolding before
any actual logic.

**Simplexx++ status:** Currently generates ~15 lines of boilerplate — enough
to be valid, minimal enough to not overwhelm.

**Recommendation:** Add `--minimal-docs` (default) and `--full-bde-docs` modes.
The full mode generates proper @PURPOSE, @CLASS, @USAGE, thread safety,
exception safety documentation.

### 12.2 Barrier: Allocator Complexity

**Problem:** BDE's allocator model (`bslma::Allocator`) is a proprietary
concept not found in Standard C++. New developers must learn:
- The allocator protocol
- `BSLMA_ALLOCATOR` macro
- `bslma::ManagedPtr` vs `std::unique_ptr`
- Propagating allocators to members
- Testing with `bslma::TestAllocator`

**Simplexx++ status:** No allocator support whatsoever.

**Recommendation:** Add allocator-aware component template (`--with-allocator`)
that generates proper AA scaffolding with `d_allocator_p`, constructor
allocation, and `bslma::TestAllocator` test patterns.

### 12.3 Barrier: Documentation Rigor

**Problem:** BDE's documentation standards (Rule 8) require complete sentences
with specific @-tags. A 3-method class might need 50 lines of docs.

**Simplexx++ status:** Minimal "///" comments only.

**Recommendation:** Similar to 12.1 — tiered documentation templates.

### 12.4 Barrier: Physical Design Rules

**Problem:** New developers don't naturally think in terms of "acyclic
component dependency graphs" or "levelizable hierarchies." The physical
design rules feel arbitrary.

**Simplexx++ status:** Provides the structure but doesn't explain *why*.

**Recommendation:** Add `--explain` flag to commands that prints a brief
rationale (e.g., "Components are grouped into packages to enforce acyclic
dependencies — this ensures your code can be tested and reused in
isolation.").

### 12.5 Barrier: No Clear "Get Started" Path

**Problem:** BDE documentation assumes you already understand the concepts.
The tree of documentation pages requires knowing what you're looking for.

**Simplexx++ status:** The `tutorial` command directly addresses this.

**Recommendation:** The tutorial is already built. Consider adding
interactive exercises.

### 12.6 Barrier: Defensive Programming Overhead

**Problem:** BSLS_ASSERT, BSLS_REVIEW, and assertion levels add complexity.
A simple getter needs: `BSLS_ASSERT_SAFE(index < d_length);`.

**Simplexx++ status:** Not implemented.

**Recommendation:** Add assertion patterns to generated code in
`--full-bde-docs` mode.

### 12.7 Barrier: Unique Global Naming

**Problem:** The requirement for globally unique component names and 3-letter
package groups is unique to Bloomberg. External developers won't encounter
this elsewhere.

**Simplexx++ status:** Ignored (by design).

**Recommendation:** Keep this lenient by default, but document the convention
for those targeting enterprise BDE repositories.

---

## Roadmap

### Short-term (Next)

| Priority | Item | Area | Effort |
|---|---|---|---|
| P1 | Proper namespace: `BloombergLP::package` | Component Structure | 1 day |
| P1 | Include guard: `INCLUDED_COMPONENTNAME` | Component Structure | 0.5 day |
| P1 | Copyright notice in generated files | Component Structure | 0.5 day |
| P2 | Angle-bracket includes with package prefix | Component Structure | 1 day |
| P2 | Organized include groups (same pkg → other pkgs → system) | Component Structure | 1 day |
| P2 | UFID flag expansion: safe, safe2, asan, pic, etc. | Build System | 2 days |
| P3 | `--full-bde-docs` flag with @PURPOSE, @CLASS, @USAGE | Documentation | 3 days |
| P3 | Test driver with multiple numbered cases | Testing | 2 days |
| P3 | `bslim::TestUtil` ASSERT/ASSERTV in test drivers | Testing | 1 day |

### Medium-term (Next 3-6 months)

| Item | Area | Effort |
|---|---|---|
| Allocator-aware component template | Allocator | 5 days |
| Defensive programming patterns (BSLS_ASSERT_SAFE) | Defensive | 3 days |
| Class sections: TYPES, DATA, CREATORS, MANIPULATORS, ACCESSORS | Component Structure | 3 days |
| Thread safety documentation | Documentation | 2 days |
| Exception safety documentation | Documentation | 1 day |
| `d_` / `s_` / `_p` data member naming conventions | Component Structure | 1 day |
| Headers organized by column 79 formatting conventions | Formatting | 2 days |
| Workspace build improvements (discover sub-projects) | Build System | 3 days |
| `groups/`, `standalone/`, `applications/` directory layout | Physical Layout | 2 days |
| Third-party package metadata support | Physical Layout | 2 days |

### Long-term (6-12 months)

| Item | Area | Effort |
|---|---|---|
| "BDE Lite" mode — simplified scaffolds for learning (current default) | Pedagogy | 1 day (config) |
| "BDE Full" mode — production-ready scaffolds with all conventions | All | 10 days |
| Interactive `new` wizard with guided component creation | CLI | 5 days |
| Dependency graph visualization (`manage deps --graph`) | CLI | 5 days |
| BDE coding standard linter / compliance checker | Tooling | 10 days |
| Migration tool: convert non-BDE project → BDE structure | Tooling | 15 days |
| Pre-made component templates: enum, functor, iterator, protocol | Templates | 5 days |
| `--explain` flag on all commands with pedagogical rationale | Pedagogy | 3 days |
| vcpkg + BDE dependency resolution unified | Build System | 10 days |
| Named component templates (e.g. `manage add component --type=allocator-aware`) | Templates | 5 days |

### Vision Statement

> Simplexx++ should have **two operating modes**:
>
> **Learning Mode** (default) — Minimal boilerplate, lenient naming, `--explain`
> hints, tutorial integration. Goal: get a beginner from zero to a running
> application in under 5 minutes, then teach them BDE concepts one at a time.
>
> **Production Mode** (`--bde-compliant`) — Full BDE coding standard compliance,
> allocator awareness, defensive programming, complete documentation sections,
> proper naming conventions. Goal: generate code that passes BDE code review
> and integrates into enterprise Bloomberg repositories.
>
> The two modes share the same underlying metadata and build integration;
> only the generated component scaffolds differ.

---

## Appendix A: UFID Flag Reference

| UFID Flag | CMake Variable | Simplexx++ | Notes |
|---|---|---|---|
| `dbg` | `CMAKE_BUILD_TYPE=Debug` | ✅ Supported | Default |
| `opt` | `CMAKE_BUILD_TYPE=Release` | ✅ Supported | |
| `opt_dbg` | `CMAKE_BUILD_TYPE=RelWithDebInfo` | ❌ Missing | |
| `64` | `BDE_BUILD_TARGET_64` | ✅ Supported | |
| `32` | `BDE_BUILD_TARGET_32` | ❌ Missing | |
| `cppXX` | `BDE_BUILD_TARGET_CPPXX` | ✅ Supported | Full range: 03-26 |
| `safe` | `BDE_BUILD_TARGET_SAFE` | ❌ Missing | Extra assertions |
| `safe2` | `BDE_BUILD_TARGET_SAFE2` | ❌ Missing | Aggressive assertions |
| `noexc` | `BDE_BUILD_TARGET_NOEXC` | ❌ Missing | No exceptions |
| `nomt` | `BDE_BUILD_TARGET_NOMT` | ❌ Missing | No threading |
| `pic` | `CMAKE_POSITION_INDEPENDENT_CODE` | ❌ Missing | PIC code |
| `asan` | `BDE_BUILD_TARGET_ASAN` | ❌ Missing | Address sanitizer |
| `msan` | `BDE_BUILD_TARGET_MSAN` | ❌ Missing | Memory sanitizer |
| `tsan` | `BDE_BUILD_TARGET_TSAN` | ❌ Missing | Thread sanitizer |
| `ubsan` | `BDE_BUILD_TARGET_UBSAN` | ❌ Missing | UB sanitizer |
| `fuzz` | `BDE_BUILD_TARGET_FUZZ` | ❌ Missing | Fuzz testing |
| `aopt/adbg/asafe/anone` | `BSLS_ASSERT_LEVEL` | ❌ Missing | Assert levels |
| `ropt/rdbg/rsafe/rnone` | `BSLS_REVIEW_LEVEL` | ❌ Missing | Review levels |

## Appendix B: Coding Standard Rules Map

| Section | Rule Count | Simplexx++ Coverage | Priority |
|---|---|---|---|
| §2 Units of Release | 4 rules | 50% (structure) | Medium |
| §3 Components | 24 rules | 30% (most gaps) | High |
| §4 Header Files | 6 subsections | 20% | High |
| §5 Implementation Files | 10 rules | 15% | Medium |
| §6 Class Definitions | 10 subsections | 10% | Medium |
| §7 Method Design | 4 subsections | 0% | Low |
| §8 Component Doc | 3 subsections | 5% | Medium |
| §9 Class Doc | 4 subsections | 0% | Medium |
| §10 Function Doc | 5 subsections | 0% | Low |
| §11 Typography | 7 subsections | 50% (basic formatting) | Low |
| §12 Markup | 4 subsections | 0% | Low |
| §13 Deprecation | 2 rules | N/A | N/A |

---

## Appendix C: Key Decisions Log

| Decision | Rationale |
|---|---|
| Default namespace = `package` not `BloombergLP::package` | Reduces cognitive load for beginners; enterprise users can add `--bde-compliant` |
| Component name = `pkgname` not `pkgname_componentname` | Avoids redundant `_component` suffix; simple is better for scaffolds |
| No allocator awareness by default | AA is a Bloomberg-specific concept; should be opt-in |
| Flat CLI commands (`simplexx++ build`, not `simplexx++ build build`) | Drastically simpler; bbs_build's nesting is a common complaint |
| vcpkg deps in CMakeLists.txt not `.dep` | `.dep` files use pkg-config names which clash with vcpkg; separate concerns |
| `.mem` empty for applications | BDE convention; `.m.cpp` auto-detected as MAIN_SOURCE |
| No `.t.cpp` for applications | Prevents circular dependency between `{app}.t` and `{app}_lib.t` |
