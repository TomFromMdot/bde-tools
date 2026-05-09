"""Simplexx++ 'configure' command - configure the project via bbs_build."""

import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx.commands import build_common


def setup_parser(parser):
    """Set up the argument parser for the 'configure' command."""
    build_common.add_common_args(parser)
    parser.add_argument("--clean", action="store_true", help="Clean build directory before configuring")
    parser.add_argument("--generator", "-G", default="Ninja", help="CMake generator (default: Ninja)")
    parser.add_argument("--refroot", help="Path to distribution refroot")
    parser.add_argument("--prefix", default="/opt/bb", help="Install prefix (default: /opt/bb)")
    parser.add_argument("--cmake-flags", type=str, help="Comma-separated CMake flags")


def run(args):
    """Configure the project using bbs_build configure."""
    env_dict, info, project_dir = build_common.resolve_env(args)

    bbs_env = build_common.get_bbs_env(env_dict)
    toolchain, extra_cmake_flags = build_common.resolve_toolchain(args, env_dict, project_dir)

    bbs_args = []

    if args.clean:
        bbs_args.append("--clean")

    if args.generator:
        bbs_args.extend(["-G", args.generator])

    if args.refroot:
        bbs_args.extend(["--refroot", args.refroot])

    if args.prefix:
        bbs_args.extend(["--prefix", args.prefix])

    if toolchain:
        bbs_args.extend(["--toolchain", toolchain])

    if args.build_dir:
        bbs_args.extend(["--build_dir", args.build_dir])

    cmake_flags_parts = []
    if args.cmake_flags:
        for flag in args.cmake_flags.split(","):
            flag = flag.strip()
            if flag:
                cmake_flags_parts.append(flag)

    for flag in extra_cmake_flags:
        if flag:
            cmake_flags_parts.append(flag)

    if cmake_flags_parts:
        bbs_args.append(f"--cmake-flags={','.join(cmake_flags_parts)}")

    cwd = project_dir if project_dir else Path.cwd()

    print("Configuring project...")
    print(f"  UFID:      {env_dict.get('BDE_CMAKE_UFID', '?')}")
    print(f"  UPLID:     {env_dict.get('BDE_CMAKE_UPLID', '?')}")
    if toolchain:
        print(f"  Toolchain: {toolchain}")

    result = bbs_bridge.call_bbs_build(
        "configure",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)