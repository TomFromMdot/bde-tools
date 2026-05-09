"""Simplexx++ CLI entry point."""

import argparse
import sys

from simplexx.commands import new, status, config, vcpkg, env, build


def main():
    parser = argparse.ArgumentParser(
        prog="simplexx++",
        description="Simplexx++ - BDE project management with vcpkg integration",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    new.setup_parser(subparsers.add_parser(
        "new", help="Create a new BDE-style C++ project"
    ))
    status.setup_parser(subparsers.add_parser(
        "status", help="Show global state of all Simplexx++ projects"
    ))
    config.setup_parser(subparsers.add_parser(
        "config", help="Get or set global configuration"
    ))
    vcpkg.setup_parser(subparsers.add_parser(
        "vcpkg", help="Manage vcpkg dependencies"
    ))
    env.setup_parser(subparsers.add_parser(
        "env", help="Manage build environment (wraps bbs_build_env)"
    ))
    build.setup_parser(subparsers.add_parser(
        "build", help="Configure, build, test, and install (wraps bbs_build)"
    ))

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    handlers = {
        "new": new.run,
        "status": status.run,
        "config": config.run,
        "vcpkg": vcpkg.run,
        "env": env.run,
        "build": build.run,
    }

    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)