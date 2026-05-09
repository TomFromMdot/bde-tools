"""Shared build environment logic for configure/build/test/install commands."""

import os
import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx import env_manager


def add_common_args(parser):
    """Add common arguments shared by all build-related commands."""
    parser.add_argument("-u", "--ufid", help="UFID override (e.g., dbg_64_cpp23)")
    parser.add_argument("-p", "--profile", help="Compiler profile name (e.g., gcc-11)")
    parser.add_argument("--build-dir", help="Build directory override")
    parser.add_argument("--toolchain", help="CMake toolchain file path")
    parser.add_argument("--no-env-cache", action="store_true", help="Force re-computation of environment (ignore cache)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print commands before executing")


def resolve_env(args):
    """Resolve the build environment, using cache or computing fresh.

    Returns:
        Tuple of (env_dict, info_dict, project_dir)
    """
    project_dir = None
    project_dir_found = env_manager.find_project_dir()

    if project_dir_found:
        project_dir = project_dir_found

    ufid = args.ufid
    profile = args.profile

    use_cache = not args.no_env_cache

    if use_cache and project_dir and ufid is None and profile is None:
        cached = env_manager.load_cached_env(project_dir)
        if cached:
            env_dict = cached.get("env", {})
            info = {
                "ufid": cached.get("ufid"),
                "profile": cached.get("profile"),
            }
            return env_dict, info, project_dir

    if ufid is None and project_dir:
        ufid = env_manager.get_project_ufid(project_dir)

    try:
        env_dict, info = env_manager.compute_env(ufid=ufid, profile=profile, project_dir=project_dir)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if project_dir:
        env_manager.cache_env(project_dir, env_dict, info)

    return env_dict, info, project_dir


def resolve_toolchain(args, env_dict, project_dir):
    """Determine the toolchain, including vcpkg chaining if needed.

    Returns:
        Tuple of (toolchain_path, extra_cmake_flags)
    """
    toolchain = args.toolchain
    extra_cmake_flags = []

    if toolchain:
        p = Path(toolchain)
        if not p.is_file():
            bde_bs = bbs_bridge.find_bde_build_system()
            if bde_bs:
                import platform as _platform

                os_type = _platform.system().lower()
                if os_type == "darwin":
                    os_type = "darwin"
                elif os_type == "linux":
                    os_type = "linux"
                elif os_type == "windows":
                    os_type = "win32"

                candidate = bde_bs / "toolchains" / os_type / f"{toolchain}.cmake"
                if candidate.is_file():
                    toolchain = str(candidate)
                else:
                    candidate2 = bde_bs / "toolchains" / f"{toolchain}.cmake"
                    if candidate2.is_file():
                        toolchain = str(candidate2)
                    else:
                        print(f"Warning: Toolchain file not found: {toolchain}", file=sys.stderr)

    bde_toolchain = env_dict.get("BDE_CMAKE_TOOLCHAIN")
    vcpkg_root = _find_vcpkg_root()

    if vcpkg_root and project_dir:
        from simplexx import vcpkg as vcpkg_mod

        vcpkg_toolchain = str(Path(vcpkg_root) / "scripts" / "buildsystems" / "vcpkg.cmake")
        if Path(vcpkg_toolchain).exists():
            chained_toolchain = vcpkg_mod.write_toolchain_cmake(
                project_dir, vcpkg_toolchain, bde_toolchain
            )
            toolchain = str(chained_toolchain)

            project_config = env_manager.load_project_config(project_dir)
            vcpkg_deps = project_config.get("vcpkg_deps", [])
            if vcpkg_deps:
                extra_cmake_flags.append("-DVCPKG_MANIFEST_MODE=ON")

    return toolchain, extra_cmake_flags


def get_bbs_env(env_dict):
    """Get the BBS environment dict with BBS_ENV_MARKER set."""
    bbs_env = bbs_bridge.get_bbs_build_env_marker_env(env_dict)
    if "BBS_ENV_MARKER" not in bbs_env:
        bbs_env["BBS_ENV_MARKER"] = "ON"
    return bbs_env


def _find_vcpkg_root():
    """Find vcpkg root from config, env, or global install."""
    from simplexx import state as state_mod
    from simplexx import vcpkg as vcpkg_mod

    config = state_mod.load_config()

    if config.get("vcpkg_root"):
        vcpkg_root = Path(config["vcpkg_root"])
        if vcpkg_root.exists():
            return str(vcpkg_root)

    env_root = os.environ.get("VCPKG_ROOT")
    if env_root and Path(env_root).exists():
        return env_root

    vcpkg_exe = vcpkg_mod.find_vcpkg(config)
    if vcpkg_exe:
        return str(vcpkg_exe.parent)

    return None