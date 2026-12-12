"""Generate the CycloneDX inventory of the QISA wheel payload using only Python."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import tomllib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "sbom/qisa.cdx.json"


def inventory(root: Path) -> dict:
    project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
    if project.get("dependencies") or "dependencies" in project.get("dynamic", []):
        raise ValueError("List runtime dependencies in the SBOM before shipping")
    name, version = project["name"], project["version"]
    purl = f"pkg:pypi/{name}@{version}"
    payload = root / "src/qisa"
    components = []
    for file in sorted(payload.rglob("*"), key=lambda p: p.as_posix()):
        if not file.is_file() or "__pycache__" in file.parts or file.suffix in (".pyc", ".pyo"):
            continue
        path = file.relative_to(root / "src").as_posix()
        components.append(
            {
                "type": "file",
                "name": path,
                "hashes": [{"alg": "SHA-256", "content": sha256(file.read_bytes()).hexdigest()}],
            }
        )
    if not components:
        raise ValueError("Missing package files")
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": {
                "type": "library",
                "bom-ref": purl,
                "name": name,
                "version": version,
                "purl": purl,
                "licenses": [{"license": {"name": "MIT"}}],
                "components": components,
            }
        },
        "dependencies": [{"ref": purl, "dependsOn": []}],
    }


def check_wheel(bom: dict, path: Path) -> None:
    files = bom["metadata"]["component"]["components"]
    expected = {item["name"]: item["hashes"][0]["content"] for item in files}
    with ZipFile(path) as wheel:
        names = [
            n
            for n in wheel.namelist()
            if not n.endswith("/") and not n.split("/", 1)[0].endswith(".dist-info")
        ]
        if sorted(names) != sorted(expected) or any(
            sha256(wheel.read(n)).hexdigest() != expected[n] for n in names
        ):
            raise ValueError("Wheel contents differ from the runtime inventory")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if the tracked inventory differs"
    )
    parser.add_argument("--wheel", type=Path, help="compare a built wheel with package files")
    args = parser.parse_args()
    bom = inventory(ROOT)
    data = (json.dumps(bom, indent=2) + "\n").encode("utf-8")
    if args.wheel:
        check_wheel(bom, args.wheel)
    if args.check or args.wheel:
        if OUTPUT.read_bytes() != data:
            parser.error("SBOM is stale. Review changes and rebuild with tools/build_sbom.py")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(data)
    print(sha256(data).hexdigest(), OUTPUT.name)


if __name__ == "__main__":
    main()
