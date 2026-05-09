"""Project creation and scaffolding for Simplexx++.

Creates BDE-style project directories with:
- Proper group/package metadata (.mem, .dep, .t.dep)
- CMakeLists.txt that integrates with BdeBuildSystem
- vcpkg.json for dependency management
- Chained toolchain for vcpkg + BDE integration
- Workspace CMakeLists.txt if needed
"""

import os
import re
from pathlib import Path

from simplexx import bde_compat
from simplexx import state as state_mod
from simplexx import vcpkg as vcpkg_mod


def sanitize_project_name(name):
    """Sanitize a project name to be a valid BDE identifier.

    BDE identifiers should be lowercase, use underscores instead of
    hyphens, and match [a-z][a-z0-9_]*.
    """
    sanitized = name.lower().replace("-", "_")
    sanitized = re.sub(r"[^a-z0-9_]", "_", sanitized)
    if sanitized and sanitized[0].isdigit():
        sanitized = "_" + sanitized
    return sanitized


def create_project(
    project_dir,
    project_name,
    cpp_standard="cpp23",
    packages=None,
    vcpkg_deps=None,
    is_workspace=False,
    is_application=False,
    git_init=True,
):
    """Create a new BDE-style project directory structure.

    Args:
        project_dir: Path where the project should be created.
        project_name: Name of the project (will be sanitized for BDE).
        cpp_standard: BDE UFID standard flag (e.g., 'cpp23').
        packages: Optional list of package names. Defaults to [project_name].
        vcpkg_deps: Optional list of vcpkg dependency strings.
        is_workspace: If True, create a workspace-level CMakeLists.txt.
        is_application: If True, create an executable project (add_executable + .m.cpp).
        git_init: If True, initialize a git repository.

    Returns:
        Path to the created project directory.
    """
    project_dir = Path(project_dir).resolve()
    bde_name = sanitize_project_name(project_name)

    if packages is None:
        packages = [bde_name]

    project_dir.mkdir(parents=True, exist_ok=True)

    uor_dir = project_dir / bde_name
    uor_dir.mkdir(exist_ok=True)

    has_multiple_packages = len(packages) > 1
    if has_multiple_packages:
        _create_group_metadata(uor_dir, bde_name, packages)
    _create_package_directories(uor_dir, bde_name, packages, vcpkg_deps or [], has_multiple_packages, is_application)
    _create_cmakelists(project_dir, bde_name, cpp_standard, is_application)
    _create_vcpkg_manifest(project_dir, bde_name, vcpkg_deps, cpp_standard)
    _create_project_config(
        project_dir, bde_name, cpp_standard, packages, vcpkg_deps, is_application
    )

    if is_application:
        _create_main_source(uor_dir, bde_name, packages[0] if has_multiple_packages else bde_name, vcpkg_deps or [])

    if is_workspace:
        _create_workspace_cmakelists(project_dir)

    if git_init:
        _init_git(project_dir)

    state_mod.register_project(
        name=project_name,
        path=project_dir,
        cpp_standard=cpp_standard,
        packages=packages,
        vcpkg_deps=vcpkg_deps or [],
    )

    return project_dir


def _create_group_metadata(project_dir, bde_name, packages):
    """Create group/ metadata directory with .mem and .dep files."""
    group_dir = project_dir / "group"
    group_dir.mkdir(exist_ok=True)

    (group_dir / f"{bde_name}.mem").write_text(
        "\n".join(packages) + "\n"
    )

    group_dep_path = group_dir / f"{bde_name}.dep"
    if not group_dep_path.exists():
        group_dep_path.write_text(
            f"# Package dependencies for {bde_name}\n"
            f"# Add external dependencies here (pkg-config names)\n"
        )

    group_t_dep_path = group_dir / f"{bde_name}.t.dep"
    if not group_t_dep_path.exists():
        group_t_dep_path.write_text(
            f"# Test-only dependencies for {bde_name}\n"
        )


