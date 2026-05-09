"""Simplexx++ CLI entry point."""

import argparse
import sys

from simplexx.commands import new, status, config, vcpkg, env
from simplexx.commands import configure, build_cmd, test, install, manage, tutorial


def main():
    parser = argparse.ArgumentParser(
        prog="simplexx++",
        description="Simplexx++ - BDE project management with vcpkg integration",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    new.setup_parser(subparsers.add_parser(
        "new", help="Create a new BDE-style C++ project"
    ))
    configure.setup_parser(subparsers.add_parser(
        "configure", help="Configure the project (wraps bbs_build configure)"
    ))
    build_cmd.setup_parser(subparsers.add_parser(
        "build", help="Build the project (wraps bbs_build build)"
    ))
    test.setup_parser(subparsers.add_parser(
        "test", help="Run tests (wraps bbs_build --tests run)"
    ))
    install.setup_parser(subparsers.add_parser(
        "install", help="Install the project (wraps bbs_build install)"
    ))
    env.setup_parser(subparsers.add_parser(
        "env", help="Manage build environment (wraps bbs_build_env)"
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
    manage.setup_parser(subparsers.add_parser(
        "manage", help="Manage project components, packages, and dependencies"
    ))
    tutorial.setup_parser(subparsers.add_parser(
        "tutorial", help="Show step-by-step tutorial with raylib example"
    ))

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    handlers = {
        "new": new.run,
        "configure": configure.run,
        "build": build_cmd.run,
        "test": test.run,
        "install": install.run,
        "env": env.run,
        "status": status.run,
        "config": config.run,
        "vcpkg": vcpkg.run,
        "manage": manage.run,
        "tutorial": tutorial.run,
    }

    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)