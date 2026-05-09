"""Simplexx++ 'config' command - get or set global configuration."""

import argparse
import sys

from simplexx import state as state_mod


def setup_parser(parser):
    """Set up the argument parser for the 'config' command."""
    subparsers = parser.add_subparsers(dest="config_command")

    get_parser = subparsers.add_parser("get", help="Get a configuration value")
    get_parser.add_argument("key", help="Configuration key to get")

    set_parser = subparsers.add_parser("set", help="Set a configuration value")
    set_parser.add_argument("key", help="Configuration key to set")
    set_parser.add_argument("value", help="Value to set")

    list_parser = subparsers.add_parser("list", help="List all configuration values")

    subparsers.add_parser("reset", help="Reset configuration to defaults")


VALID_KEYS = list(state_mod.DEFAULT_CONFIG.keys())


def run(args):
    """Execute the 'config' command."""
    if args.config_command is None:
        args.config_command = "list"

    config = state_mod.load_config()

    if args.config_command == "get":
        key = args.key
        if key not in VALID_KEYS:
            print(f"Error: Invalid key '{key}'.", file=sys.stderr)
            print(f"Valid keys: {', '.join(VALID_KEYS)}", file=sys.stderr)
            sys.exit(1)
        value = config.get(key, "")
        print(f"{key}={value}")

    elif args.config_command == "set":
        key = args.key
        if key not in VALID_KEYS:
            print(f"Error: Invalid key '{key}'.", file=sys.stderr)
            print(f"Valid keys: {', '.join(VALID_KEYS)}", file=sys.stderr)
            sys.exit(1)
        config[key] = args.value
        state_mod.save_config(config)
        print(f"Set {key}={args.value}")

    elif args.config_command == "list":
        print("Simplexx++ Configuration")
        print("-" * 40)
        for key, value in sorted(config.items()):
            print(f"  {key}={value}")

    elif args.config_command == "reset":
        state_mod.save_config(dict(state_mod.DEFAULT_CONFIG))
        print("Configuration reset to defaults.")