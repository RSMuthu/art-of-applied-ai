"""Draw the frontier by hand: uv run python -m bakeoff.chart"""

import json
import logging

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel("ERROR")  # any font will do
import matplotlib.pyplot as plt  # noqa: E402

from bakeoff.core import RESULTS, frontier, summary  # noqa: E402

BLUE, RED = "#2563eb", "#dc2626"


def draw(points, file):
    best = sorted(frontier(points), key=lambda p: p[2])
    with plt.xkcd():
        figure, axes = plt.subplots(figsize=(8, 4.5))
        axes.plot([p[2] for p in best], [p[1] * 100 for p in best], color=RED)
        for model, quality, seconds in points:
            axes.plot(seconds, quality * 100, "o", color=BLUE, fillstyle="none")
            axes.annotate(model.split("/")[-1], (seconds, quality * 100), color=BLUE,
                          xytext=(6, -16), textcoords="offset points")
        axes.set(xlabel="seconds for one answer", ylabel="right, in %", ylim=(0, 105))
        axes.set_xscale("log")
        figure.tight_layout()
        figure.savefig(file)
        plt.close(figure)


if __name__ == "__main__":
    file = RESULTS / "frontier.svg"
    draw([summary(json.loads(p.read_text())) for p in RESULTS.glob("*.json")], file)
    print("wrote", file)
