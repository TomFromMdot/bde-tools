"""Simplexx++ 'env' command - manage build environment."""

import argparse
import sys

from simplexx import env_manager
from simplexx import bbs_bridge


def setup_parser(parser):
    """Set up the argument parser for the 'env' command."""
    subparsers = parser.add_subparsers(dest="env_command")

    show_parser = subparsers.add_parser("show", help="Show project UFID and cached environment info")
    set_parser = subparsers.add_parser("set", help="Set and cache build environment for a profile")
    set_parser.add_argument("profile", nargs="?", help="Compiler profile name (e.g., gcc-11, clang-14)")
    set_parser.add_argument("-u", "--ufid", help="UFID override (e.g., dbg_64_cpp23)")

    shell_parser = subparsers.add_parser("shell", help="Print eval-able shell exports")
    shell_parser.add_argument("-u", "--ufid", help="UFID override")
    shell_parser.add_argument("-p", "--profile", help="Compiler profile name")

    list_parser = subparsers.add_parser("list", help="List available compiler profiles")

    subparsers.add_parser("unset", help="Clear cached build environment")


def run(args):
    """Execute the 'env' command."""
    if args.env_command is None:
        args.env_command = "show"

    handlers = {
        "show": _cmd_show,
        "set": _cmd_set,
        "shell": _cmd_shell,
        "list": _cmd_list,
        "unset": _cmd_unset,
    }

    handler = handlers.get(args.env_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown env command: {args.env_command}", file=sys.stderr)
        sys.exit(1)


def _cmd_show(args):
    """Show project UFID and cached environment info."""
    project_dir = env_manager.find_project_dir()
    if project_dir is None:
        print("Not in a Simplexx++ project directory.", file=sys.stderr)
        return

    config = env_manager.load_project_config(project_dir)
    print(f"Project:      {config.get('name', '?')}")
    print(f"C++ standard: {config.get('cpp_standard', '?')}")
    print(f"Default UFID: {config.get('default_ufid', '?')}")

    cached = env_manager.load_cached_env(project_dir)
    if cached:
        print(f"\nCached environment:")
        print(f"  UFID:       {cached.get('ufid', '?')}")
        print(f"  Profile:    {cached.get('profile', '(default)')}")
        print(f"  Computed at: {cached.get('computed_at', '?')}")

        env = cached.get("env", {})
        build_dir = env.get("BDE_CMAKE_BUILD_DIR", "(not set)")
        uplid = env.get("BDE_CMAKE_UPLID", "(not set)")
        ufid = env.get("BDE_CMAKE_UFID", "(not set)")
        cc = env.get("CC", "(not set)")
        cxx = env.get("CXX", "(not set)")
        toolchain = env.get("BDE_CMAKE_TOOLCHAIN", "(not set)")

        print(f"\n  Build dir:  {build_dir}")
        print(f"  UPLID:       {uplid}")
        print(f"  UFID:        {ufid}")
        print(f"  CC:          {cc}")
        print(f"  CXX:         {cxx}")
        print(f"  Toolchain:   {toolchain}")
    else:
        print("\nNo cached environment. Run 'simplexx++ env set' to configure.")


def _cmd_set(args):
    """Set and cache build environment for a profile."""
    project_dir = env_manager.find_project_dir_or_exit()

    ufid = args.ufid
    if ufid is None:
        ufid = env_manager.get_project_ufid(project_dir)

    try:
        env_dict, info = env_manager.compute_env(ufid=ufid, profile=args.profile)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    cache_path = env_manager.cache_env(project_dir, env_dict, info)

    effective_ufid = info.get("ufid") or env_dict.get("BDE_CMAKE_UFID", ufid)
    profile_name = info.get("profile") or args.profile or "(default)"

    print(f"Environment cached: {cache_path}")
    print(f"  UFID:    {effective_ufid}")
    print(f"  Profile: {profile_name}")
    print(f"  UPLID:   {env_dict.get('BDE_CMAKE_UPLID', '?')}")
    print(f"  Build:   {env_dict.get('BDE_CMAKE_BUILD_DIR', '?')}")

    print(f"\nYou can now run:")
    print(f"  simplexx++ configure")
    print(f"  simplexx++ build")


def _cmd_shell(args):
    """Print eval-able shell exports."""
    ufid = args.ufid
    profile = args.profile

    project_dir = env_manager.find_project_dir()

    if ufid or profile:
        try:
            env_dict, _ = env_manager.compute_env(ufid=ufid, profile=profile, project_dir=project_dir)
        except (FileNotFoundError, RuntimeError) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    elif project_dir:
        cached = env_manager.load_cached_env(project_dir)
        if cached:
            env_dict = cached.get("env", {})
        else:
            try:
                env_dict, _ = env_manager.compute_env(project_dir=project_dir)
            except (FileNotFoundError, RuntimeError) as e:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)
    else:
        print("Error: Not in a project directory and no UFID/profile specified.", file=sys.stderr)
        sys.exit(1)

    print(env_manager.env_to_shell(env_dict))


def _cmd_list(args):
    """List available compiler profiles."""
    try:
        profiles = bbs_bridge.list_profiles()
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if not profiles:
        print("No build profiles found.")
        print("Make sure compilers are installed and bde-tools is configured.")
        return

    print("Available build profiles:")
    print("-" * 60)
    for p in profiles:
        default_marker = " (default)" if p.get("is_default") else ""
        print(f"  {p['index']}: {p['name']}{default_marker}")
        details = p.get("details", {})
        if details.get("compiler_type"):
            print(f"     Compiler type: {details['compiler_type']}")
        if details.get("c_path"):
            print(f"     C compiler:    {details['c_path']}")
        if details.get("cxx_path"):
            print(f"     CXX compiler:  {details['cxx_path']}")
        if details.get("toolchain"):
            print(f"     Toolchain:     {details['toolchain']}")
        if details.get("properties"):
            print(f"     Properties:    {details['properties']}")


def _cmd_unset(args):
    """Clear cached build environment."""
    project_dir = env_manager.find_project_dir()
    if project_dir is None:
        print("Not in a Simplexx++ project directory.", file=sys.stderr)
        return

    if env_manager.clear_cached_env(project_dir):
        print("Cached environment cleared.")
    else:
        print("No cached environment found.")