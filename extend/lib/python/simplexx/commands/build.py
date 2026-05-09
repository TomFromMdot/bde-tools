"""Simplexx++ build commands - configure, build, test, install.

These commands wrap bbs_build via subprocess, automatically managing
the BDE environment (BBS_ENV_MARKER, UFID, etc.) so the user does
not need to manually run eval $(bbs_build_env ...).
"""

import os
import sys
from pathlib import Path

from simplexx import bbs_bridge
from simplexx import env_manager


def setup_parser(parser):
    """Set up the argument parser for all build-related commands."""
    subparsers = parser.add_subparsers(dest="build_command")

    # --- configure ---
    configure_p = subparsers.add_parser(
        "configure", help="Configure the project (wraps bbs_build configure)"
    )
    _add_common_args(configure_p)
    configure_p.add_argument("--clean", action="store_true", help="Clean build directory before configuring")
    configure_p.add_argument("--generator", "-G", default="Ninja", help="CMake generator (default: Ninja)")
    configure_p.add_argument("--refroot", help="Path to distribution refroot")
    configure_p.add_argument("--prefix", default="/opt/bb", help="Install prefix (default: /opt/bb)")
    configure_p.add_argument("--cmake-flags", type=str, help="Comma-separated CMake flags")

    # --- build ---
    build_p = subparsers.add_parser(
        "build", help="Build the project (wraps bbs_build build)"
    )
    _add_common_args(build_p)
    build_p.add_argument("--targets", type=lambda x: x.split(","), help="Comma-separated list of build targets")
    build_p.add_argument("--tests", choices=["build", "run"], help="Build or run tests")
    build_p.add_argument("-j", "--jobs", type=int, default=0, help="Number of parallel jobs")
    build_p.add_argument("-k", "--keep-going", action="store_true", help="Keep going after errors")

    # --- test ---
    test_p = subparsers.add_parser(
        "test", help="Run tests (wraps bbs_build build --tests run)"
    )
    _add_common_args(test_p)
    test_p.add_argument("--target", help="Test target to run (e.g., mylib.t)")
    test_p.add_argument("--timeout", type=int, default=600, help="Test timeout in seconds (default: 600)")
    test_p.add_argument("--keep-going", "-k", action="store_true", help="Keep going after test failures")
    test_p.add_argument("--xml-report", action="store_true", help="Generate JUnit XML report")

    # --- install ---
    install_p = subparsers.add_parser(
        "install", help="Install the project (wraps bbs_build install)"
    )
    _add_common_args(install_p)
    install_p.add_argument("--prefix", default="/opt/bb", help="Install prefix (default: /opt/bb)")
    install_p.add_argument("--install-dir", help="Specific install directory")
    install_p.add_argument("--component", help="Install only a specific component")


def _add_common_args(parser):
    """Add common arguments shared by all build commands."""
    parser.add_argument("-u", "--ufid", help="UFID override (e.g., dbg_64_cpp23)")
    parser.add_argument("-p", "--profile", help="Compiler profile name (e.g., gcc-11)")
    parser.add_argument("--build-dir", help="Build directory override")
    parser.add_argument("--toolchain", help="CMake toolchain file path")
    parser.add_argument("--no-env-cache", action="store_true", help="Force re-computation of environment (ignore cache)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print commands before executing")


def run(args):
    """Execute the build command."""
    if args.build_command is None:
        print("Error: No build subcommand specified.", file=sys.stderr)
        print("Use: simplexx++ {configure,build,test,install}", file=sys.stderr)
        sys.exit(1)

    handlers = {
        "configure": _cmd_configure,
        "build": _cmd_build,
        "test": _cmd_test,
        "install": _cmd_install,
    }

    handler = handlers.get(args.build_command)
    if handler:
        handler(args)
    else:
        print(f"Unknown build command: {args.build_command}", file=sys.stderr)
        sys.exit(1)


def _resolve_env(args):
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


def _resolve_toolchain(args, env_dict, project_dir):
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
                from simplexx.env_manager import find_project_dir
                import platform

                os_type = platform.system().lower()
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
                build_type = "dbg" if "dbg" in (env_dict.get("BDE_CMAKE_UFID", "")) else "opt"
                extra_cmake_flags.append(f"-DVCPKG_MANIFEST_MODE=ON")

    return toolchain, extra_cmake_flags


