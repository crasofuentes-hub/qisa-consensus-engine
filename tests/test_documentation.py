"""Keep release documentation consistent with the runnable examples and fixtures."""

from pathlib import Path
import re
import runpy

from benchmarks import bench_adversarial


def test_readme_quick_start(capsys):
    readme = Path("README.md").read_text(encoding="utf8")
    example = Path("examples/quickstart.py")
    snippet = re.search(r"^```python\n(.*?)^```$", readme, re.M | re.S)
    output = re.search(r"^```text\n(.*?)^```$", readme, re.M | re.S)
    assert snippet and snippet[1] == example.read_text(encoding="utf8")
    runpy.run_path(str(example))
    assert output and output[1] == capsys.readouterr().out


def test_markdown_integrity():
    pages = list(Path(".").glob("*.md"))
    for directory in ("docs", "tools", "bench", "benchmarks", "paper", "arxiv", ".github"):
        pages.extend(p for p in Path(directory).rglob("*.md") if "_results" not in p.parts)
    for page in pages:
        text = page.read_text(encoding="utf-8-sig")
        assert not re.search(r"[\x00-\x09\x0b-\x1f\ufffd]", text), page
        assert "<<" not in text, page
        inside = False
        for line in text.splitlines():
            if line.startswith("```"):
                if inside:
                    assert line.strip() == "```", page
                inside = not inside
            elif not inside:
                for link in re.findall(r"\]\(([^)]+)\)", line):
                    if link.startswith(("https://", "http://", "#")):
                        continue
                    path = link.partition("#")[0]
                    assert "\\" not in path and (page.parent / path).exists(), (page, link)
        assert not inside, page


def test_adversarial_markdown_matches_runner(tmp_path, monkeypatch):
    # Isolate generated results from any existing developer run.
    monkeypatch.setattr(bench_adversarial, "__file__", str(tmp_path / "runner.py"))
    assert bench_adversarial.main() == 0
    generated = (tmp_path / "_results/results.md").read_text(encoding="utf8")
    assert generated == Path("benchmarks/RESULTS.md").read_text(encoding="utf8")
