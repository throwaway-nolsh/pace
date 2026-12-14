import json
import pathlib
import statistics
import sys

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

if len(sys.argv) < 2:
    print(f"Usage: {sys.argv[0]} <json file>")
    sys.exit(1)

with open(sys.argv[1]) as fp:
    data = json.load(fp)

BLUE = "#1f5fa8"
ORANGE = "#e8862a"


def size_label(n):
    if n >= 1_000_000:
        return f"{n // 1_000_000} MB"
    if n >= 1_000:
        return f"{n // 1_000} KB"
    return f"{n} B"


def time_label(ms):
    if ms >= 1000:
        return f"{ms / 1000:.1f} s"
    if ms >= 10:
        return f"{ms:.0f} ms"
    if ms >= 1:
        return f"{ms:.1f} ms"
    return f"{ms * 1000:.0f} µs"


def tick_label(ms):
    if ms >= 1000:
        return f"{ms / 1000:g} s"
    if ms >= 1:
        return f"{ms:g} ms"
    return f"{ms * 1000:g} µs"


sizes = sorted(int(s) for s in data)
labels = [size_label(s) for s in sizes]
times_ms = [[t * 1000 for t in data[str(s)]] for s in sizes]
mbits = [[s * 8 / (t / 1000) / 1_000_000 for t in ms] for s, ms in zip(sizes, times_ms)]
median_ms = [statistics.median(ms) for ms in times_ms]
median_mbit = [statistics.median(m) for m in mbits]
iterations = len(times_ms[0])

overhead_ms = median_ms[0]
overhead_share = [min(100, overhead_ms / ms * 100) for ms in median_ms]

print(f"Overhead pro Nachricht: {time_label(overhead_ms)}\n")
print(f"{'Größe':>8} {'Zeit':>10} {'Mbit/s':>9} {'Overhead':>9}")
for lbl, ms, mbit, share in zip(labels, median_ms, median_mbit, overhead_share):
    print(f"{lbl:>8} {time_label(ms):>10} {mbit:>9.1f} {share:>8.0f} %")

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, (top, bottom) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
fig.suptitle(f"Punkt-zu-Punkt (Ping-Pong) · {iterations} Iterationen · Overhead {time_label(overhead_ms)}",
             fontsize=13, fontweight="bold")

dominated = sum(1 for share in overhead_share if share > 50)
for ax in (top, bottom):
    if dominated:
        ax.axvspan(-0.5, dominated - 0.5, color=ORANGE, alpha=0.08, label="Overhead > 50 %")
    ax.grid(True, axis="y", alpha=0.3)

for i in range(iterations):
    top.plot(labels, [m[i] for m in mbits], color=BLUE, alpha=0.12, linewidth=1)
top.plot(labels, median_mbit, color=BLUE, marker="o", linewidth=2.5, label="Median")
for x, y in zip(labels, median_mbit):
    top.annotate(f"{y:.1f}" if y < 10 else f"{y:.0f}", (x, y), textcoords="offset points",
                 xytext=(0, 9), ha="center", fontsize=8, color=BLUE)
top.set_ylim(0, max(max(m) for m in mbits) * 1.15)
top.set_ylabel("Mbit/s")
top.set_title("Übertragungsgeschwindigkeit", loc="left")
top.legend(loc="upper left", frameon=False)

for i in range(iterations):
    bottom.plot(labels, [m[i] for m in times_ms], color=BLUE, alpha=0.12, linewidth=1)
bottom.plot(labels, median_ms, color=BLUE, marker="o", linewidth=2.5, label="Median")
bottom.axhline(overhead_ms, color=ORANGE, linestyle="--", linewidth=1.5, label="Overhead pro Nachricht")
for x, y in zip(labels, median_ms):
    bottom.annotate(time_label(y), (x, y), textcoords="offset points",
                    xytext=(0, 9), ha="center", fontsize=8, color=BLUE)
bottom.set_yscale("log")
bottom.yaxis.set_major_formatter(FuncFormatter(lambda v, _: tick_label(v)))
bottom.set_ylim(top=max(max(m) for m in times_ms) * 3)
bottom.set_ylabel("Zeit pro Übertragung")
bottom.set_xlabel("Datengröße")
bottom.set_title("Tatsächliche Übertragungszeit (eine Richtung)", loc="left")
bottom.legend(loc="upper left", frameon=False)

fig.tight_layout()
png = pathlib.Path(sys.argv[1]).with_suffix(".png")
fig.savefig(png, dpi=150)
print(f"\nBild gespeichert: {png}")
plt.show()
