from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


NPM = "npm.cmd" if os.name == "nt" else "npm"

CHECKS = (
    ("frontend type check", (NPM, "run", "lint"), FRONTEND_DIR),
    ("frontend unit checks", (NPM, "test"), FRONTEND_DIR),
    ("frontend production build", (NPM, "run", "build"), FRONTEND_DIR),
    ("python compile check", (sys.executable, "-m", "compileall", "-q", "cbg_reader", "quality_checks", "scripts"), PROJECT_ROOT),
    (
        "python unit checks",
        (sys.executable, "-m", "unittest", "discover", "-s", "quality_checks", "-p", "*_checks.py", "-v"),
        PROJECT_ROOT,
    ),
    ("python tabnanny", (sys.executable, "-m", "tabnanny", "cbg_reader", "quality_checks", "scripts"), PROJECT_ROOT),
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the full local verification suite.")
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Skip the frontend production build when only a quick logic check is needed.",
    )
    args = parser.parse_args()

    for label, command, cwd in CHECKS:
        if args.skip_build and label == "frontend production build":
            print(f"\n==> SKIP {label}", flush=True)
            continue
        print(f"\n==> {label}", flush=True)
        print(f"    cwd: {cwd}", flush=True)
        print(f"    cmd: {' '.join(command)}", flush=True)
        completed = subprocess.run(command, cwd=cwd, check=False, stderr=subprocess.STDOUT)
        if completed.returncode != 0:
            print(f"\nFAILED: {label} exited with {completed.returncode}", file=sys.stderr)
            return completed.returncode
    print("\nAll checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
