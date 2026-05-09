"""Simplexx++ 'build' command - build the project via bbs_build."""

import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx import env_manager
from simplexx.commands import build_common


def setup_parser(parser):
    """Set up the argument parser for the 'build' command."""
    build_common.add_common_args(parser)
    parser.add_argument("--targets", type=lambda x: x.split(","), help="Comma-separated list of build targets")
    parser.add_argument("--tests", choices=["build", "run"], help="Build or run tests")
    parser.add_argument("-j", "--jobs", type=int, default=0, help="Number of parallel jobs")
    parser.add_argument("-k", "--keep-going", action="store_true", help="Keep going after errors")


def run(args):
    """Build the project using bbs_build build."""
    env_dict, info, project_dir = build_common.resolve_env(args)

    build_dir = env_manager.get_build_dir(project_dir, env_dict=env_dict)
    if not build_dir.exists():
        print(
            "Error: Build directory not found. Run 'simplexx++ configure' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    bbs_env = build_common.get_bbs_env(env_dict)

    bbs_args = ["build"]

    if args.targets:
        bbs_args.extend(["--targets", ",".join(args.targets)])

    if args.tests:
        bbs_args.extend(["--tests", args.tests])

    if args.jobs and args.jobs > 0:
        bbs_args.extend(["-j", str(args.jobs)])

    if args.keep_going:
        bbs_args.append("--keep-going")

    cwd = project_dir if project_dir else Path.cwd()

    print("Building project...")
    print(f"  UFID: {env_dict.get('BDE_CMAKE_UFID', '?')}")

    result = bbs_bridge.call_bbs_build(
        "build",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)