"""Simplexx++ 'manage' command - manage project components, packages, and dependencies.

Provides CRUD operations for BDE project structure:
- add/remove components (source files + .mem entries)
- add/remove packages (subdirectories + group/.mem entries)
- add/remove dependencies (.dep / .t.dep / vcpkg.json)
- promote standalone package to package group
- show project info and status
"""

import argparse
import json
import re
import sys
from pathlib import Path

from simplexx import bde_compat
from simplexx import env_manager


def setup_parser(parser):
    """Set up the argument parser for the 'manage' command."""
    subparsers = parser.add_subparsers(dest="manage_command")

    info_p = subparsers.add_parser("info", help="Show project information and available actions")

    add_p = subparsers.add_parser("add", help="Add a component, package, or dependency")
    add_sp = add_p.add_subparsers(dest="add_command")

    add_comp = add_sp.add_parser("component", help="Add a new component to a package")
    add_comp.add_argument("name", help="Component name (e.g., my_component)")
    add_comp.add_argument("-p", "--package", help="Package to add the component to (default: first or only package)")

    add_pkg = add_sp.add_parser("package", help="Add a new package to the project group")
    add_pkg.add_argument("name", help="Package name (e.g., networking)")

    add_dep = add_sp.add_parser("dep", help="Add a dependency to a package or group")
    add_dep.add_argument("name", help="Dependency name (UOR name for BDE deps, or vcpkg name)")
    add_dep.add_argument("-p", "--package", help="Package to add the dependency to")
    add_dep.add_argument("--test", action="store_true", help="Add as test-only dependency (.t.dep)")
    add_dep.add_argument("--vcpkg", action="store_true", help="Also add to vcpkg.json")

    remove_p = subparsers.add_parser("remove", help="Remove a component, package, or dependency")
    remove_sp = remove_p.add_subparsers(dest="remove_command")

    remove_comp = remove_sp.add_parser("component", help="Remove a component from a package")
    remove_comp.add_argument("name", help="Component name to remove")
    remove_comp.add_argument("-p", "--package", help="Package to remove the component from")

    remove_pkg = remove_sp.add_parser("package", help="Remove a package from the group")
    remove_pkg.add_argument("name", help="Package name to remove")

    remove_dep = remove_sp.add_parser("dep", help="Remove a dependency")
    remove_dep.add_argument("name", help="Dependency name to remove")
    remove_dep.add_argument("-p", "--package", help="Package to remove the dependency from")
    remove_dep.add_argument("--test", action="store_true", help="Remove from test dependencies")
    remove_dep.add_argument("--vcpkg", action="store_true", help="Also remove from vcpkg.json")

    list_p = subparsers.add_parser("list", help="List project structure")
    list_sp = list_p.add_subparsers(dest="list_command")

    list_sp.add_parser("packages", help="List packages in the project")
    list_sp.add_parser("components", help="List components in a package")
    list_comp = list_sp.add_parser("components")
    list_comp.add_argument("-p", "--package", help="Package to list components for")

    list_deps = list_sp.add_parser("deps", help="List dependencies")
    list_deps.add_argument("-p", "--package", help="Package to list dependencies for")

    promote = subparsers.add_parser("promote", help="Promote standalone package to package group")


