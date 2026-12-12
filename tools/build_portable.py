"""Build a dependency-free, deterministic Python zipapp from the source tree."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def build():
    path = ROOT / "dist" / "QISA.pyz"
    path.parent.mkdir(exist_ok=True)
    with ZipFile(path, "w") as archive:

        def add(name, contents):
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, contents, compress_type=ZIP_DEFLATED)

        add("__main__.py", b"from qisa.cli import main\nraise SystemExit(main())\n")
        add("LICENSE", (ROOT / "LICENSE").read_bytes())
        for f in sorted((ROOT / "src" / "qisa").rglob("*")):
            if f.is_file() and f.suffix in {".py", ".html", ".js", ".css", ".json"}:
                add(f.relative_to(ROOT / "src").as_posix(), f.read_bytes())
    print(path.name)


if __name__ == "__main__":
    build()
