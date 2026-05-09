"""Simplexx++ 'status' command - show global state of all projects."""

import argparse
import sys

from simplexx import state as state_mod


def setup_parser(parser):
    """Set up the argument parser for the 'status' command."""
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed project information.",
    )
    parser.add_argument(
        "-j", "--json",
        action="store_true",
        dest="json_output",
        help="Output in JSON format.",
    )


def run(args):
    """Execute the 'status' command."""
    projects = state_mod.list_projects()
    config = state_mod.load_config()

    if args.json_output:
        import json
        output = {
            "config": config,
            "projects": projects,
        }
        print(json.dumps(output, indent=2))
        return

    print("Simplexx++ Global State")
    print("=" * 60)

    print(f"\nConfiguration ({state_mod.CONFIG_FILE}):")
    print(f"  Default C++ standard: {config.get('default_cpp_standard', 'cpp23')}")
    print(f"  Default build type:   {config.get('default_build_type', 'dbg')}")
    print(f"  Default bitness:      {config.get('default_bitness', 64)}")
    print(f"  vcpkg root:           {config.get('vcpkg_root', '(not set)')}")
    print(f"  BDE tools path:       {config.get('bde_tools_path', '(auto)')}")

    vcpkg_exe = None
    try:
        from simplexx import vcpkg as vcpkg_mod
        vcpkg_exe = vcpkg_mod.find_vcpkg(config)
    except Exception:
        pass
    print(f"  vcpkg executable:     {vcpkg_exe or '(not found)'}")

    if not projects:
        print("\nNo projects registered.")
    else:
        print(f"\nRegistered Projects ({len(projects)}):")
        print("-" * 60)
        for name, info in sorted(projects.items()):
            path = info.get("path", "?")
            std = info.get("cpp_standard", "?")
            pkgs = info.get("packages", [])
            deps = info.get("vcpkg_deps", [])
            created = info.get("created_at", "?")

            if args.verbose:
                print(f"\n  {name}:")
                print(f"    Path:       {path}")
                print(f"    C++ std:    {std}")
                print(f"    Packages:   {', '.join(pkgs) or '(none)'}")
                print(f"    vcpkg deps: {', '.join(deps) or '(none)'}")
                print(f"    Created:    {created}")
            else:
                pkg_str = f" ({len(pkgs)} pkg{'s' if len(pkgs) != 1 else ''})" if pkgs else ""
                deps_str = f" [{len(deps)} vcpkg dep{'s' if len(deps) != 1 else ''}]" if deps else ""
                print(f"  {name}: {path}{pkg_str}{deps_str}")