def _create_package_directories(project_dir, bde_name, packages, vcpkg_deps, has_multiple_packages=True, is_application=False):
    """Create package directories with metadata and skeleton source files.

    For a standalone package (has_multiple_packages=False), the package/
    directory and source files go directly in the UOR root directory.

    For a package group (has_multiple_packages=True), each package gets
    its own subdirectory with package/ metadata.
    """
    first_pkg = packages[0] if packages else None

    for i, pkg_name in enumerate(packages):
        if has_multiple_packages:
            pkg_dir = project_dir / pkg_name
            pkg_dir.mkdir(exist_ok=True)
            pkg_meta_dir = pkg_dir / "package"
            pkg_meta_dir.mkdir(exist_ok=True)
        else:
            pkg_dir = project_dir
            pkg_meta_dir = project_dir / "package"
            pkg_meta_dir.mkdir(exist_ok=True)

        component_name = pkg_name

        if is_application:
            (pkg_meta_dir / f"{pkg_name}.mem").write_text("")
        else:
            (pkg_meta_dir / f"{pkg_name}.mem").write_text(
                f"{component_name}\n"
            )

        pkg_dep_lines = [f"# Dependencies for {pkg_name}"]
        if has_multiple_packages and i > 0:
            pkg_dep_lines.append(first_pkg)
        if pkg_name == first_pkg and vcpkg_deps:
            for dep in vcpkg_deps:
                dep_pc_name = bde_compat.uor_to_pc_name(dep)
                pkg_dep_lines.append(dep_pc_name)
        (pkg_meta_dir / f"{pkg_name}.dep").write_text(
            "\n".join(pkg_dep_lines) + "\n"
        )

        pkg_t_dep_path = pkg_meta_dir / f"{pkg_name}.t.dep"
        if not pkg_t_dep_path.exists():
            pkg_t_dep_path.write_text(
                f"# Test-only dependencies for {pkg_name}\n"
            )

        if not is_application:
            _create_component_files(pkg_dir, pkg_name, component_name)


def _create_component_files(pkg_dir, pkg_name, component_name):
    """Create skeleton source files for a component."""
    header_guard = f"{component_name.upper()}_H"

    (pkg_dir / f"{component_name}.h").write_text(
        f'#ifndef {header_guard}\n'
        f'#define {header_guard}\n'
        f'\n'
        f'// {component_name}\n'
        f'// Component header for {pkg_name}\n'
        f'\n'
        f'namespace {pkg_name} {{\n'
        f'\n'
        f'/// Provide example functionality.\n'
        f'class {component_name.split("_")[-1].capitalize()} {{\n'
        f'  public:\n'
        f'    /// Create a default instance.\n'
        f'    {component_name.split("_")[-1].capitalize()}();\n'
        f'\n'
        f'    /// Destroy this instance.\n'
        f'    ~{component_name.split("_")[-1].capitalize()}();\n'
        f'\n'
        f'    /// Return a greeting message.\n'
        f'    const char* greet() const;\n'
        f'}};\n'
        f'\n'
        f'}}  // close namespace {pkg_name}\n'
        f'\n'
        f'#endif  // {header_guard}\n'
    )

    (pkg_dir / f"{component_name}.cpp").write_text(
        f'#include <{component_name}.h>\n'
        f'\n'
        f'namespace {pkg_name} {{\n'
        f'\n'
        f'{component_name.split("_")[-1].capitalize()}::{component_name.split("_")[-1].capitalize()}()\n'
        f'{{\n'
        f'}}\n'
        f'\n'
        f'{component_name.split("_")[-1].capitalize()}::~{component_name.split("_")[-1].capitalize()}()\n'
        f'{{\n'
        f'}}\n'
        f'\n'
        f'const char* {component_name.split("_")[-1].capitalize()}::greet() const\n'
        f'{{\n'
        f'    return "Hello from {pkg_name}!";\n'
        f'}}\n'
        f'\n'
        f'}}  // close namespace {pkg_name}\n'
    )

    (pkg_dir / f"{component_name}.t.cpp").write_text(
        f'// Test driver for {component_name}\n'
        f'\n'
        f'#include <{component_name}.h>\n'
        f'\n'
        f'#include <cstdlib>\n'
        f'#include <iostream>\n'
        f'\n'
        f'using namespace {pkg_name};\n'
        f'\n'
        f'static void testGreet()\n'
        f'{{\n'
        f'    {component_name.split("_")[-1].capitalize()} obj;\n'
        f'    const char* msg = obj.greet();\n'
        f'    if (msg) {{\n'
        f'        std::cout << "testGreet: OK - " << msg << std::endl;\n'
        f'    }} else {{\n'
        f'        std::cerr << "testGreet: FAIL" << std::endl;\n'
        f'        std::exit(1);\n'
        f'    }}\n'
        f'}}\n'
        f'\n'
        f'int main(int argc, char* argv[])\n'
        f'{{\n'
        f'    int test = 1;\n'
        f'    bool loop = true;\n'
        f'\n'
        f'    while (loop) {{\n'
        f'        switch (test) {{\n'
        f'          case 1: testGreet(); break;\n'
        f'          default: loop = false; break;\n'
        f'        }}\n'
        f'        ++test;\n'
        f'    }}\n'
        f'\n'
        f'    return 0;\n'
        f'}}\n'
    )


