# Simplexx++ — BDE Project Management with vcpkg

Simplexx++ is a CLI tool that extends the [Bloomberg BDE build system](https://github.com/bloomberg/bde-tools) with project management, vcpkg integration, and simplified flat build commands. It sits in the `extend/` directory of bde-tools and does **not** modify any BDE library files.

```
simplexx++ new myapp --type application --vcpkg-deps raylib
simplexx++ env set
simplexx++ configure
simplexx++ build
```

---

## Motivation

> As a junior C++ developer attending industry conferences, I kept returning to
> the same question: could BDE's physical architecture — its component hierarchy,
> levelizable dependencies, and metadata-driven build — solve the file-level
> chaos I struggled with in everyday projects? The more I examined my own
> workflow, the clearer it became that the **real limitation is not the tools,
> but ourselves**. Without architectural guardrails, a developer is left swimming
> in an open sea — no prescribed direction, no structure, no built-in guidance.
> Eventually, fatigue sets in and the project structure degrades into entropy.
>
> BDE provides a proven, battle-tested solution to these problems, but its
> adoption requires understanding a substantial body of conventions, metadata
> formats, and build-system internals. **Simplexx++ is my attempt to bridge that
> gap** — to wrap the BDE architecture and BBS build system into a monolithic
> project manager that handles scaffolding, environment, build orchestration,
> and dependency management (including vcpkg integration) so that the developer
> can focus on **writing code, not managing infrastructure.**
>
> — _Tommy, creator of Simplexx++_

---

## Quick Start

```bash
# Bootstrap vcpkg (one-time setup)
simplexx++ vcpkg bootstrap

# Create a project
simplexx++ new mylib
cd mylib

# Build and test
simplexx++ env set
simplexx++ configure
simplexx++ build
simplexx++ test
```

---

## Commands

Simplexx++ provides flat CLI commands (no nesting):

| Command     | Description                                                   |
| ----------- | ------------------------------------------------------------- |
| `new`       | Create a new BDE-style project (library or application)       |
| `env set`   | Compute and cache BDE build environment (UFID + profile)      |
| `env show`  | Show cached environment info                                  |
| `env list`  | List available compiler profiles                              |
| `env shell` | Print eval-able shell exports                                 |
| `configure` | Configure project (wraps `bbs_build configure`)               |
| `build`     | Build project (wraps `bbs_build build`)                       |
| `test`      | Run tests (wraps `bbs_build --tests run`)                     |
| `install`   | Install project (wraps `bbs_build install`)                   |
| `vcpkg`     | Manage vcpkg dependencies (bootstrap/add/remove/install/info) |
| `manage`    | Manage project components, packages, and dependencies         |
| `status`    | Show global state of all Simplexx++ projects                  |
| `config`    | Get or set global configuration                               |
| `tutorial`  | Show step-by-step walkthrough with ASCII art                  |

### The `new` command

```
simplexx++ new NAME [standard] [options]

Options:
  --type library|application   Project type (default: library)
  --vcpkg-deps PKG [PKG ...]   vcpkg dependencies to add
  -p PKG [PKG ...]             Package names (creates a package group)
  -d DIR                       Output directory
  --no-git                     Skip git initialization
  --workspace                  Create a workspace project
```

**Project types:**

- **library** — Standard BDE static library with component `.h`/`.cpp`/`.t.cpp` triad
- **application** — Executable with `.m.cpp` main entry point (empty `.mem`, no component files, `add_executable`)

### The `vcpkg` command

```
simplexx++ vcpkg bootstrap             Install vcpkg to ~/.simplexx/vcpkg
simplexx++ vcpkg add PKG [PKG ...]     Add vcpkg dependencies
simplexx++ vcpkg remove PKG [PKG ...]  Remove vcpkg dependencies
simplexx++ vcpkg install               Install project dependencies
simplexx++ vcpkg list                  List installed packages
simplexx++ vcpkg info                  Show vcpkg configuration
```

### The `manage` command

```
simplexx++ manage add component NAME     Add a component to a package
simplexx++ manage add package NAME       Add a new package (creates group)
simplexx++ manage add dep NAME           Add a dependency
simplexx++ manage remove component NAME  Remove a component
simplexx++ manage remove package NAME    Remove a package
simplexx++ manage remove dep NAME        Remove a dependency
simplexx++ manage list packages          List packages
simplexx++ manage list components        List components
simplexx++ manage list deps              List dependencies
simplexx++ manage info                   Show project information
simplexx++ manage promote                Convert standalone → package group
```

### The `tutorial` command

```
simplexx++ tutorial
```

Prints a complete step-by-step walkthrough with ASCII art, covering:

- Prerequisites (compiler, CMake, Ninja, vcpkg)
- Bootstrapping vcpkg
- Creating a library project
- The build workflow (env set → configure → build → test)
- Creating a raylib application
- Building and running the application
- Managing dependencies

---

## Project Types

### Library (default)

```
mylib/
├── CMakeLists.txt               Top-level project
├── vcpkg.json                   vcpkg manifest
├── mylib/                       UOR (Unit Of Release)
│   ├── CMakeLists.txt           add_library + bbs_setup_target_uor
│   ├── mylib.h                  Component header
│   ├── mylib.cpp                Component implementation
│   ├── mylib.t.cpp              Component test driver
│   └── package/
│       ├── mylib.mem            Component list
│       ├── mylib.dep            Dependencies
│       └── mylib.t.dep          Test-only dependencies
└── .simplexx/
    ├── project.json             Project config
    ├── env.sh                   Environment helper
    └── env.ps1                  PowerShell environment helper
```

### Application

```
myapp/
├── CMakeLists.txt               Top-level project
├── vcpkg.json                   vcpkg manifest
├── myapp/                       UOR
│   ├── CMakeLists.txt           add_executable + bbs_setup_target_uor
│   ├── myapp.m.cpp              Main entry point (auto-detected as MAIN_SOURCE)
│   └── package/
│       ├── myapp.mem            EMPTY (BDE convention for apps)
│       ├── myapp.dep            Dependencies
│       └── myapp.t.dep          Test-only dependencies
└── .simplexx/
    ├── project.json             "is_application": true
    ├── env.sh
    └── env.ps1
```

Key differences from a library:

- `.m.cpp` replaces `.h`/`.cpp`/`.t.cpp` — all app code goes in `.m.cpp`
- `.mem` is **empty** — `.m.cpp` is auto-detected by BDE as `MAIN_SOURCE`
- `add_executable(${target})` — no source arguments (BDE adds them via `target_sources`)
- No component `.t.cpp` — prevents circular dependency between `{target}.t` and `{target}_lib.t`

### Package Group

```
mygroup/
├── CMakeLists.txt               Top-level project
├── vcpkg.json
├── mygroup/                     UOR
│   ├── group/
│   │   └── mygroup.mem          Lists packages
│   ├── core/                    First package subdirectory
│   │   ├── core.h / core.cpp / core.t.cpp
│   │   └── package/ (core.mem, core.dep, core.t.dep)
│   ├── util/                    Second package
│   └── io/                     Third package
└── .simplexx/
```

---

## Build Workflow

```
  ┌─────────┐     ┌────────────┐     ┌─────────┐     ┌──────────┐
  │ env set │────►│ configure  │────►│  build  │────►│   test   │
  └─────────┘     └────────────┘     └─────────┘     └──────────┘
    caches            cmake             ninja         ctest / run
  UFID+profile     configure           compile        tests
```

Simplexx++ wraps BDE's `bbs_build` and `bbs_build_env` tools so you don't need to manually source environment variables.

Steps:

1. **`simplexx++ env set`** — computes UFID/profile via `bbs_build_env` and caches them
2. **`simplexx++ configure`** — runs CMake via `bbs_build configure` with cached env
3. **`simplexx++ build`** — compiles via `bbs_build build`
4. **`simplexx++ test`** — runs tests via `bbs_build build --tests run`

---

## vcpkg Integration

Simplexx++ integrates vcpkg through **toolchain chaining**:

```
vcpkg_toolchain.cmake
    └─ set(VCPKG_CHAINLOAD_TOOLCHAIN_FILE "<BDE toolchain>")
        └─ include("<vcpkg/scripts/buildsystems/vcpkg.cmake>")
```

- vcpkg dependencies go into `vcpkg.json` and `CMakeLists.txt` (`find_package` + `target_link_libraries`), **NOT** BDE `.dep` files
- The chained toolchain is generated at `.simplexx/toolchain.cmake`
- `VCPKG_MANIFEST_MODE=ON` is passed to CMake automatically when vcpkg deps exist

---

## Architecture

```
extend/
├── bin/
│   ├── simplexx++               Shell wrapper
│   └── simplexx++.py            Python entry point
├── lib/python/simplexx/
│   ├── cli.py                   CLI dispatcher (argparse)
│   ├── state.py                 Global state (~/.simplexx/)
│   ├── project.py               Project creation and scaffolding
│   ├── bbs_bridge.py            Subprocess bridge to bbs_build/bbs_build_env
│   ├── env_manager.py           Environment caching and management
│   ├── bde_compat.py            CPP standard → UFID mapping
│   ├── vcpkg.py                 vcpkg integration (bootstrap, toolchain)
│   └── commands/
│       ├── __init__.py
│       ├── new.py               Project creation command
│       ├── configure.py         Configure command
│       ├── build_cmd.py         Build command
│       ├── test.py              Test command
│       ├── install.py           Install command
│       ├── env.py               Environment management command
│       ├── status.py            Project status command
│       ├── config.py            Global config command
│       ├── vcpkg.py             vcpkg management command
│       ├── manage.py            Component/package/dep management
│       └── tutorial.py          Step-by-step tutorial
└── share/
```

Key design decisions:

- **No BDE library modifications** — Simplexx++ operates entirely in `extend/`
- **Full compatibility** with `bbs_env` and the BDE builder
- **Flat CLI commands** — `simplexx++ build`, not `simplexx++ build build`
- **UFID format**: `dbg_64_cpp23` = `buildType_bitness_standard`

---

## Standalone vs Package Group

BDE supports two library layouts:

**Standalone package** — a single package at the UOR root:

```
uor_dir/package/pkg.mem
uor_dir/pkg.h, pkg.cpp, pkg.t.cpp
```

**Package group** — multiple packages in subdirectories:

```
uor_dir/group/group.mem          (lists all packages)
uor_dir/core/package/core.mem
uor_dir/util/package/util.mem
```

Use `simplexx++ manage promote` to convert standalone → package group.
Use `simplexx++ new NAME -p pkg1 pkg2` to create a group from the start.

---

## Application Type Details

- `.m.cpp` is auto-detected by BDE as `MAIN_SOURCE` — no need to list it anywhere
- Empty `.mem` is the BDE convention for application packages
- `bbs_setup_target_uor(${target})` creates a companion library (`${target}_lib`) that holds all component sources
- The executable (`${target}`) gets only the `.m.cpp` and links `PRIVATE` to the companion library
- Tests are configured against the companion library (`${target}_lib.t`), not the executable
- Package group executables are **not** supported by BDE (`bbs_setup_target_uor` will error)

---

## UFID Reference

UFID (Unified Build ID) format: `<buildtype>_<bitness>_<standard>`

| Component | Values                                                        |
| --------- | ------------------------------------------------------------- |
| buildtype | `dbg` (debug), `opt` (optimized), `safe`, `safe2`, etc.       |
| bitness   | `64` or `32`                                                  |
| standard  | `cpp03`, `cpp11`, `cpp14`, `cpp17`, `cpp20`, `cpp23`, `cpp26` |

Example: `dbg_64_cpp23`

View available compiler profiles:

```bash
simplexx++ env list
```
