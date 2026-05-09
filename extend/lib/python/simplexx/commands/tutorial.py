"""Simplexx++ 'tutorial' command - interactive walkthrough."""

TUTORIAL = r"""

╔══════════════════════════════════════════════════════════════════╗
║                                                                ║
║     ____  _           __        __                             ║
║    / ___/(_)____ ___  / /____   / /___  __  ___  __            ║
║    \__ \/ / __ `__ \/ __/ _ \ / / __ \/ / / / |/_/            ║
║   ___/ / / / / / / / /_/  __/ / /_/ / /_/ />  <              ║
║  /____/_/_/ /_/ /_/\__/\___/_/\__,_/\__,_/_/|_|              ║
║                                                                ║
║              Simplexx++ Tutorial                               ║
║         BDE project management with vcpkg                      ║
║                                                                ║
╚══════════════════════════════════════════════════════════════════╝


 Step 0  ──  Prerequisites
 ═════════════════════════

 Before you start, make sure you have:

   • bde-tools     ── this repository (provides bbs_build, bbs_build_env)
   • C++ compiler  ── GCC 12+, Clang 16+, or MSVC 2022+
   • CMake 3.24+   ── https://cmake.org
   • Ninja          ── recommended build generator (apt install ninja-build)
   • Git            ── for vcpkg bootstrap and project version control

 You also need vcpkg. If you don't have it, Simplexx++ can bootstrap
 it for you (see Step 1).


 Step 1  ──  Bootstrap vcpkg
 ═══════════════════════════

     ┌─────────────────────────────────────────────┐
     │  $ simplexx++ vcpkg bootstrap                │
     │                                               │
     │  Cloning vcpkg to ~/.simplexx/vcpkg...       │
     │  Bootstrapping vcpkg...                       │
     │  vcpkg bootstrapped at: ~/.simplexx/vcpkg      │
     └─────────────────────────────────────────────┘

 This installs vcpkg to  ~/.simplexx/vcpkg  and remembers it in the
 global config.  You only do this once.

 If you already have vcpkg installed elsewhere, set VCPKG_ROOT:

     $ export VCPKG_ROOT=/path/to/your/vcpkg


 Step 2  ──  Create Your First Library
 ═════════════════════════════════════

 Create a standalone BDE-style library project:

     $ simplexx++ new mylib

 This generates:

     mylib/
     ├── CMakeLists.txt          ◄── top-level project
     ├── vcpkg.json               ◄── vcpkg manifest
     ├── mylib/                   ◄── UOR (Unit Of Release)
     │   ├── CMakeLists.txt       ◄── BDE build integration
     │   ├── mylib.h             ◄── component header
     │   ├── mylib.cpp            ◄── component implementation
     │   ├── mylib.t.cpp          ◄── component test driver
     │   └── package/
     │       ├── mylib.mem        ◄── component list
     │       ├── mylib.dep        ◄── package dependencies
     │       └── mylib.t.dep      ◄── test dependencies
     └── .simplexx/
         ├── project.json         ◄── project config
         ├── env.sh               ◄── environment helper
         └── env.ps1              ◄── environment helper (PowerShell)


 Step 3  ──  The Build Workflow
 ══════════════════════════════

 Simplexx++ wraps BDE's bbs_build tools so you don't need to manually
 source environment variables.  The workflow is:

     ┌─────────┐     ┌────────────┐     ┌─────────┐     ┌──────────┐
     │ env set │────►│ configure  │────►│  build  │────►│   test   │
     └─────────┘     └────────────┘     └─────────┘     └──────────┘
       caches            cmake             ninja         ctest / run
     UFID+profile     configure           compile        tests

 Step by step:

     $ cd mylib
     $ simplexx++ env set              # compute & cache BDE environment
     $ simplexx++ configure            # run cmake via bbs_build
     $ simplexx++ build                 # compile via bbs_build
     $ simplexx++ test                 # run tests via bbs_build

 You can override UFID or profile:

     $ simplexx++ env set -u opt_64_cpp23 -p gcc-13


 Step 4  ──  Create a Raylib Application
 ═══════════════════════════════════════

 Now let's build a real application that uses raylib.  Simplexx++
 creates the project skeleton and vcpkg manifest; you add the game
 code.

 Create the project:

     $ simplexx++ new mygame --type application --vcpkg-deps raylib

 This generates:

     mygame/
     ├── CMakeLists.txt          ◄── top-level project
     ├── vcpkg.json               ◄── includes raylib dependency
     ├── mygame/
     │   ├── CMakeLists.txt       ◄── add_executable() + bbs_setup_target_uor
     │   ├── mygame.m.cpp         ◄── main entry point   ★
     │   └── package/
     │       ├── mygame.mem       ◄── empty (BDE convention for apps)
     │       ├── mygame.dep
     │       └── mygame.t.dep
     └── .simplexx/
         ├── project.json         ◄──  "is_application": true
         ├── env.sh
         └── env.ps1

 Note the differences from a library project:
   • .m.cpp replaces .h/.cpp/.t.cpp  (app code goes in .m.cpp)
   • .mem is empty  (.m.cpp is auto-detected as MAIN_SOURCE)
   • add_executable() has no source arguments (BDE adds them)

  ★  Edit mygame/mygame.m.cpp  — replace the placeholder with raylib code:

     // mygame.m.cpp - Raylib game entry point
     #include "raylib.h"
     #include <iostream>

     int main(void)
     {
         InitWindow(800, 450, "Simplexx++ Raylib Example");
         SetTargetFPS(60);

         while (!WindowShouldClose()) {
             BeginDrawing();
             ClearBackground(RAYWHITE);
             DrawText("Hello from Simplexx++!", 190, 200, 20, LIGHTGRAY);
             EndDrawing();
         }

         CloseWindow();
         return 0;
     }

  ★  Edit mygame/mygame/CMakeLists.txt  — add raylib to link libraries:

     find_package(BdeBuildSystem REQUIRED)

     set(target mygame)

     add_executable(${target})
     bbs_setup_target_uor(${target})

     find_package(raylib REQUIRED)
     target_link_libraries(${target} PRIVATE raylib)


 Step 5  ──  Build & Run the Application
 ═══════════════════════════════════════

     $ cd mygame
     $ simplexx++ env set
     $ simplexx++ configure

     ┌──────────────────────────────────────────────────────────┐
     │  Configuring project...                                  │
     │    UFID:      dbg_64_cpp23                               │
     │    UPLID:     linux-clang16-x86_64                       │
     │    Toolchain: .simplexx/toolchain.cmake (vcpkg chained)  │
     │                                                          │
     │  vcpkg will install raylib automatically during configure │
     └──────────────────────────────────────────────────────────┘

     $ simplexx++ build

     ┌─────────────────────────────────┐
     │  Building project...             │
     │    UFID: dbg_64_cpp23           │
     │  [================================] 100% │
     └─────────────────────────────────┘

 To run your application:

     $ ./_build/<ufid>/mygame/mygame

 For example, with UFID dbg_64_cpp23:

     $ ./_build/dbg_64_cpp23/mygame/mygame

     ┌─────────────────────────────────────────┐
     │  ╔══════════════════════╗               │
     │  ║  Hello from          ║               │
     │  ║  Simplexx++!          ║               │
     │  ╚══════════════════════╝               │
     │                                         │
     │  (raylib window opens with greeting)    │
     └─────────────────────────────────────────┘


 Step 6  ──  Managing Dependencies
 ════════════════════════════════

 Add more vcpkg dependencies at any time:

     $ simplexx++ vcpkg add fmt spdlog        # add to vcpkg.json
     $ simplexx++ vcpkg remove spdlog          # remove from vcpkg.json
     $ simplexx++ vcpkg install               # install all deps

 Inspect project state:

     $ simplexx++ status                       # list all projects
     $ simplexx++ vcpkg info                   # show vcpkg config
     $ simplexx++ env show                     # show cached UFID/profile

 Manage components, packages, and internal deps:

     $ simplexx++ manage add component mygame window    # new component
     $ simplexx++ manage add package mygame graphics     # new package
     $ simplexx++ manage add dep mygame fmt              # add dependency
     $ simplexx++ manage list                           # show structure
     $ simplexx++ manage info                            # detailed info


 Quick Reference
 ═══════════════

  Command                     Description
  ─────────────────────────────────────────────────────────────
  simplexx++ new NAME         Create a new BDE-style project
      --type application      ... as executable (has main())
      --type library           ... as static library (default)
      --vcpkg-deps FMT RAYLIB ... declare vcpkg dependencies
      -p PKG1 PKG2            ... create multiple packages
  simplexx++ env set           Cache BDE build environment
  simplexx++ env show          Show cached environment info
  simplexx++ env list          List available compiler profiles
  simplexx++ env shell         Print eval-able shell exports
  simplexx++ configure         Configure project (cmake)
  simplexx++ build             Build project (ninja/make)
  simplexx++ test              Run tests
  simplexx++ install           Install project
  simplexx++ vcpkg bootstrap   Install vcpkg to ~/.simplexx/
  simplexx++ vcpkg add PKG     Add vcpkg dependency
  simplexx++ vcpkg remove PKG  Remove vcpkg dependency
  simplexx++ vcpkg install      Install project dependencies
  simplexx++ vcpkg info        Show vcpkg configuration
  simplexx++ manage ...         Manage components & packages
  simplexx++ status             Show all known projects
  simplexx++ config             Get/set global configuration
  simplexx++ tutorial           Show this tutorial

  UFID Format:  <buildtype>_<bitness>_<standard>
                Examples: dbg_64_cpp23, opt_64_cpp20

 Happy coding with Simplexx++ and BDE!
"""


def setup_parser(parser):
    parser.add_argument(
        "--step",
        type=int,
        help="Jump to a specific step number (0-6)",
    )


def run(args):
    print(TUTORIAL)