def _create_cmakelists(project_dir, bde_name, cpp_standard, is_application=False):
    """Create the project CMakeLists.txt files.

    Creates two CMakeLists.txt files:
    1. Top-level: project() + enable_testing() + add_subdirectory(bde_name)
    2. UOR-level: find_package(BdeBuildSystem) + target setup + bbs_setup_target_uor

    For applications, uses add_executable with a companion library pattern.
    For libraries, uses add_library STATIC.

    This follows the BDE convention documented in create_library.rst.
    """
    ufid = bde_compat.default_ufid(cpp_standard)

    top_level_cmake = f"""\
cmake_minimum_required(VERSION 3.24)
project({bde_name})

enable_testing()

add_subdirectory({bde_name})
"""

    (project_dir / "CMakeLists.txt").write_text(top_level_cmake)

    uor_dir = project_dir / bde_name
    uor_dir.mkdir(exist_ok=True)

    if is_application:
        uor_cmake = f"""\
find_package(BdeBuildSystem REQUIRED)

set(target {bde_name})

add_executable(${{target}})
bbs_setup_target_uor(${{target}})
"""
    else:
        uor_cmake = f"""\
find_package(BdeBuildSystem REQUIRED)

set(target {bde_name})

add_library(${{target}} STATIC)
bbs_setup_target_uor(${{target}})
"""

    (uor_dir / "CMakeLists.txt").write_text(uor_cmake)


def _create_vcpkg_manifest(project_dir, bde_name, vcpkg_deps, cpp_standard):
    """Create vcpkg.json manifest file."""
    vcpkg_mod.write_vcpkg_json(project_dir, bde_name, vcpkg_deps, cpp_standard)


def _create_project_config(
    project_dir, bde_name, cpp_standard, packages, vcpkg_deps, is_application=False
):
    """Create .simplexx project configuration file."""
    config_dir = project_dir / ".simplexx"
    config_dir.mkdir(exist_ok=True)

    import json

    config = {
        "name": bde_name,
        "cpp_standard": cpp_standard,
        "default_ufid": bde_compat.default_ufid(cpp_standard),
        "packages": packages,
        "vcpkg_deps": vcpkg_deps or [],
        "bde_compatible": True,
        "is_application": is_application,
    }

    (config_dir / "project.json").write_text(
        json.dumps(config, indent=2) + "\n"
    )

    env_script = _generate_env_script(bde_name, cpp_standard)
    (config_dir / "env.sh").write_text(env_script)

    env_script_ps = _generate_env_script_ps(bde_name, cpp_standard)
    (config_dir / "env.ps1").write_text(env_script_ps)


