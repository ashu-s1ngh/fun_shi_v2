import ast
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import deskcat

from .conftest import PROJECT_ROOT, TMP_ROOT

# Imports every module under deskcat/ except the two window layers and the
# launcher, then prints the system and window libraries that got loaded.
PROBE = """
import importlib, pathlib, sys
root = pathlib.Path(sys.argv[1])
for path in sorted((root / "deskcat").rglob("*.py")):
    parts = path.relative_to(root).with_suffix("").parts
    if "macos" in parts or "windows" in parts or parts[-1] == "__main__":
        continue
    importlib.import_module(".".join(p for p in parts if p != "__init__"))
banned = ("AppKit", "objc", "Foundation", "tkinter", "_tkinter", "ctypes", "_ctypes", "winreg", "msvcrt")
print(",".join(m for m in banned if m in sys.modules))
"""

BANNED_IN_LOGIC = {"AppKit", "objc", "Foundation", "tkinter", "_tkinter", "ctypes", "_ctypes", "winreg", "msvcrt"}


def banned_imports_written_in(root):
    """Every banned import statement in the logic, also inside a function."""
    found = []
    for path in sorted((root / "deskcat").rglob("*.py")):
        parts = path.relative_to(root).parts
        if "macos" in parts or "windows" in parts:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            found += [f"{path.name}: {name}" for name in names if name.split(".")[0] in BANNED_IN_LOGIC]
    return found


def frameworks_loaded_by(root):
    done = subprocess.run(
        [sys.executable, "-c", PROBE, str(root)],
        cwd=root,
        env={**os.environ, "PYTHONPATH": str(root)},
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_package_has_a_version():
    assert deskcat.__version__ == "0.1.0"


def test_temp_files_stay_inside_the_repo(tmp_path):
    assert Path(tempfile.gettempdir()) == TMP_ROOT
    assert TMP_ROOT in tmp_path.parents


def test_logic_modules_load_no_window_libraries():
    assert frameworks_loaded_by(PROJECT_ROOT) == ""


def test_the_framework_check_catches_an_offending_module(tmp_path):
    (tmp_path / "AppKit.py").write_text("")  # stand-in, found first on the path
    package = tmp_path / "deskcat"
    (package / "macos").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "macos" / "__init__.py").write_text("import AppKit\n")
    assert frameworks_loaded_by(tmp_path) == ""

    (package / "brain.py").write_text("import AppKit\n")
    assert "AppKit" in frameworks_loaded_by(tmp_path)


def test_no_logic_module_names_a_window_library_even_inside_a_function(tmp_path):
    assert banned_imports_written_in(PROJECT_ROOT) == []

    package = tmp_path / "deskcat"
    (package / "macos").mkdir(parents=True)
    (package / "macos" / "window.py").write_text("import AppKit\n")
    (package / "brain.py").write_text("def late():\n    from tkinter import Tk\n    import ctypes.util\n")
    assert banned_imports_written_in(tmp_path) == ["brain.py: tkinter", "brain.py: ctypes.util"]
