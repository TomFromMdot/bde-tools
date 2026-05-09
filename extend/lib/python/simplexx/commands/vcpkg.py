"""Simplexx++ 'vcpkg' command - manage vcpkg dependencies."""

import argparse
import os
import sys
from pathlib import Path

from simplexx import state as state_mod
from simplexx import vcpkg as vcpkg_mod


def setup_parser(parser):
    """Set up the argument parser for the 'vcpkg' command."""
    subparsers = parser.add_subparsers(dest="vcpkg_command")

    bootstrap_parser = subparsers.add_parser(
        "bootstrap", help="Bootstrap vcpkg installation"
    )
    bootstrap_parser.add_argument(
        "--dir",
        help="Directory to install vcpkg into. "
        "Defaults to ~/.simplexx/vcpkg",
    )

    subparsers.add_parser("list", help="List installed vcpkg packages")

    add_parser = subparsers.add_parser(
        "add", help="Add a vcpkg dependency to the current project"
    )
    add_parser.add_argument(
        "packages", nargs="+", help="Package names to add"
    )

    remove_parser = subparsers.add_parser(
        "remove", help="Remove a vcpkg dependency from the current project"
    )
    remove_parser.add_argument(
        "packages", nargs="+", help="Package names to remove"
    )

    install_parser = subparsers.add_parser(
        "install", help="Install vcpkg dependencies for the current project"
    )
    install_parser.add_argument(
        "--triplet",
        help="vcpkg triplet to use (e.g., x64-linux-dbg)",
    )

    info_parser = subparsers.add_parser(
        "info", help="Show vcpkg configuration and status"
    )


def _find_project_dir():
    """Find the project directory by looking for .simplexx/project.json."""
    current = Path.cwd()
    while current != current.parent:
        project_file = current / ".simplexx" / "project.json"
        if project_file.exists():
            return current
        current = current.parent
    return None


def _load_project_config():
    """Load the project configuration from the current directory."""
    project_dir = _find_project_dir()
    if project_dir is None:
        print(
            "Error: Not in a Simplexx++ project directory. "
            "Could not find .simplexx/project.json",
            file=sys.stderr,
        )
        sys.exit(1)

    import json

    config_file = project_dir / ".simplexx" / "project.json"
    with open(config_file, "r") as f:
        return json.load(f), project_dir


def run(args):
    """Execute the 'vcpkg' command."""
    if args.vcpkg_command is None:
        print("Error: No vcpkg subcommand specified.", file=sys.stderr)
        print("Use: simplexx++ vcpkg {bootstrap,list,add,remove,install,info}", file=sys.stderr)
        sys.exit(1)

    config = state_mod.load_config()

    if args.vcpkg_command == "bootstrap":
        _cmd_bootstrap(args, config)
    elif args.vcpkg_command == "list":
        _cmd_list(args, config)
    elif args.vcpkg_command == "add":
        _cmd_add(args, config)
    elif args.vcpkg_command == "remove":
        _cmd_remove(args, config)
    elif args.vcpkg_command == "install":
        _cmd_install(args, config)
    elif args.vcpkg_command == "info":
        _cmd_info(args, config)
    else:
        print(f"Unknown vcpkg command: {args.vcpkg_command}", file=sys.stderr)
        sys.exit(1)


def _cmd_bootstrap(args, config):
    """Bootstrap vcpkg."""
    target_dir = args.dir
    if target_dir:
        target_dir = Path(target_dir).resolve()
    try:
        vcpkg_exe = vcpkg_mod.bootstrap_vcpkg(target_dir)
        print(f"vcpkg bootstrapped at: {vcpkg_exe}")
        vcpkg_root = str(vcpkg_exe.parent)
        config["vcpkg_root"] = vcpkg_root
        state_mod.save_config(config)
        print(f"Configuration updated: vcpkg_root={vcpkg_root}")
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def _cmd_list(args, config):
    """List installed vcpkg packages."""
    vcpkg_exe = vcpkg_mod.find_vcpkg(config)
    if vcpkg_exe is None:
        print("Error: vcpkg not found. Run 'simplexx++ vcpkg bootstrap' first.", file=sys.stderr)
        sys.exit(1)

    packages = vcpkg_mod.vcpkg_list_installed(vcpkg_exe)
    if packages:
        print("Installed vcpkg packages:")
        for pkg in packages:
            print(f"  {pkg}")
    else:
        print("No vcpkg packages installed.")