def run(args):
    """Execute the 'manage' command."""
    if args.manage_command is None:
        _cmd_info(args)
        return

    handlers = {
        "info": _cmd_info,
        "add": _cmd_add,
        "remove": _cmd_remove,
        "list": _cmd_list,
        "promote": _cmd_promote,
    }

    handler = handlers.get(args.manage_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown manage command: {args.manage_command}", file=sys.stderr)
        sys.exit(1)


def _find_project(required=True):
    """Find the project directory."""
    project_dir = env_manager.find_project_dir()
    if project_dir is None and required:
        print("Error: Not in a Simplexx++ project directory.", file=sys.stderr)
        sys.exit(1)
    return project_dir


def _load_config(project_dir):
    """Load project config."""
    return env_manager.load_project_config(project_dir)


def _detect_project_type(uor_dir):
    """Detect whether project is standalone, group, or application."""
    has_group = (uor_dir / "group").is_dir()
    has_package = (uor_dir / "package").is_dir()
    has_main = any(uor_dir.glob("*.m.cpp"))
    if has_main:
        return "application"
    if has_group:
        return "group"
    if has_package:
        return "standalone"
    return "unknown"


def _get_packages(uor_dir, project_type):
    """Get list of package names from group/.mem or directory listing."""
    if project_type == "group":
        group_mem = None
        for f in (uor_dir / "group").iterdir():
            if f.suffix == ".mem":
                group_mem = f
                break
        if group_mem:
            return [line.strip() for line in group_mem.read_text().splitlines() if line.strip() and not line.startswith("#")]
    elif project_type == "standalone":
        bde_name = uor_dir.name
        return [bde_name]
    return []


def _get_components(uor_dir, pkg_name, project_type):
    """Get list of component names from package/.mem."""
    if project_type == "standalone":
        pkg_dir = uor_dir
    else:
        pkg_dir = uor_dir / pkg_name

    mem_file = pkg_dir / "package" / f"{pkg_name}.mem"
    if mem_file.exists():
        return [line.strip() for line in mem_file.read_text().splitlines() if line.strip() and not line.startswith("#")]
    return []


# ---------- INFO ----------

def _cmd_info(args):
    """Show project information and available actions."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "?")
    cpp_std = config.get("cpp_standard", "?")
    ufid = config.get("default_ufid", "?")
    packages = config.get("packages", [])
    vcpkg_deps = config.get("vcpkg_deps", [])
    project_type = "unknown"

    uor_dir = project_dir / bde_name
    if uor_dir.is_dir():
        project_type = _detect_project_type(uor_dir)

    type_label = {
        "standalone": "library (standalone package)",
        "group": "library (package group)",
        "application": "application (executable)",
        "unknown": "unknown",
    }.get(project_type, project_type)

    print(f"Project:      {bde_name}")
    print(f"Type:         {type_label}")
    print(f"C++ standard: {cpp_std}")
    print(f"Default UFID: {ufid}")
    print(f"Directory:    {project_dir}")

    if project_type in ("standalone", "group"):
        pkgs = _get_packages(uor_dir, project_type)
        if pkgs:
            print(f"\nPackages ({len(pkgs)}):")
            for pkg in pkgs:
                comps = _get_components(uor_dir, pkg, project_type)
                print(f"  {pkg}: {', '.join(comps) if comps else '(no components)'}")

                pkg_dir = uor_dir / pkg if project_type == "group" else uor_dir
                dep_file = pkg_dir / "package" / f"{pkg}.dep"
                if dep_file.exists():
                    deps = [l.strip() for l in dep_file.read_text().splitlines() if l.strip() and not l.startswith("#")]
                    if deps:
                        print(f"    deps: {', '.join(deps)}")

    if vcpkg_deps:
        print(f"\nvcpkg dependencies: {', '.join(vcpkg_deps)}")

    cached = env_manager.load_cached_env(project_dir)
    if cached:
        print(f"\nEnvironment: cached")
        print(f"  UFID:    {cached.get('ufid', '?')}")
        print(f"  Profile: {cached.get('profile', '?') or '(default)'}")
        print(f"  CC:      {cached.get('env', {}).get('CC', '?')}")
        print(f"  CXX:     {cached.get('env', {}).get('CXX', '?')}")
    else:
        print(f"\nEnvironment: not configured (run 'simplexx++ env set')")

    print(f"\nAvailable actions:")
    print(f"  simplexx++ manage add component NAME    - add a component")
    print(f"  simplexx++ manage add package NAME       - add a package (creates group if needed)")
    print(f"  simplexx++ manage add dep NAME          - add a dependency")
    print(f"  simplexx++ manage list packages         - list packages")
    print(f"  simplexx++ manage list components        - list components")
    print(f"  simplexx++ manage list deps              - list dependencies")
    print(f"  simplexx++ env set                        - configure build environment")
    print(f"  simplexx++ configure                      - configure the project")
    print(f"  simplexx++ build                          - build the project")
    print(f"  simplexx++ test                           - run tests")


# ---------- ADD ----------

def _cmd_add(args):
    """Handle add subcommands."""
    if args.add_command is None:
        print("Error: Specify what to add. Use: component, package, or dep", file=sys.stderr)
        sys.exit(1)

    handlers = {
        "component": _cmd_add_component,
        "package": _cmd_add_package,
        "dep": _cmd_add_dep,
    }
    handler = handlers.get(args.add_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown add command: {args.add_command}", file=sys.stderr)
        sys.exit(1)


def _cmd_add_component(args):
    """Add a new component to a package."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name

    project_type = _detect_project_type(uor_dir)
    comp_name = bde_compat.uor_to_pc_name(args.name).replace("-", "_")
    # Use full component name: pkg_component
    pkg_name = args.package

    if project_type == "standalone":
        pkg_name = bde_name
        pkg_dir = uor_dir
    elif project_type == "group":
        if not pkg_name:
            pkgs = _get_packages(uor_dir, project_type)
            pkg_name = pkgs[0] if pkgs else bde_name
        pkg_dir = uor_dir / pkg_name
    elif project_type == "application":
        pkg_name = bde_name
        pkg_dir = uor_dir
    else:
        print("Error: Cannot determine project type.", file=sys.stderr)
        sys.exit(1)

    full_component_name = f"{pkg_name}_{comp_name}" if not args.name.startswith(f"{pkg_name}_") else args.name
    # Allow user to specify just the short name
    if "_" not in args.name:
        full_component_name = f"{pkg_name}_{args.name}"
    else:
        full_component_name = args.name

    # Check if component already exists
    source_file = pkg_dir / f"{full_component_name}.h"
    if source_file.exists():
        print(f"Component '{full_component_name}' already exists.", file=sys.stderr)
        sys.exit(1)

    # Add to .mem file
    mem_file = pkg_dir / "package" / f"{pkg_name}.mem"
    if mem_file.exists():
        existing = [l.strip() for l in mem_file.read_text().splitlines() if l.strip() and not l.startswith("#")]
    else:
        existing = []

    existing.append(full_component_name)
    mem_file.parent.mkdir(parents=True, exist_ok=True)
    mem_file.write_text("\n".join(existing) + "\n")

    # Create source files
    _create_component_skeleton(pkg_dir, pkg_name, full_component_name)

    print(f"Added component '{full_component_name}' to package '{pkg_name}'")
    print(f"  Created: {pkg_dir}/{full_component_name}.h")
    print(f"  Created: {pkg_dir}/{full_component_name}.cpp")
    print(f"  Created: {pkg_dir}/{full_component_name}.t.cpp")
    print(f"  Updated: {mem_file}")


def _create_component_skeleton(pkg_dir, pkg_name, component_name):
    """Create skeleton source files for a component."""
    header_guard = f"{component_name.upper()}_H"
    short_name = component_name.split("_")[-1].capitalize()

    (pkg_dir / f"{component_name}.h").write_text(
        f"#ifndef {header_guard}\n"
        f"#define {header_guard}\n"
        f"\n"
        f"namespace {pkg_name} {{\n"
        f"\n"
        f"class {short_name} {{\n"
        f"  public:\n"
        f"    {short_name}();\n"
        f"    ~{short_name}();\n"
        f"}};\n"
        f"\n"
        f"}}  // close namespace {pkg_name}\n"
        f"\n"
        f"#endif  // {header_guard}\n"
    )

    (pkg_dir / f"{component_name}.cpp").write_text(
        f"#include <{component_name}.h>\n"
        f"\n"
        f"namespace {pkg_name} {{\n"
        f"\n"
        f"{short_name}::{short_name}() {{}}\n"
        f"{short_name}::~{short_name}() {{}}\n"
        f"\n"
        f"}}  // close namespace {pkg_name}\n"
    )

    (pkg_dir / f"{component_name}.t.cpp").write_text(
        f"// Test driver for {component_name}\n"
        f"\n"
        f"#include <{component_name}.h>\n"
        f"\n"
        f"#include <cstdlib>\n"
        f"#include <iostream>\n"
        f"\n"
        f"using namespace {pkg_name};\n"
        f"\n"
        f"static void test{short_name}()\n"
        f"{{\n"
        f"    {short_name} obj;\n"
        f"    std::cout << \"test{short_name}: OK\" << std::endl;\n"
        f"}}\n"
        f"\n"
        f"int main(int argc, char* argv[])\n"
        f"{{\n"
        f"    int test = 1;\n"
        f"    bool loop = true;\n"
        f"\n"
        f"    while (loop) {{\n"
        f"        switch (test) {{\n"
        f"          case 1: test{short_name}(); break;\n"
        f"          default: loop = false; break;\n"
        f"        }}\n"
        f"        ++test;\n"
        f"    }}\n"
        f"\n"
        f"    return 0;\n"
        f"}}\n"
    )


def _cmd_add_package(args):
    """Add a new package to the project group."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name

    pkg_name = bde_compat.uor_to_pc_name(args.name).replace("-", "_")
    project_type = _detect_project_type(uor_dir)

    if project_type == "standalone":
        _promote_standalone_to_group(uor_dir, bde_name)
        project_type = "group"
        print(f"Promoted standalone package to package group.")

    if project_type != "group":
        print(f"Error: Cannot add package to project type '{project_type}'. Only groups support multiple packages.", file=sys.stderr)
        sys.exit(1)

    pkg_dir = uor_dir / pkg_name
    if pkg_dir.exists():
        print(f"Package '{pkg_name}' already exists.", file=sys.stderr)
        sys.exit(1)

    pkg_dir.mkdir(exist_ok=True)
    pkg_meta = pkg_dir / "package"
    pkg_meta.mkdir(exist_ok=True)

    component_name = f"{pkg_name}_component"
    (pkg_meta / f"{pkg_name}.mem").write_text(f"{component_name}\n")

    pkgs = _get_packages(uor_dir, project_type)
    first_pkg = pkgs[0] if pkgs else bde_name

    dep_lines = [f"# Dependencies for {pkg_name}"]
    dep_lines.append(first_pkg)
    (pkg_meta / f"{pkg_name}.dep").write_text("\n".join(dep_lines) + "\n")

    (pkg_meta / f"{pkg_name}.t.dep").write_text(f"# Test-only dependencies for {pkg_name}\n")

    _create_component_skeleton(pkg_dir, pkg_name, component_name)

    group_mem = uor_dir / "group" / f"{bde_name}.mem"
    if group_mem.exists():
        existing = group_mem.read_text()
        if pkg_name not in existing:
            group_mem.write_text(existing.rstrip() + f"\n{pkg_name}\n")

    config["packages"].append(pkg_name)
    env_manager.save_project_config(project_dir, config)

    print(f"Added package '{pkg_name}' to project '{bde_name}'")
    print(f"  Created: {pkg_dir}/package/{pkg_name}.mem")
    print(f"  Created: {pkg_dir}/package/{pkg_name}.dep")
    print(f"  Created: {pkg_dir}/{component_name}.h")
    print(f"  Created: {pkg_dir}/{component_name}.cpp")
    print(f"  Created: {pkg_dir}/{component_name}.t.cpp")
    print(f"  Updated: group/{bde_name}.mem")


def _cmd_add_dep(args):
    """Add a dependency to a package or group."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name

    project_type = _detect_project_type(uor_dir)
    dep_name = args.name

    if project_type == "group":
        pkg_name = args.package
        if not pkg_name:
            print("Error: --package is required for package groups. Use -p <package_name>.", file=sys.stderr)
            sys.exit(1)
        pkg_dir = uor_dir / pkg_name
        dep_file = pkg_dir / "package" / f"{pkg_name}.dep"
    elif project_type in ("standalone", "application"):
        pkg_name = args.package or bde_name
        dep_file = uor_dir / "package" / f"{bde_name}.dep"
    else:
        print(f"Error: Cannot determine project type.", file=sys.stderr)
        sys.exit(1)

    if args.test:
        if project_type == "group":
            t_dep_file = pkg_dir / "package" / f"{pkg_name}.t.dep"
        else:
            t_dep_file = uor_dir / "package" / f"{bde_name}.t.dep"

        if t_dep_file.exists():
            existing = t_dep_file.read_text()
            if dep_name not in existing:
                t_dep_file.write_text(existing.rstrip() + f"\n{dep_name}\n")
        else:
            t_dep_file.write_text(f"# Test-only dependencies\n{dep_name}\n")
        print(f"Added test dependency '{dep_name}' to {t_dep_file}")
    else:
        if dep_file.exists():
            existing = dep_file.read_text()
            if dep_name not in existing:
                dep_file.write_text(existing.rstrip() + f"\n{dep_name}\n")
        else:
            dep_file.write_text(f"# Dependencies for {pkg_name}\n{dep_name}\n")
        print(f"Added dependency '{dep_name}' to {dep_file}")

    if args.vcpkg:
        from simplexx import vcpkg as vcpkg_mod

        vcpkg_json_path = project_dir / "vcpkg.json"
        if vcpkg_json_path.exists():
            with open(vcpkg_json_path, "r") as f:
                vcpkg_manifest = json.load(f)
        else:
            vcpkg_manifest = {"name": bde_name, "version": "0.1.0", "dependencies": []}

        existing_deps = {d if isinstance(d, str) else d.get("name", "") for d in vcpkg_manifest.get("dependencies", [])}
        if dep_name not in existing_deps:
            vcpkg_manifest.setdefault("dependencies", []).append(dep_name)
            with open(vcpkg_json_path, "w") as f:
                json.dump(vcpkg_manifest, f, indent=2)
                f.write("\n")
            print(f"Added '{dep_name}' to vcpkg.json")

        vcpkg_deps = config.get("vcpkg_deps", [])
        if dep_name not in vcpkg_deps:
            vcpkg_deps.append(dep_name)
            config["vcpkg_deps"] = vcpkg_deps
            env_manager.save_project_config(project_dir, config)


# ---------- REMOVE ----------

def _cmd_remove(args):
    """Handle remove subcommands."""
    if args.remove_command is None:
        print("Error: Specify what to remove. Use: component, package, or dep", file=sys.stderr)
        sys.exit(1)

    handlers = {
        "component": _cmd_remove_component,
        "package": _cmd_remove_package,
        "dep": _cmd_remove_dep,
    }
    handler = handlers.get(args.remove_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown remove command: {args.remove_command}", file=sys.stderr)
        sys.exit(1)


def _cmd_remove_component(args):
    """Remove a component from a package."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)
    comp_name = args.name

    pkg_name = args.package
    if project_type == "standalone":
        pkg_name = bde_name
        pkg_dir = uor_dir
    elif project_type == "group":
        if not pkg_name:
            print("Error: --package is required for package groups.", file=sys.stderr)
            sys.exit(1)
        pkg_dir = uor_dir / pkg_name
    else:
        print(f"Error: Unsupported project type '{project_type}'.", file=sys.stderr)
        sys.exit(1)

    mem_file = pkg_dir / "package" / f"{pkg_name}.mem"
    if not mem_file.exists():
        print(f"Error: .mem file not found: {mem_file}", file=sys.stderr)
        sys.exit(1)

    existing = [l.strip() for l in mem_file.read_text().splitlines() if l.strip() and not l.startswith("#")]
    if comp_name not in existing:
        print(f"Component '{comp_name}' not found in {mem_file}", file=sys.stderr)
        sys.exit(1)

    existing.remove(comp_name)
    mem_file.write_text("\n".join(existing) + "\n" if existing else "")

    for ext in [".h", ".cpp", ".t.cpp"]:
        f = pkg_dir / f"{comp_name}{ext}"
        if f.exists():
            f.unlink()
            print(f"  Removed: {f}")

    print(f"Removed component '{comp_name}' from package '{pkg_name}'")


def _cmd_remove_package(args):
    """Remove a package from the group."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)
    pkg_name = args.name

    if project_type != "group":
        print("Error: Can only remove packages from a package group.", file=sys.stderr)
        sys.exit(1)

    pkg_dir = uor_dir / pkg_name
    if not pkg_dir.exists():
        print(f"Package '{pkg_name}' does not exist.", file=sys.stderr)
        sys.exit(1)

    import shutil
    shutil.rmtree(pkg_dir)

    group_mem = uor_dir / "group" / f"{bde_name}.mem"
    if group_mem.exists():
        pkgs = [l.strip() for l in group_mem.read_text().splitlines() if l.strip() and not l.startswith("#")]
        if pkg_name in pkgs:
            pkgs.remove(pkg_name)
            group_mem.write_text("\n".join(pkgs) + "\n" if pkgs else "")

    if pkg_name in config.get("packages", []):
        config["packages"].remove(pkg_name)
        env_manager.save_project_config(project_dir, config)

    print(f"Removed package '{pkg_name}'")


def _cmd_remove_dep(args):
    """Remove a dependency."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)
    dep_name = args.name

    pkg_name = args.package or bde_name

    if project_type == "group":
        dep_file = uor_dir / pkg_name / "package" / f"{pkg_name}.dep"
    else:
        dep_file = uor_dir / "package" / f"{bde_name}.dep"

    target_file = dep_file if not args.test else dep_file.parent / (bde_name if project_type != "group" else pkg_name) + ".t.dep"

    if args.test:
        if project_type == "group":
            target_file = uor_dir / pkg_name / "package" / f"{pkg_name}.t.dep"
        else:
            target_file = uor_dir / "package" / f"{bde_name}.t.dep"
    else:
        target_file = dep_file

    if target_file.exists():
        lines = target_file.read_text().splitlines()
        new_lines = [l for l in lines if l.strip() != dep_name]
        target_file.write_text("\n".join(new_lines) + "\n")
        print(f"Removed '{dep_name}' from {target_file}")
    else:
        print(f"File not found: {target_file}", file=sys.stderr)

    if args.vcpkg:
        vcpkg_json_path = project_dir / "vcpkg.json"
        if vcpkg_json_path.exists():
            with open(vcpkg_json_path, "r") as f:
                vcpkg_manifest = json.load(f)
            deps = vcpkg_manifest.get("dependencies", [])
            vcpkg_manifest["dependencies"] = [d for d in deps if (d if isinstance(d, str) else d.get("name", "")) != dep_name]
            with open(vcpkg_json_path, "w") as f:
                json.dump(vcpkg_manifest, f, indent=2)
                f.write("\n")
            print(f"Removed '{dep_name}' from vcpkg.json")


# ---------- LIST ----------

def _cmd_list(args):
    """Handle list subcommands."""
    if args.list_command is None:
        args.list_command = "packages"

    handlers = {
        "packages": _cmd_list_packages,
        "components": _cmd_list_components,
        "deps": _cmd_list_deps,
    }
    handler = handlers.get(args.list_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown list command: {args.list_command}", file=sys.stderr)
        sys.exit(1)


def _cmd_list_packages(args):
    """List packages in the project."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)

    pkgs = _get_packages(uor_dir, project_type)
    if project_type == "standalone":
        print(f"Standalone package: {pkgs[0] if pkgs else bde_name}")
    elif project_type == "group":
        print(f"Package group '{bde_name}' ({len(pkgs)} packages):")
        for pkg in pkgs:
            comps = _get_components(uor_dir, pkg, project_type)
            print(f"  {pkg}: {', '.join(comps) if comps else '(no components)'}")
    elif project_type == "application":
        print(f"Application: {bde_name}")
    else:
        print(f"Unknown project type for '{bde_name}'")


def _cmd_list_components(args):
    """List components in a package."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)
    pkg_name = args.package or bde_name

    comps = _get_components(uor_dir, pkg_name, project_type)
    if comps:
        print(f"Components in '{pkg_name}':")
        for c in comps:
            print(f"  {c}")
    else:
        print(f"No components found in '{pkg_name}'")


def _cmd_list_deps(args):
    """List dependencies for a package."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)
    pkg_name = args.package or bde_name

    if project_type == "group":
        pkg_dir = uor_dir / pkg_name
    else:
        pkg_dir = uor_dir

    dep_file = pkg_dir / "package" / f"{pkg_name}.dep"
    t_dep_file = pkg_dir / "package" / f"{pkg_name}.t.dep"

    print(f"Dependencies for '{pkg_name}':")
    if dep_file.exists():
        deps = [l.strip() for l in dep_file.read_text().splitlines() if l.strip() and not l.startswith("#")]
        print(f"  Production: {', '.join(deps) if deps else '(none)'}")
    if t_dep_file.exists():
        t_deps = [l.strip() for l in t_dep_file.read_text().splitlines() if l.strip() and not l.startswith("#")]
        print(f"  Test-only:  {', '.join(t_deps) if t_deps else '(none)'}")

    vcpkg_deps = config.get("vcpkg_deps", [])
    if vcpkg_deps:
        print(f"  vcpkg:      {', '.join(vcpkg_deps)}")


# ---------- PROMOTE ----------

def _cmd_promote(args):
    """Promote standalone package to package group."""
    project_dir = _find_project(required=True)
    config = _load_config(project_dir)
    bde_name = config.get("name", "")
    uor_dir = project_dir / bde_name
    project_type = _detect_project_type(uor_dir)

    if project_type == "group":
        print("Project is already a package group.", file=sys.stderr)
        sys.exit(1)

    if project_type != "standalone":
        print(f"Cannot promote project type '{project_type}' to group.", file=sys.stderr)
        sys.exit(1)

    _promote_standalone_to_group(uor_dir, bde_name)

    pkgs = _get_packages(uor_dir, "group")
    print(f"Promoted '{bde_name}' from standalone to package group.")
    print(f"Packages: {', '.join(pkgs)}")


def _promote_standalone_to_group(uor_dir, bde_name):
    """Convert a standalone package into a package group.

    Takes the existing package/ dir and source files, moves them into
    a subdirectory, and creates the group/ metadata.
    """
    import shutil

    pkg_name = bde_name

    pkg_subdir = uor_dir / pkg_name
    if pkg_subdir.exists():
        return

    pkg_subdir.mkdir(exist_ok=True)

    package_dir = uor_dir / "package"
    if package_dir.exists():
        new_package_dir = pkg_subdir / "package"
        shutil.move(str(package_dir), str(new_package_dir))

    for ext in [".h", ".cpp", ".t.cpp"]:
        for f in uor_dir.glob(f"*{ext}"):
            shutil.move(str(f), str(pkg_subdir / f.name))

    main_src = uor_dir / f"{pkg_name}.m.cpp"
    if main_src.exists():
        shutil.move(str(main_src), str(pkg_subdir / main_src.name))

    group_dir = uor_dir / "group"
    group_dir.mkdir(exist_ok=True)

    (group_dir / f"{bde_name}.mem").write_text(f"{pkg_name}\n")
    (group_dir / f"{bde_name}.dep").write_text(f"# Group-level dependencies for {bde_name}\n")
    (group_dir / f"{bde_name}.t.dep").write_text(f"# Test-only dependencies for {bde_name}\n")