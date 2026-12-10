"""Run the complete fourth-level certificate suite using this interpreter."""
from pathlib import Path
import subprocess
import sys


PROGRAMS = (
    "verify_cover_four.py",
    "verify_rows.py",
    "verify_heavy_links.py",
    "verify_spanned_kernels.py",
    "verify_pair_absorption.py",
    "verify_inherited_endpoint.py",
    "verify_inherited_traces.py",
)


def main():
    directory = Path(__file__).resolve().parent / "verifiers"
    installed = {path.name for path in directory.glob("verify_*.py")}
    if installed != set(PROGRAMS):
        raise RuntimeError("Verifier manifest mismatch: " + str(sorted(installed ^ set(PROGRAMS))))
    flags = ["-I"] if sys.flags.isolated else []
    flags.append("-B")
    if sys.flags.optimize:
        flags.append("-" + "O" * sys.flags.optimize)
    for program in PROGRAMS:
        print("Running " + program, flush=True)
        subprocess.run([sys.executable, *flags, str(directory / program)], check=True)
    print("PASS: all 7 rank-four verifiers.")


if __name__ == "__main__":
    main()
