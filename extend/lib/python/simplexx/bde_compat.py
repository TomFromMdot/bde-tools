"""BDE compatibility layer.

Maps Simplexx++ concepts to BDE build system conventions:
- C++ standard strings -> UFID flags
- Project structure -> BDE metadata files
- vcpkg dependencies -> BDE pkg-config integration
"""

CPP_STANDARD_MAP = {
    "c++98": "cpp03",
    "cpp03": "cpp03",
    "c++03": "cpp03",
    "c++0x": "cpp11",
    "c++11": "cpp11",
    "cpp11": "cpp11",
    "c++14": "cpp14",
    "cpp14": "cpp14",
    "c++1z": "cpp17",
    "c++17": "cpp17",
    "cpp17": "cpp17",
    "c++20": "cpp20",
    "cpp20": "cpp20",
    "c++23": "cpp23",
    "cpp23": "cpp23",
    "c++26": "cpp26",
    "cpp26": "cpp26",
    "c23": "cpp23",
    "23": "cpp23",
    "20": "cpp20",
    "17": "cpp17",
    "14": "cpp14",
    "11": "cpp11",
    "03": "cpp03",
}

VALID_UFID_STANDARDS = ["cpp03", "cpp11", "cpp14", "cpp17", "cpp20", "cpp23", "cpp26"]


def resolve_cpp_standard(std_input):
    """Resolve a C++ standard string to a BDE UFID flag.

    Args:
        std_input: A string like 'C23', 'c++23', 'cpp23', '23', etc.

    Returns:
        The BDE UFID flag string (e.g., 'cpp23'), or None if unrecognized.
    """
    key = std_input.lower().replace(" ", "").replace("+", "p")
    return CPP_STANDARD_MAP.get(key)


def default_ufid(cpp_standard, build_type="dbg", bitness=64):
    """Build a default UFID string from components.

    Args:
        cpp_standard: BDE UFID standard flag (e.g., 'cpp23')
        build_type: 'dbg' or 'opt'
        bitness: 64 or 32

    Returns:
        UFID string like 'dbg_64_cpp23'
    """
    if cpp_standard not in VALID_UFID_STANDARDS:
        raise ValueError(f"Invalid UFID standard: {cpp_standard}")
    return f"{build_type}_{bitness}_{cpp_standard}"


def uor_to_pc_name(uor_name):
    """Convert a BDE UOR name to pkg-config name.

    BDE uses underscores in UOR names, pkg-config uses dashes.
    e.g., 'myproject_core' -> 'myproject-core'
    """
    return uor_name.replace("_", "-")


def pc_to_uor_name(pc_name):
    """Convert a pkg-config name to BDE UOR name.

    e.g., 'myproject-core' -> 'myproject_core'
    """
    return pc_name.replace("-", "_")