def _cmd_add(args, config):
    """Add vcpkg dependencies to current project."""
    project_config, project_dir = _load_project_config()

    import json

    vcpkg_json_path = project_dir / "vcpkg.json"
    if vcpkg_json_path.exists():
        with open(vcpkg_json_path, "r") as f:
            vcpkg_manifest = json.load(f)
    else:
        vcpkg_manifest = {
            "name": project_config["name"],
            "version-string": "0.1.0",
            "dependencies": [],
        }

    existing_deps = {d if isinstance(d, str) else d.get("name", "") for d in vcpkg_manifest.get("dependencies", [])}

    added = []
    for pkg in args.packages:
        if pkg not in existing_deps:
            vcpkg_manifest.setdefault("dependencies", []).append(pkg)
            added.append(pkg)
            project_config.setdefault("vcpkg_deps", []).append(pkg)
        else:
            print(f"  Already in vcpkg.json: {pkg}")

    if added:
        with open(vcpkg_json_path, "w") as f:
            json.dump(vcpkg_manifest, f, indent=2)
            f.write("\n")

        config_path = project_dir / ".simplexx" / "project.json"
        with open(config_path, "w") as f:
            json.dump(project_config, f, indent=2)
            f.write("\n")

        state_mod.register_project(
            name=project_config["name"],
            path=str(project_dir),
            cpp_standard=project_config["cpp_standard"],
            packages=project_config.get("packages", []),
            vcpkg_deps=project_config.get("vcpkg_deps", []),
        )

        print(f"Added vcpkg dependencies: {', '.join(added)}")
        print(f"Updated vcpkg.json and .simplexx/project.json")
    else:
        print("No new dependencies to add.")


def _cmd_remove(args, config):
    """Remove vcpkg dependencies from current project."""
    project_config, project_dir = _load_project_config()

    import json

    vcpkg_json_path = project_dir / "vcpkg.json"
    if not vcpkg_json_path.exists():
        print("Error: No vcpkg.json found in project.", file=sys.stderr)
        sys.exit(1)

    with open(vcpkg_json_path, "r") as f:
        vcpkg_manifest = json.load(f)

    removed = []
    for pkg in args.packages:
        deps = vcpkg_manifest.get("dependencies", [])
        new_deps = []
        found = False
        for d in deps:
            d_name = d if isinstance(d, str) else d.get("name", "")
            if d_name == pkg:
                found = True
            else:
                new_deps.append(d)
        if found:
            vcpkg_manifest["dependencies"] = new_deps
            removed.append(pkg)

    if removed:
        with open(vcpkg_json_path, "w") as f:
            json.dump(vcpkg_manifest, f, indent=2)
            f.write("\n")

        for pkg in removed:
            project_deps = project_config.get("vcpkg_deps", [])
            if pkg in project_deps:
                project_deps.remove(pkg)

        config_path = project_dir / ".simplexx" / "project.json"
        with open(config_path, "w") as f:
            json.dump(project_config, f, indent=2)
            f.write("\n")

        state_mod.register_project(
            name=project_config["name"],
            path=str(project_dir),
            cpp_standard=project_config["cpp_standard"],
            packages=project_config.get("packages", []),
            vcpkg_deps=project_config.get("vcpkg_deps", []),
        )

        print(f"Removed vcpkg dependencies: {', '.join(removed)}")
    else:
        print("No dependencies removed.")


def _cmd_install(args, config):
    """Install vcpkg dependencies for the current project."""
    project_config, project_dir = _load_project_config()

    vcpkg_exe = vcpkg_mod.find_vcpkg(config)
    if vcpkg_exe is None:
        print("Error: vcpkg not found. Run 'simplexx++ vcpkg bootstrap' first.", file=sys.stderr)
        sys.exit(1)

    triplet = args.triplet
    if triplet is None:
        bitness = project_config.get("bitness", 64)
        build_type = project_config.get("default_build_type", "dbg")
        triplet = vcpkg_mod.get_vcpkg_triplet(bitness, build_type)

    print(f"Installing vcpkg dependencies with triplet: {triplet}")
    success = vcpkg_mod.vcpkg_install_dependencies(vcpkg_exe, project_dir, triplet)
    if success:
        print("Dependencies installed successfully.")
    else:
        print("Failed to install some dependencies.", file=sys.stderr)
        sys.exit(1)


def _cmd_info(args, config):
    """Show vcpkg configuration info."""
    print("Simplexx++ vcpkg Configuration")
    print("-" * 40)

    vcpkg_exe = vcpkg_mod.find_vcpkg(config)
    if vcpkg_exe:
        print(f"  vcpkg executable: {vcpkg_exe}")
        print(f"  vcpkg root:       {vcpkg_exe.parent}")

        import subprocess
        try:
            result = subprocess.run(
                [str(vcpkg_exe), "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                version = result.stdout.strip().split("\n")[0]
                print(f"  vcpkg version:    {version}")
        except Exception:
            pass
    else:
        print("  vcpkg: not found")
        print("  Run 'simplexx++ vcpkg bootstrap' to install vcpkg.")

    vcpkg_root = os.environ.get("VCPKG_ROOT")
    env_config_root = config.get("vcpkg_root", "")
    print(f"  VCPKG_ROOT env:   {vcpkg_root or '(not set)'}")
    print(f"  config vcpkg_root: {env_config_root or '(not set)'}")

    project_dir = _find_project_dir()
    if project_dir:
        import json
        vcpkg_json = project_dir / "vcpkg.json"
        if vcpkg_json.exists():
            with open(vcpkg_json, "r") as f:
                manifest = json.load(f)
            deps = manifest.get("dependencies", [])
            print(f"\n  Project vcpkg.json dependencies ({len(deps)}):")
            for d in deps:
                d_name = d if isinstance(d, str) else d.get("name", "?")
                print(f"    - {d_name}")
        else:
            print("\n  No vcpkg.json in current project.")
    else:
        print("\n  Not in a Simplexx++ project directory.")