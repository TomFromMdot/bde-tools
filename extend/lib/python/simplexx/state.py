"""Global state management for Simplexx++.

Manages the global state directory (~/.simplexx/) which stores:
- config.json: Global configuration (vcpkg path, defaults, etc.)
- projects.json: Registry of all Simplexx++ projects
"""

import json
import os
from pathlib import Path

SIMPLEXX_DIR = Path.home() / ".simplexx"
CONFIG_FILE = SIMPLEXX_DIR / "config.json"
PROJECTS_FILE = SIMPLEXX_DIR / "projects.json"

DEFAULT_CONFIG = {
    "vcpkg_root": "",
    "default_cpp_standard": "cpp23",
    "default_build_type": "dbg",
    "default_bitness": 64,
    "default_compiler_profile": "",
    "bde_tools_path": "",
}


def ensure_state_dir():
    """Create the global state directory if it doesn't exist."""
    SIMPLEXX_DIR.mkdir(parents=True, exist_ok=True)


def load_config():
    """Load global configuration from ~/.simplexx/config.json.

    Returns:
        dict with configuration values.
    """
    if not CONFIG_FILE.exists():
        return dict(DEFAULT_CONFIG)
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)


def save_config(config):
    """Save global configuration to ~/.simplexx/config.json.

    Args:
        config: dict with configuration values.
    """
    ensure_state_dir()
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2, sort_keys=True)
        f.write("\n")


def load_projects():
    """Load projects registry from ~/.simplexx/projects.json.

    Returns:
        dict mapping project names to project info dicts.
    """
    if not PROJECTS_FILE.exists():
        return {}
    with open(PROJECTS_FILE, "r") as f:
        return json.load(f)


def save_projects(projects):
    """Save projects registry to ~/.simplexx/projects.json.

    Args:
        projects: dict mapping project names to project info dicts.
    """
    ensure_state_dir()
    with open(PROJECTS_FILE, "w") as f:
        json.dump(projects, f, indent=2, sort_keys=True)
        f.write("\n")


def register_project(name, path, cpp_standard, packages=None, vcpkg_deps=None):
    """Register a project in the global state.

    Args:
        name: Project name.
        path: Absolute path to the project directory.
        cpp_standard: BDE UFID standard flag (e.g., 'cpp23').
        packages: List of package names in the project.
        vcpkg_deps: List of vcpkg dependencies.
    """
    projects = load_projects()
    projects[name] = {
        "path": str(path),
        "cpp_standard": cpp_standard,
        "packages": packages or [],
        "vcpkg_deps": vcpkg_deps or [],
        "created_at": _timestamp(),
    }
    save_projects(projects)


def unregister_project(name):
    """Remove a project from the global state.

    Args:
        name: Project name to unregister.

    Returns:
        True if project was found and removed, False otherwise.
    """
    projects = load_projects()
    if name in projects:
        del projects[name]
        save_projects(projects)
        return True
    return False


def get_project(name):
    """Get project info by name.

    Args:
        name: Project name.

    Returns:
        dict with project info, or None if not found.
    """
    projects = load_projects()
    return projects.get(name)


def list_projects():
    """List all registered projects.

    Returns:
        dict of all projects.
    """
    return load_projects()


def _timestamp():
    """Return an ISO 8601 timestamp."""
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()