def _find_vcpkg_root():
    """Find vcpkg root from config, env, or global install.

    Returns:
        Path to vcpkg root directory, or None.
    """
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


def _cmd_configure(args):
    """Configure the project using bbs_build configure."""
    env_dict, info, project_dir = _resolve_env(args)

    bbs_env = bbs_bridge.get_bbs_build_env_marker_env(env_dict)
    if "BBS_ENV_MARKER" not in bbs_env:
        bbs_env["BBS_ENV_MARKER"] = "ON"

    toolchain, extra_cmake_flags = _resolve_toolchain(args, env_dict, project_dir)

    bbs_args = ["configure"]

    if args.clean:
        bbs_args.append("--clean")

    if args.generator:
        bbs_args.extend(["-G", args.generator])

    if args.refroot:
        bbs_args.extend(["--refroot", args.refroot])

    if args.prefix:
        bbs_args.extend(["--prefix", args.prefix])

    if toolchain:
        bbs_args.extend(["--toolchain", toolchain])

    if args.build_dir:
        bbs_args.extend(["--build_dir", args.build_dir])

    if args.cmake_flags:
        for flag in args.cmake_flags.split(","):
            bbs_args.extend(["--cmake-flags", flag])

    for flag in extra_cmake_flags:
        bbs_args.extend(["--cmake-flags", flag])

    cwd = project_dir if project_dir else Path.cwd()

    print(f"Configuring project...")
    print(f"  UFID:      {env_dict.get('BDE_CMAKE_UFID', '?')}")
    print(f"  UPLID:     {env_dict.get('BDE_CMAKE_UPLID', '?')}")
    if toolchain:
        print(f"  Toolchain: {toolchain}")

    result = bbs_bridge.call_bbs_build(
        "configure",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)


def _cmd_build(args):
    """Build the project using bbs_build build."""
    env_dict, info, project_dir = _resolve_env(args)

    bbs_env = bbs_bridge.get_bbs_build_env_marker_env(env_dict)
    if "BBS_ENV_MARKER" not in bbs_env:
        bbs_env["BBS_ENV_MARKER"] = "ON"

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

    print(f"Building project...")
    print(f"  UFID: {env_dict.get('BDE_CMAKE_UFID', '?')}")

    result = bbs_bridge.call_bbs_build(
        "build",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)


def _cmd_test(args):
    """Run tests using bbs_build build --tests run."""
    env_dict, info, project_dir = _resolve_env(args)

    bbs_env = bbs_bridge.get_bbs_build_env_marker_env(env_dict)
    if "BBS_ENV_MARKER" not in bbs_env:
        bbs_env["BBS_ENV_MARKER"] = "ON"

    bbs_args = ["build", "--tests", "run"]

    if args.target:
        bbs_args.extend(["--targets", args.target])

    if args.keep_going:
        bbs_args.append("--keep-going")

    if args.xml_report:
        bbs_args.append("--xml-report")

    bbs_args.extend(["--timeout", str(args.timeout)])

    cwd = project_dir if project_dir else Path.cwd()

    print(f"Running tests...")
    print(f"  UFID: {env_dict.get('BDE_CMAKE_UFID', '?')}")

    result = bbs_bridge.call_bbs_build(
        "build",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)


def _cmd_install(args):
    """Install the project using bbs_build install."""
    env_dict, info, project_dir = _resolve_env(args)

    bbs_env = bbs_bridge.get_bbs_build_env_marker_env(env_dict)
    if "BBS_ENV_MARKER" not in bbs_env:
        bbs_env["BBS_ENV_MARKER"] = "ON"

    # bbs_build expects --prefix as a configure flag,
    # for install we need install_dir
    bbs_args = ["install"]

    if args.install_dir:
        bbs_args.extend(["--install_dir", args.install_dir])
    elif "BDE_CMAKE_INSTALL_DIR" in env_dict:
        pass  # already in env

    if args.prefix:
        bbs_args.extend(["--prefix", args.prefix])

    if args.component:
        bbs_args.extend(["--component", args.component])

    cwd = project_dir if project_dir else Path.cwd()

    print(f"Installing project...")
    print(f"  Prefix: {args.prefix}")

    result = bbs_bridge.call_bbs_build(
        "install",
        extra_args=bbs_args,
        env=bbs_env,
        cwd=str(cwd),
        verbose=args.verbose,
    )

    sys.exit(result.returncode)