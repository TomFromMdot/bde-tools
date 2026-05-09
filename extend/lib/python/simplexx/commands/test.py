"""Simplexx++ 'test' command - run tests via bbs_build."""

import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx import env_manager
from simplexx.commands import build_common


def setup_parser(parser):
    """Set up the argument parser for the 'test' command."""
    build_common.add_common_args(parser)
    parser.add_argument("--target", help="Test target to run (e.g., mylib.t)")
    parser.add_argument("--timeout", type=int, default=600, help="Test timeout in seconds (default: 600)")
    parser.add_argument("--keep-going", "-k", action="store_true", help="Keep going after test failures")
    parser.add_argument("--xml-report", action="store_true", help="Generate JUnit XML report")


def run(args):
    """Run tests using bbs_build build --tests run."""
    env_dict, info, project_dir = build_common.resolve_env(args)

    build_dir = env_manager.get_build_dir(project_dir, env_dict=env_dict)
    if not build_dir.exists():
        print(
            "Error: Build directory not found. Run 'simplexx++ configure' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    bbs_env = build_common.get_bbs_env(env_dict)

    bbs_args = ["build", "--tests", "run"]

    if args.target:
        bbs_args.extend(["--targets", args.target])

    if args.keep_going:
        bbs_args.append("--keep-going")

    if args.xml_report:
        bbs_args.append("--xml-report")

    bbs_args.extend(["--timeout", str(args.timeout)])

    cwd = project_dir if project_dir else Path.cwd()

    print("Running tests...")
    print(f"  UFID: {env_dict.get('BDE_CMAKE_UFID', '?')}")

    result = bbs_bridge.call_bbs_build(
        "build",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)