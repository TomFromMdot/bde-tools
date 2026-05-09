"""Environment management for Simplexx++.

Manages build environment variables computed from bbs_build_env:
- Compute env via bbs_bridge (subprocess to bbs_build_env)
- Cache env in .simplexx/env_cache.json
- Load cached env for build/test/install operations
- Convert env dict to eval-able shell exports
- Find project directory by walking up from cwd
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from simplexx import bde_compat
from simplexx import bbs_bridge

PROJECT_DIR_MARKER = ".simplexx"
PROJECT_CONFIG_FILE = "project.json"
ENV_CACHE_FILE = "env_cache.json"


def find_project_dir(start_dir=None):
    """Find the project directory by walking up from start_dir.

    Looks for .simplexx/project.json starting from start_dir and walking
    up to the filesystem root.

    Args:
        start_dir: Starting directory. Defaults to cwd.

    Returns:
        Path to project directory, or None if not found.
    """
    if start_dir is None:
        start_dir = Path.cwd()
    else:
        start_dir = Path(start_dir).resolve()

    current = start_dir
    while current != current.parent:
        project_file = current / PROJECT_DIR_MARKER / PROJECT_CONFIG_FILE
        if project_file.exists():
            return current
        current = current.parent

    project_file = current / PROJECT_DIR_MARKER / PROJECT_CONFIG_FILE
    if project_file.exists():
        return current

    return None


def find_project_dir_or_exit(start_dir=None):
    """Find project directory or exit with error message.

    Args:
        start_dir: Starting directory.

    Returns:
        Path to project directory.

    Raises:
        SystemExit: If not in a Simplexx++ project.
    """
    project_dir = find_project_dir(start_dir)
    if project_dir is None:
        print(
            "Error: Not in a Simplexx++ project directory.\n"
            "Could not find .simplexx/project.json in this or any parent directory.\n"
            "Run 'simplexx++ new <name> <standard>' to create a project first.",
            file=sys.stderr,
        )
        sys.exit(1)
    return project_dir


def load_project_config(project_dir):
    """Load project configuration from .simplexx/project.json.

    Args:
        project_dir: Path to the project directory.

    Returns:
        dict with project configuration.

    Raises:
        FileNotFoundError: If project.json does not exist.
    """
    config_path = Path(project_dir) / PROJECT_DIR_MARKER / PROJECT_CONFIG_FILE
    if not config_path.exists():
        raise FileNotFoundError(f"Project config not found: {config_path}")
    with open(config_path, "r") as f:
        return json.load(f)


def save_project_config(project_dir, config):
    """Save project configuration to .simplexx/project.json.

    Args:
        project_dir: Path to the project directory.
        config: dict with project configuration.
    """
    config_path = Path(project_dir) / PROJECT_DIR_MARKER / PROJECT_CONFIG_FILE
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
        f.write("\n")


def get_project_ufid(project_dir):
    """Get the default UFID for a project from its config.

    Args:
        project_dir: Path to the project directory.

    Returns:
        UFID string (e.g., 'dbg_64_cpp23')
    """
    config = load_project_config(project_dir)
    return config.get("default_ufid", "dbg_64_cpp23")


def compute_env(ufid=None, profile=None, project_dir=None):
    """Compute BDE build environment by calling bbs_build_env.

    If ufid is not provided, reads it from the project config.

    Args:
        ufid: UFID string. If None, reads from project config.
        profile: Optional profile name (e.g., 'gcc-11').
        project_dir: Project directory (needed if ufid not given).

    Returns:
        Tuple of (env_dict, info_dict).

    Raises:
        FileNotFoundError: If bbs_build_env not found or project not found.
        RuntimeError: If bbs_build_env fails.
    """
    if ufid is None:
        if project_dir is None:
            project_dir = find_project_dir_or_exit()
        ufid = get_project_ufid(project_dir)

    return bbs_bridge.get_build_env(ufid, profile)


def cache_env(project_dir, env_dict, info_dict):
    """Cache build environment to .simplexx/env_cache.json.

    Args:
        project_dir: Path to the project directory.
        env_dict: dict of environment variables from bbs_build_env.
        info_dict: dict with 'ufid' and 'profile' from bbs_build_env.
    """
    config_dir = Path(project_dir) / PROJECT_DIR_MARKER
    config_dir.mkdir(parents=True, exist_ok=True)

    cache = {
        "ufid": info_dict.get("ufid") or env_dict.get("BDE_CMAKE_UFID", ""),
        "profile": info_dict.get("profile", ""),
        "env": env_dict,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }

    cache_path = config_dir / ENV_CACHE_FILE
    with open(cache_path, "w") as f:
        json.dump(cache, f, indent=2)
        f.write("\n")

    return cache_path


def load_cached_env(project_dir):
    """Load cached build environment from .simplexx/env_cache.json.

    Args:
        project_dir: Path to the project directory.

    Returns:
        dict with 'ufid', 'profile', 'env', 'computed_at', or None if not found.
    """
    cache_path = Path(project_dir) / PROJECT_DIR_MARKER / ENV_CACHE_FILE
    if not cache_path.exists():
        return None

    try:
        with open(cache_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def clear_cached_env(project_dir):
    """Delete the cached build environment.

    Args:
        project_dir: Path to the project directory.

    Returns:
        True if the cache was deleted, False if it didn't exist.
    """
    cache_path = Path(project_dir) / PROJECT_DIR_MARKER / ENV_CACHE_FILE
    if cache_path.exists():
        cache_path.unlink()
        return True
    return False


def env_to_shell(env_dict):
    """Convert a dict of environment variables to eval-able shell export statements.

    Args:
        env_dict: dict mapping env var names to values.

    Returns:
        String of 'export KEY="VALUE"' lines suitable for eval.
    """
    lines = []
    for key, value in sorted(env_dict.items()):
        escaped_value = value.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'export {key}="{escaped_value}"')
    return "\n".join(lines)


def env_to_ps1(env_dict):
    """Convert a dict of env variables to PowerShell Set-Variable statements.

    Args:
        env_dict: dict mapping env var names to values.

    Returns:
        String of '$env:KEY = "VALUE"' lines for PowerShell.
    """
    lines = []
    for key, value in sorted(env_dict.items()):
        escaped_value = value.replace("\\", "\\\\").replace('"', '`"')
        lines.append(f'$env:{key} = "{escaped_value}"')
    return "\n".join(lines)


def get_build_dir(project_dir, env_dict=None, cached_env=None):
    """Determine the build directory for a project.

    Prefers BDE_CMAKE_BUILD_DIR from env, falls back to project_dir/_build.

    Args:
        project_dir: Path to the project directory.
        env_dict: Optional build environment dict.
        cached_env: Optional cached env dict.

    Returns:
        Path to the build directory.
    """
    if env_dict and "BDE_CMAKE_BUILD_DIR" in env_dict:
        return Path(env_dict["BDE_CMAKE_BUILD_DIR"])
    if cached_env and "BDE_CMAKE_BUILD_DIR" in cached_env.get("env", {}):
        return Path(cached_env["env"]["BDE_CMAKE_BUILD_DIR"])
    return Path(project_dir) / "_build"