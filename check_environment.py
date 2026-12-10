"""Check dependencies for Step 1; exit nonzero on failure."""
import importlib
import sys
from pathlib import Path

LIBRARIES = ["pandas", "scipy", "pdfplumber", "networkx", "pytest"]


def main():
    root = Path(__file__).resolve().parent
    if sys.version_info[:2] != (3, 12) or Path(sys.prefix).resolve() != (root / ".venv").resolve():
        print("Use this project's Python 3.12 .venv interpreter.")
        return 1
    print("Python:", sys.version.split()[0])
    print("Interpreter:", sys.executable)
    failed = []
    for name in LIBRARIES:
        try:
            importlib.import_module(name)
            print(f"[OK] {name}")
        except Exception as exc:
            failed.append(name)
            print(f"[FAILED] {name}: {exc}")
    root = Path(__file__).resolve().parent
    for name in ("data/raw", "data/processed", "src", "notebooks", "tests", "app", "outputs"):
        if not (root / name).is_dir():
            failed.append(name)
            print(f"[MISSING] {name}")
    if failed:
        print("Setup needs attention:", ", ".join(failed))
        return 1
    print("Environment is ready!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
