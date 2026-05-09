"""Bridge to BDE build system tools via subprocess.

Provides functions to:
- Find bbs_build_env and bbs_build executables
- Call bbs_build_env to compute environment variables
- Parse bbs_build_env output (export statements on stdout)
- Call bbs_build configure/build/install with proper environment
- List available compiler profiles
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_bbs_build_env():
    """Find the bbs_build_env executable.

    Search order:
    1. Relative to this file (bde-tools/bin/bbs_build_env)
    2. On PATH

    Returns:
        Path to bbs_build_env executable, or None if not found.
    """
    extend_root = Path(__file__).resolve().parent.parent.parent.parent
    bde_tools_bin = extend_root / "bin" / "bbs_build_env"
    if bde_tools_bin.is_file():
        return bde_tools_bin

    on_path = shutil.which("bbs_build_env")
    if on_path:
        return Path(on_path)

    return None


def find_bbs_build():
    """Find the bbs_build executable.

    Search order:
    1. Relative to this file (bde-tools/bin/bbs_build)
    2. On PATH

    Returns:
        Path to bbs_build executable, or None if not found.
    """
    extend_root = Path(__file__).resolve().parent.parent.parent.parent
    bde_tools_bin = extend_root / "bin" / "bbs_build"
    if bde_tools_bin.is_file():
        return bde_tools_bin

    on_path = shutil.which("bbs_build")
    if on_path:
        return Path(on_path)

    return None


def find_bde_build_system():
    """Find the BdeBuildSystem CMake modules directory.

    Search order:
    1. Relative to this file (bde-tools/BdeBuildSystem)
    2. On the system at common install locations

    Returns:
        Path to BdeBuildSystem directory, or None if not found.
    """
    extend_root = Path(__file__).resolve().parent.parent.parent.parent
    bde_build_system = extend_root / "BdeBuildSystem"
    if bde_build_system.is_dir():
        return bde_build_system

    refroot = os.environ.get("DISTRIBUTION_REFROOT", "/")
    system_path = Path(refroot) / "opt" / "bb" / "share" / "cmake" / "BdeBuildSystem"
    if system_path.is_dir():
        return system_path

    return None


def parse_bbs_env_output(stdout, stderr=""):
    """Parse bbs_build_env output into environment variable dict.

    bbs_build_env outputs:
    - stdout: 'export KEY=VALUE' lines
    - stderr: info messages (Effective ufid, Using build profile, etc.)

    Args:
        stdout: stdout output from bbs_build_env
        stderr: stderr output from bbs_build_env

    Returns:
        dict mapping env var names to values.
    """
    env = {}
    for line in stdout.strip().splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[len("export "):]
        if "=" in line:
            key, _, value = line.partition("=")
            value = value.strip('"').strip("'")
            env[key.strip()] = value
    return env


def parse_bbs_env_info(stderr):
    """Parse info messages from bbs_build_env stderr.

    Args:
        stderr: stderr output from bbs_build_env

    Returns:
        dict with 'ufid' and 'profile' keys (may be None)
    """
    info = {"ufid": None, "profile": None}
    for line in stderr.strip().splitlines():
        line = line.strip()
        if line.startswith("Effective ufid:"):
            info["ufid"] = line[len("Effective ufid:"):].strip()
        elif line.startswith("Using build profile:"):
            info["profile"] = line[len("Using build profile:"):].strip()
    return info


def get_build_env(ufid, profile=None):
    """Compute BDE build environment by calling bbs_build_env.

    Args:
        ufid: UFID string (e.g., 'dbg_64_cpp23')
        profile: Optional profile name (e.g., 'gcc-11')

    Returns:
        Tuple of (env_dict, info_dict) where:
        - env_dict maps env var names to values
        - info_dict has 'ufid' and 'profile' keys

    Raises:
        FileNotFoundError: If bbs_build_env cannot be found.
        RuntimeError: If bbs_build_env fails.
    """
    bbs_env = find_bbs_build_env()
    if bbs_env is None:
        raise FileNotFoundError(
            "Cannot find bbs_build_env. "
            "Make sure bde-tools is installed and on your PATH, "
            "or run Simplexx++ from within the bde-tools repository."
        )

    cmd = [str(bbs_env), "-u", ufid]
    if profile:
        cmd.extend(["-p", profile])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("bbs_build_env timed out after 30 seconds")

    if result.returncode != 0:
        raise RuntimeError(
            f"bbs_build_env failed with exit code {result.returncode}:\n"
            f"{result.stderr}"
        )

    env = parse_bbs_env_output(result.stdout)
    info = parse_bbs_env_info(result.stderr)

    return env, info


def list_profiles():
    """List available compiler profiles by calling bbs_build_env list.

    Returns:
        List of dicts with profile info.

    Raises:
        FileNotFoundError: If bbs_build_env cannot be found.
        RuntimeError: If bbs_build_env fails.
    """
    bbs_env = find_bbs_build_env()
    if bbs_env is None:
        raise FileNotFoundError("Cannot find bbs_build_env.")

    cmd = [str(bbs_env), "list"]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("bbs_build_env timed out after 30 seconds")

    if result.returncode != 0:
        raise RuntimeError(
            f"bbs_build_env list failed with exit code {result.returncode}:\n"
            f"{result.stderr}"
        )

    return parse_profile_list(result.stderr)


def parse_profile_list(output):
    """Parse the profile list output from bbs_build_env list.

    Args:
        output: stderr output from bbs_build_env list

    Returns:
        List of profile dicts.
    """
    profiles = []
    current = None

    for line in output.splitlines():
        line = line.rstrip()
        stripped = line.strip()

        m = re.match(r"\s+(\d+):\s+(\S+)(\s+\(default\))?", line)
        if m:
            if current:
                profiles.append(current)
            current = {
                "index": int(m.group(1)),
                "name": m.group(2),
                "is_default": bool(m.group(3)),
                "details": {},
            }
            continue

        if current and stripped:
            if stripped.startswith("Compiler type:"):
                current["details"]["compiler_type"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("C compiler:"):
                current["details"]["c_path"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("CXX compiler:"):
                current["details"]["cxx_path"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("Toolchain:"):
                current["details"]["toolchain"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("Properties:"):
                props_str = stripped.split(":", 1)[1].strip()
                try:
                    current["details"]["properties"] = json.loads(props_str)
                except json.JSONDecodeError:
                    current["details"]["properties"] = props_str
            elif stripped.startswith("Description:"):
                current["details"]["description"] = stripped.split(":", 1)[1].strip()

    if current:
        profiles.append(current)

    return profiles


def call_bbs_build(command, extra_args=None, env=None, cwd=None, verbose=False):
    """Call bbs_build with the given command and environment.

    Args:
        command: One of 'configure', 'build', 'install'
        extra_args: List of additional arguments to pass to bbs_build
        env: dict of environment variables (merged with os.environ)
        cwd: Working directory for the command
        verbose: If True, print the command before executing

    Returns:
        subprocess.CompletedProcess result

    Raises:
        FileNotFoundError: If bbs_build cannot be found.
    """
    bbs_build = find_bbs_build()
    if bbs_build is None:
        raise FileNotFoundError(
            "Cannot find bbs_build. "
            "Make sure bde-tools is installed and on your PATH, "
            "or run Simplexx++ from within the bde-tools repository."
        )

    cmd = [str(bbs_build), command]
    if extra_args:
        cmd.extend(extra_args)

    full_env = dict(os.environ)
    if env:
        full_env.update(env)

    if verbose:
        env_preview = {
            k: v for k, v in full_env.items()
            if k.startswith("BBS_") or k.startswith("BDE_")
            or k in ("CC", "CXX", "VCPKG_ROOT", "DISTRIBUTION_REFROOT")
        }
        print(f"Running: {' '.join(cmd)}")
        if env_preview:
            print(f"  Environment: {env_preview}")

    try:
        return subprocess.run(
            cmd,
            env=full_env,
            cwd=str(cwd) if cwd else None,
        )
    except FileNotFoundError:
        print(
            f"Error: Cannot execute '{cmd[0]}'. "
            "Make sure bde-tools is installed and on your PATH.",
            file=sys.stderr,
        )
        sys.exit(1)


def get_bbs_build_env_marker_env(env_dict):
    """Build a minimal environment dict needed by bbs_build.

    bbs_build requires BBS_ENV_MARKER=ON and various BDE_* variables.

    Args:
        env_dict: dict from parse_bbs_env_output or get_build_env

    Returns:
        dict with the required BDE environment variables
    """
    required_keys = [
        "BBS_ENV_MARKER",
        "BDE_CMAKE_UPLID",
        "BDE_CMAKE_UFID",
        "BDE_CMAKE_BUILD_DIR",
        "BDE_CMAKE_INSTALL_DIR",
        "PREFIX",
        "CC",
        "CXX",
    ]

    result = {}
    for key in required_keys:
        if key in env_dict:
            result[key] = env_dict[key]

    optional_keys = [
        "BDE_CMAKE_TOOLCHAIN",
        "PKG_CONFIG_PATH",
    ]
    for key in optional_keys:
        if key in env_dict:
            result[key] = env_dict[key]

    return result