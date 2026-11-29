"""Rebuild the published Rank IC chart from four aggregate observations."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "evidence" / "factor-rank-ic.csv"
DEFAULT_OUTPUT = ROOT / "assets" / "factor-results.png"


def load_values():
    with SOURCE.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    values = {
        (row["sample"], int(row["forward_hours"])): float(row["mean_rank_ic"])
        for row in rows
    }
    expected = {(sample, hours) for sample in ("discovery", "holdout") for hours in (4, 24)}
    if len(rows) != len(expected) or values.keys() != expected:
        raise ValueError("Expected one value per sample and forward window.")
    if any(not -1.0 <= value <= 1.0 for value in values.values()):
        raise ValueError("Rank IC must fall between -1 and 1.")
    return values


def draw_chart(values, output):
    paper = "#F5F2E9"
    ink = "#192840"
    blue = "#294D88"
    gray = "#8994A1"
    grid = "#D8D5CB"

    fig, ax = plt.subplots(figsize=(9.2, 4.5), facecolor=paper)
    fig.subplots_adjust(left=0.22, right=0.94, top=0.68, bottom=0.23)
    ax.set_facecolor(paper)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=grid, linewidth=0.7)
    ax.axvline(0, color=ink, linewidth=0.9)

    horizons = (4, 24)
    starts = (1.0, 0.0)
    labels = (
        ("discovery", "Discovery · Jan 2024–Dec 2025", 0.17, gray),
        ("holdout", "Holdout · Jan–Sep 2026", -0.17, blue),
    )
    for sample, label, offset, color in labels:
        scores = [values[sample, hours] for hours in horizons]
        positions = [start + offset for start in starts]
        ax.barh(positions, scores, height=0.24, color=color, label=label)
        for position, score in zip(positions, scores):
            ax.annotate(
                f"{score:.3f}".replace("-", "−"),
                (score, position),
                xytext=(-6, 0), textcoords="offset points",
                ha="right", va="center", fontsize=10, color=ink,
            )

    ax.set_xlim(-0.056, 0.001)
    ax.set_ylim(-0.48, 1.48)
    ax.set_yticks(starts, ("Next 4 hours", "Next 24 hours"), color=ink, fontsize=10)
    ax.xaxis.set_major_locator(FixedLocator((-0.05, -0.04, -0.03, -0.02, -0.01, 0)))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.02f}".replace("-", "−")))
    ax.set_xlabel("Mean Spearman rank IC", color=ink, fontsize=10, labelpad=8)
    ax.tick_params(length=0, colors=ink, pad=7)
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.text(0.065, 0.885, "Short-term rank reversal", color=ink, fontsize=21, weight="bold")
    fig.text(0.067, 0.807, "A 4-hour historical return factor across eligible crypto perpetuals", color=ink, fontsize=11)
    ax.legend(
        loc="lower left", bbox_to_anchor=(0.0, 1.04), ncol=2,
        frameon=False, labelcolor=ink, fontsize=9, borderaxespad=0,
    )
    fig.text(0.067, 0.072, "Snapshot frequency: 4 hours (UTC)  ·  Source: October 2026 factor study", color=ink, fontsize=9)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=150, facecolor=paper)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    draw_chart(load_values(), args.output)


if __name__ == "__main__":
    main()
