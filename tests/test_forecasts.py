from hashlib import sha256
from pathlib import Path

import pytest
from bench.compare_forecasts import SERIES, compare, load_series, predict, proposals, table


def test_data_and_published_table():
    data = SERIES.read_text(encoding="ascii").encode("ascii")
    assert (
        sha256(data).hexdigest()
        == "adb809de72ab4bd53a86bf0178ea2e5cbddc2ba43fb4e15477b195f15358ed70"
    )
    series = load_series()
    rows = compare(series)
    assert len(series) == 145 and len(rows) == 8
    assert all(r["decisions"] + r["abstentions"] == 120 for r in rows)
    assert all(r["matched_count"] == 46 for r in rows)
    assert table(rows) in Path("docs/comparisons.md").read_text(encoding="utf8")
    for i in range(25, len(series)):
        forecast = predict(series[:i])
        assert forecast["confidence"] == forecast["adjusted"]
        assert forecast["weighted_majority"] in (None, forecast["adjusted"])


def test_no_lookahead(monkeypatch):
    import bench.compare_forecasts as bench

    samples = list(range(1, 30))
    seen = []
    original = bench.predict

    def record(history):
        seen.append(history.copy())
        return original(history)

    monkeypatch.setattr(bench, "predict", record)
    bench.compare(samples)
    assert seen == [samples[:i] for i in range(25, len(samples))]
    assert proposals(samples[:25]) == (25, 14, 26)


def test_abstentions_and_constant_series():
    rows = compare([1.0] * 30)
    assert all(row["matched_count"] == row["decisions"] == 5 for row in rows)
    assert all(row["mae_ppm"] == row["matched_mae_ppm"] == 0 for row in rows)
    history = [1.0] * 22 + [3.0, 2.0, 4.0]
    history[12:14] = [2.0, 1.0]
    no_vote = compare(history + [5.0])
    assert no_vote[-1]["decisions"] == 0
    assert no_vote[-1]["mae_ppm"] is None and all(r["matched_mae_ppm"] is None for r in no_vote)


def test_short_or_corrupt_history(tmp_path):
    with pytest.raises(ValueError):
        predict([1.0] * 24)
    with pytest.raises(ValueError):
        compare([1.0] * 25)
    source = SERIES.read_text(encoding="ascii")
    for bad in [source.replace("2009-12", "2010-01"), source.replace("387.63", "nan")]:
        path = tmp_path / "series.csv"
        path.write_text(bad, encoding="ascii")
        with pytest.raises(ValueError):
            load_series(path)
