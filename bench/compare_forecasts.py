"""One-month-ahead comparisons on a fixed historical series, with no network calls."""

from __future__ import annotations

import csv
from math import fsum
from pathlib import Path

from qisa import Opinion, aggregate


SERIES = Path(__file__).with_name("data") / "mauna_loa_monthly.csv"
SOURCES = ("last", "seasonal", "adjusted")
RULES = ("confidence", "median", "weighted_majority")


def load_series(path: Path = SERIES) -> list[float]:
    with path.open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    months = ["2009-12"] + [f"{y}-{m:02d}" for y in range(2010, 2022) for m in range(1, 13)]
    if [row["month"] for row in rows] != months:
        raise ValueError("Expected consecutive observations from 2009-12 through 2021-12")
    values = [float(row["average_ppm"]) for row in rows]
    if not all(0 < x < 1000 for x in values):
        raise ValueError("Missing or invalid monthly mean")
    return values


def proposals(history: list[float]) -> tuple[float, float, float]:
    """Last observation, same month last year, and last year's monthly change."""
    return history[-1], history[-12], history[-1] + (history[-12] - history[-13])


def predict(history: list[float]) -> dict[str, float | None]:
    if len(history) < 25:
        raise ValueError("Need 13 lags and 12 completed evaluation months")
    # Evaluate each source using only months completed before the forecast.
    prior = [(proposals(history[:i]), history[i]) for i in range(len(history) - 12, len(history))]
    values = proposals(history)
    weights = [
        1 / (1 + fsum(abs(forecast[k] - truth) for forecast, truth in prior) / 12)
        for k in range(len(SOURCES))
    ]
    votes = [Opinion(n, {"x_target": v}, w) for n, v, w in zip(SOURCES, values, weights)]
    return {
        **dict(zip(SOURCES, values)),
        "mean": fsum(values) / len(values),
        "weighted_mean": fsum(v * w for v, w in zip(values, weights)) / fsum(weights),
        **{rule: aggregate(votes, method=rule).value for rule in RULES},
    }


def compare(series: list[float]) -> list[dict]:
    if len(series) <= 25:
        raise ValueError("Need at least one evaluation month")
    errors: dict[str, list[float]] = {}
    common: dict[str, list[float]] = {}
    for i in range(25, len(series)):
        forecasts = predict(series[:i])
        complete = all(value is not None for value in forecasts.values())
        for name, value in forecasts.items():
            bucket = errors.setdefault(name, [])
            matched = common.setdefault(name, [])
            if value is not None:
                error = abs(value - series[i])
                bucket.append(error)
                if complete:
                    matched.append(error)
    return [
        {
            "method": name,
            "decisions": len(values),
            "abstentions": len(series) - 25 - len(values),
            "mae_ppm": round(fsum(values) / len(values), 6) if values else None,
            "matched_count": len(common[name]),
            "matched_mae_ppm": round(fsum(common[name]) / len(common[name]), 6)
            if common[name]
            else None,
        }
        for name, values in errors.items()
    ]


def table(rows: list[dict]) -> str:
    lines = [
        f"| Method | Decisions | Abstentions | MAE (ppm) | MAE on {rows[0]['matched_count']} common months (ppm) |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        error = "—" if row["mae_ppm"] is None else f"{row['mae_ppm']:.6f}"
        common = "—" if row["matched_mae_ppm"] is None else f"{row['matched_mae_ppm']:.6f}"
        lines.append(
            f"| `{row['method']}` | {row['decisions']} | {row['abstentions']} | {error} | {common} |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(table(compare(load_series())))
