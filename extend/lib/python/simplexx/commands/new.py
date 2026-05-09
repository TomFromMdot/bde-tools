"""Simplexx++ 'new' command - create a new BDE-style project."""

import argparse
import os
import sys
from pathlib import Path

from simplexx import bde_compat
from simplexx import project as project_mod
from simplexx import state as state_mod
from simplexx import vcpkg as vcpkg_mod


def setup_parser(parser):
    """Set up the argument parser for the 'new' command."""
    parser.add_argument(
        "name",
        help="Name of the project to create (e.g., MyProject)",
    )
    parser.add_argument(
        "standard",
        nargs="?",
        default="C23",
        help="C++ standard to use (e.g., C23, cpp23, c++20, 17). "
        "Defaults to C23 (C++23).",
    )
    parser.add_argument(
        "-p", "--packages",
        nargs="+",
        help="Package names to create within the project. "
        "Defaults to a single package named after the project.",
    )
    parser.add_argument(
        "-d", "--directory",
        help="Directory to create the project in. "
        "Defaults to ./<project-name>",
    )
    parser.add_argument(
        "--type",
        choices=["library", "application"],
        default="library",
        help="Project type: 'library' (default) or 'application' (executable with main()).",
    )
    parser.add_argument(
        "--vcpkg-deps",
        nargs="+",
        help="vcpkg dependencies to add (e.g., fmt spdlog)",
    )
    parser.add_argument(
        "--vcpkg-root",
        help="Path to vcpkg installation root. "
        "If not set, will use VCPKG_ROOT env or ~/.simplexx/vcpkg",
    )
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="Do not initialize a git repository.",
    )
    parser.add_argument(
        "--workspace",
        action="store_true",
        help="Create as a workspace that can contain multiple sub-projects.",
    )


def run(args):
    """Execute the 'new' command."""
    cpp_standard = bde_compat.resolve_cpp_standard(args.standard)
    if cpp_standard is None:
        print(
            f"Error: Unrecognized C++ standard '{args.standard}'.\n"
            f"Supported: C++03/11/14/17/20/23/26, cpp03/11/14/17/20/23/26, "
            f"C03/11/14/17/20/23/26, 03/11/14/17/20/23/26",
            file=sys.stderr,
        )
        sys.exit(1)

    project_name = args.name
    bde_name = project_mod.sanitize_project_name(project_name)

    project_dir = args.directory or os.path.join(os.getcwd(), project_name)
    project_dir = Path(project_dir).resolve()

    if project_dir.exists() and any(project_dir.iterdir()):
        print(
            f"Error: Directory '{project_dir}' already exists and is not empty.",
            file=sys.stderr,
        )
        sys.exit(1)

    packages = args.packages or [bde_name]
    packages = [project_mod.sanitize_project_name(p) for p in packages]

    is_application = args.type == "application"

    config = state_mod.load_config()

    if args.vcpkg_root:
        config["vcpkg_root"] = str(Path(args.vcpkg_root).resolve())
        state_mod.save_config(config)

    project_type_label = "application" if is_application else "library"

    print(f"Creating Simplexx++ project: {project_name}")
    print(f"  Type:         {project_type_label}")
    print(f"  BDE name:     {bde_name}")
    print(f"  C++ standard: {cpp_standard}")
    print(f"  UFID default: {bde_compat.default_ufid(cpp_standard)}")
    print(f"  Packages:     {', '.join(packages)}")
    print(f"  Directory:    {project_dir}")

    project_dir = project_mod.create_project(
        project_dir=project_dir,
        project_name=project_name,
        cpp_standard=cpp_standard,
        packages=packages,
        vcpkg_deps=args.vcpkg_deps,
        is_workspace=args.workspace,
        is_application=is_application,
        git_init=not args.no_git,
    )

    if args.vcpkg_deps:
        vcpkg_exe = vcpkg_mod.find_vcpkg(config)
        if vcpkg_exe:
            print(f"\n  vcpkg found at: {vcpkg_exe}")
            print(f"  vcpkg deps: {', '.join(args.vcpkg_deps)}")
        else:
            print("\n  vcpkg not found. Install with:")
            print("    simplexx++ vcpkg bootstrap")
            print("  Or set VCPKG_ROOT environment variable.")

    ufid = bde_compat.default_ufid(cpp_standard)
    print(f"\nProject '{project_name}' created successfully!")
    print(f"\nNext steps:")
    print(f"  cd {project_dir}")
    print(f"  simplexx++ env set")
    print(f"  simplexx++ configure")
    print(f"  simplexx++ build")
    if not is_application:
        print(f"  simplexx++ test")