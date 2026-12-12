"""Rebuild a reviewed Git commit twice and emit a local, unsigned JSON receipt."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root: Path, *args: str) -> None:
    env = {**os.environ, "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    for name in ("PYTHONPATH", "PYTEST_ADDOPTS", "COVERAGE_FILE", "COVERAGE_RCFILE"):
        env.pop(name, None)
    subprocess.run([sys.executable, *args], cwd=root, env=env, stdout=sys.stderr, check=True)


def build(root: Path) -> dict[str, str]:
    run(root, "-m", "hatchling", "build")
    run(root, "tools/build_portable.py")
    dist = root / "dist"
    (wheel,) = dist.glob("*.whl")
    (source,) = dist.glob("*.tar.gz")
    run(root, "tools/build_sbom.py", "--check", "--wheel", str(wheel))
    return {
        p.name: digest(p) for p in (wheel, source, dist / "QISA.pyz", root / "sbom/qisa.cdx.json")
    }


def measure(root: Path, temp: Path) -> dict:
    run(root, "-m", "ruff", "check", ".")
    run(root, "-m", "ruff", "format", "--check", ".")
    run(root, "-m", "mypy", "--strict", "src/qisa")
    junit = temp / "junit.xml"
    coverage = temp / "coverage.json"
    run(
        root,
        "-m",
        "pytest",
        "-ra",
        "--cov=src/qisa",
        "--cov-fail-under=95",
        f"--cov-report=json:{coverage}",
        f"--junitxml={junit}",
    )
    cases = ElementTree.parse(junit).findall(".//testcase")
    if not cases or any(c.find("skipped") is not None for c in cases):
        raise ValueError("Expected a non-empty test suite with no skips")
    totals = json.loads(coverage.read_bytes())["totals"]
    return {
        "tests_passed": len(cases),
        "statements": totals["num_statements"],
        "missing": totals["missing_lines"],
        "coverage_percent": totals["percent_covered"],
        "minimum_percent": 95,
    }


def verify(temp: Path) -> dict:
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Review a clean checkout. Only committed code is tested")
    archive = temp / "commit.zip"
    git("archive", "--format=zip", "-o", str(archive), commit)
    first, second = temp / "first", temp / "second"
    with ZipFile(archive) as snapshot:
        for path in (first, second):
            snapshot.extractall(path)
    artifacts = build(first)
    if artifacts != build(second):
        raise ValueError("Artifact hashes differ across builds")
    checks = measure(first, temp)
    project = tomllib.loads((first / "pyproject.toml").read_text("utf-8"))["project"]
    return {
        "schema": "qisa.local-check/1",
        "commit": commit,
        "git_tree": git("rev-parse", commit + "^{tree}"),
        "version": project["version"],
        "platform": platform.system(),
        "python": platform.python_version(),
        "tools": {
            p: version(p) for p in ("ruff", "mypy", "pytest", "coverage", "hypothesis", "hatchling")
        },
        "dev_lock_sha256": digest(first / "uv-dev.lock"),
        **checks,
        "matching_builds": 2,
        "sha256": artifacts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, required=True, help="new JSON file outside tracked files"
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new file for the receipt")
    with TemporaryDirectory(prefix="qisa-check-") as folder:
        receipt = verify(Path(folder))
    payload = json.dumps(receipt, sort_keys=True, indent=2) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as file:
        file.write(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
