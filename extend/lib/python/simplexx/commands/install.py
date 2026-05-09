"""Simplexx++ 'install' command - install the project via bbs_build."""

import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx import env_manager
from simplexx.commands import build_common


def setup_parser(parser):
    """Set up the argument parser for the 'install' command."""
    build_common.add_common_args(parser)
    parser.add_argument("--prefix", default="/opt/bb", help="Install prefix (default: /opt/bb)")
    parser.add_argument("--install-dir", help="Specific install directory")
    parser.add_argument("--component", help="Install only a specific component")


def run(args):
    """Install the project using bbs_build install."""
    env_dict, info, project_dir = build_common.resolve_env(args)

    build_dir = env_manager.get_build_dir(project_dir, env_dict=env_dict)
    if not build_dir.exists():
        print(
            "Error: Build directory not found. Run 'simplexx++ configure' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    bbs_env = build_common.get_bbs_env(env_dict)

    bbs_args = ["install"]

    if args.install_dir:
        bbs_args.extend(["--install_dir", args.install_dir])

    if args.prefix:
        bbs_args.extend(["--prefix", args.prefix])

    if args.component:
        bbs_args.extend(["--component", args.component])

    cwd = project_dir if project_dir else Path.cwd()

    print("Installing project...")
    print(f"  Prefix: {args.prefix}")

    result = bbs_bridge.call_bbs_build(
        "install",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)