def _generate_env_script(bde_name, cpp_standard):
    """Generate a shell script to set up the BDE environment for this project."""
    ufid = bde_compat.default_ufid(cpp_standard)
    return f"""\
# Simplexx++ environment setup for {bde_name}
# Source this file: source .simplexx/env.sh
#
# Alternatively, use bbs_build_env directly:
#   eval $(bbs_build_env -u {ufid})

echo "Simplexx++ project: {bde_name}"
echo "Recommended UFID: {ufid}"
echo ""
echo "To configure this project with BDE:"
echo "  eval $(bbs_build_env -u {ufid} -p <profile>)"
echo "  bbs_build configure"
echo ""
echo "To configure with vcpkg integration:"
echo "  eval $(bbs_build_env -u {ufid} -p <profile>)"
echo "  export VCPKG_ROOT=<path-to-vcpkg>"
echo "  bbs_build configure --cmake-flags=-DVCPKG_ROOT=$VCPKG_ROOT"
"""


def _generate_env_script_ps(bde_name, cpp_standard):
    """Generate a PowerShell script to set up the BDE environment."""
    ufid = bde_compat.default_ufid(cpp_standard)
    return f"""\
# Simplexx++ environment setup for {bde_name}
# Source this file: . .simplexx/env.ps1
#
# Alternatively, use bbs_build_env directly

Write-Host "Simplexx++ project: {bde_name}"
Write-Host "Recommended UFID: {ufid}"
Write-Host ""
Write-Host "To configure this project with BDE:"
Write-Host "  bbs_build_env -u {ufid} -p <profile>"
Write-Host "  bbs_build configure"
"""


def _create_main_source(uor_dir, bde_name, pkg_name, vcpkg_deps):
    """Create the .m.cpp main entry point for an application.

    BDE convention: an executable has a .m.cpp file containing main().
    The .mem file is empty since .m.cpp is auto-detected as MAIN_SOURCE.
    All application logic lives in .m.cpp or in external library dependencies.
    """
    vcpkg_includes = ""
    for dep in vcpkg_deps:
        vcpkg_includes += f"#include <{dep}.h>\n"
    if vcpkg_deps:
        vcpkg_includes += "\n"

    main_src = f"""\
// {bde_name}.m.cpp - main entry point for {bde_name} application

{vcpkg_includes}#include <iostream>

int main(int, char**)
{{
    std::cout << "Hello from {bde_name}!" << std::endl;
    return 0;
}}
"""

    (uor_dir / f"{bde_name}.m.cpp").write_text(main_src)


def _create_workspace_cmakelists(project_dir):
    """Create a workspace-level CMakeLists.txt that discovers sub-projects.

    This follows the BDE workspace pattern from share/CMakeLists.txt.
    """
    workspace_cmake = project_dir / "workspace"
    workspace_cmake.mkdir(exist_ok=True)

    cmake_content = """\
cmake_minimum_required(VERSION 3.24)
project(workspace)

if(BBS_BUILD_SYSTEM)
    enable_testing()
    find_package(BdeBuildSystem REQUIRED)

    file(GLOB files "${CMAKE_CURRENT_LIST_DIR}/*")
    foreach(f ${files})
        if(IS_DIRECTORY ${f} AND EXISTS ${f}/CMakeLists.txt)
            message(STATUS "Adding folder ${f} to workspace")
            add_subdirectory(${f})
        endif()
    endforeach()
else()
    message(FATAL_ERROR
        "This workspace requires BBS_BUILD_SYSTEM=ON. "
        "Please use bbs_build to configure."
    )
endif()
"""

    (workspace_cmake / "CMakeLists.txt").write_text(cmake_content)


def _init_git(project_dir):
    """Initialize a git repository in the project directory."""
    import subprocess

    gitignore_content = """\
# Build directories
_build/
_install/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# vcpkg installed packages
vcpkg_installed/

# CMake
CMakeCache.txt
CMakeFiles/
cmake_install.cmake

# OS
.DS_Store
Thumbs.db
"""

    (project_dir / ".gitignore").write_text(gitignore_content)

    try:
        subprocess.run(
            ["git", "init"],
            cwd=str(project_dir),
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        pass