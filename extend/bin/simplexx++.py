import sys
import os

from pathlib import Path

extend_root = Path(__file__).resolve().parent.parent

bde_lib = extend_root.parent / "lib" / "python"
extend_lib = extend_root / "lib" / "python"

sys.path = [str(bde_lib), str(extend_lib)] + sys.path

from simplexx.cli import main

if __name__ == "__main__":
    main()