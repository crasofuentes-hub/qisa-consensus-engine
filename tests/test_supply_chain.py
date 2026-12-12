import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.build_sbom import check_wheel, inventory


def test_runtime_inventory():
    assert inventory(Path(".")) == json.loads(Path("sbom/qisa.cdx.json").read_bytes())


def test_inventory_rejects_changed_or_extra_files(tmp_path):
    metadata = tmp_path / "pyproject.toml"
    metadata.write_text('[project]\nname="sample"\nversion="1"\n')
    package = tmp_path / "src/qisa"
    package.mkdir(parents=True)
    (package / "example.py").write_bytes(b"original")
    bom = inventory(tmp_path)
    wheel = tmp_path / "sample.whl"
    for data, extra in [(b"original", False), (b"replacement", False), (b"original", True)]:
        with ZipFile(wheel, "w") as z:
            z.writestr("qisa/example.py", data)
            if extra:
                z.writestr("extra.py", b"extra")
        if data == b"original" and not extra:
            check_wheel(bom, wheel)
        else:
            with pytest.raises(ValueError, match="Wheel contents"):
                check_wheel(bom, wheel)
    metadata.write_text(metadata.read_text() + 'dependencies=["other"]\n')
    with pytest.raises(ValueError, match="runtime dependencies"):
        inventory(tmp_path)
