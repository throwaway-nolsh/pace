import json
import pathlib
import statistics
import sys

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

if len(sys.argv) < 2:
    print(f"Usage: {sys.argv[0]} <json file>")
    sys.exit(1)

path = pathlib.Path(sys.argv[1])
with open(path) as fp:
    data = json.load(fp)

COLORS = {"bcast": "#1f5fa8", "scatter": "#2e9e5b"}
NAMES = {"bcast": "Broadcast", "scatter": "Scatter"}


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


processes = data["processes"]
ops = [op for op in ("bcast", "scatter") if op in data]
sizes = sorted(int(s) for s in data[ops[0]] if int(s) > 0)
labels = [size_label(s) for s in sizes]

sent_factor = {"bcast": processes - 1, "scatter": (processes - 1) / processes}

results = {}
for op in ops:
    times_ms = [[t * 1000 for t in data[op][str(s)]] for s in sizes]
    mbits = [[s * sent_factor[op] * 8 / (t / 1000) / 1_000_000 for t in ms] for s, ms in zip(sizes, times_ms)]
    results[op] = {
        "times_ms": times_ms,
        "mbits": mbits,
        "median_ms": [statistics.median(ms) for ms in times_ms],
        "median_mbit": [statistics.median(m) for m in mbits],
    }
iterations = len(results[ops[0]]["times_ms"][0])
overhead_ms = {op: results[op]["median_ms"][0] for op in ops}

print(f"{processes} Prozesse, {iterations} Iterationen")
for op in ops:
    print(f"Overhead {NAMES[op]}: {time_label(overhead_ms[op])}")
print()
header = f"{'Größe':>8}"
for op in ops:
    header += f"{NAMES[op] + ' Zeit':>17}{'Netz':>12}"
if len(ops) == 2:
    header += f"{'Bcast/Scatter':>15}"
print(header)
for i, lbl in enumerate(labels):
    row = f"{lbl:>8}"
    for op in ops:
        row += f"{time_label(results[op]['median_ms'][i]):>17}{results[op]['median_mbit'][i]:>8.0f} Mb/s"
    if len(ops) == 2:
        row += f"{results['bcast']['median_ms'][i] / results['scatter']['median_ms'][i]:>14.1f}x"
    print(row)

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, (top, bottom) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
fig.suptitle(f"{' vs. '.join(NAMES[op] for op in ops)} · {processes} Handys · {iterations} Iterationen",
             fontsize=13, fontweight="bold")

for op in ops:
    r, color = results[op], COLORS[op]
    for i in range(iterations):
        top.plot(labels, [m[i] for m in r["mbits"]], color=color, alpha=0.12, linewidth=1)
        bottom.plot(labels, [m[i] for m in r["times_ms"]], color=color, alpha=0.12, linewidth=1)
    top.plot(labels, r["median_mbit"], color=color, marker="o", linewidth=2.5, label=NAMES[op])
    bottom.plot(labels, r["median_ms"], color=color, marker="o", linewidth=2.5, label=NAMES[op])
    bottom.axhline(overhead_ms[op], color=color, linestyle="--", linewidth=1.2, alpha=0.7,
                   label=f"Overhead {NAMES[op]} ({time_label(overhead_ms[op])})")

explanation = []
if "bcast" in ops:
    explanation.append(f"Broadcast: jedes der {processes - 1} anderen Handys bekommt alles  →  {processes - 1} × Datengröße")
if "scatter" in ops:
    explanation.append(f"Scatter: jedes Handy bekommt 1/{processes}  →  {processes - 1}/{processes} × Datengröße")
top.text(0.012, 0.66, "Übers Netz geschickt:\n" + "\n".join(explanation), transform=top.transAxes,
         ha="left", va="top", fontsize=9, color="#444",
         bbox={"boxstyle": "round,pad=0.5", "facecolor": "white", "edgecolor": "#ccc"})
top.set_ylim(0, max(max(m) for op in ops for m in results[op]["mbits"]) * 1.15)
top.set_ylabel("Mbit/s")
top.set_title("Netzwerk-Durchsatz  (tatsächlich übertragene Daten / Zeit)", loc="left")
top.grid(True, axis="y", alpha=0.3)
top.legend(loc="upper left", frameon=False)

for op, offset, va in (("bcast", 9, "bottom"), ("scatter", -9, "top")):
    if op not in ops:
        continue
    if len(ops) == 1:
        offset, va = 9, "bottom"
    for x, y in zip(labels, results[op]["median_ms"]):
        bottom.annotate(time_label(y), (x, y), textcoords="offset points", xytext=(0, offset),
                        ha="center", va=va, fontsize=8, color=COLORS[op])

if len(ops) == 2:
    factor = results["bcast"]["median_ms"][-1] / results["scatter"]["median_ms"][-1]
    bottom.text(0.99, 0.04, f"Bei {labels[-1]} braucht Broadcast {factor:.1f}× so lange wie Scatter",
                transform=bottom.transAxes, ha="right", va="bottom", fontsize=9, color="#444",
                bbox={"boxstyle": "round,pad=0.5", "facecolor": "white", "edgecolor": "#ccc"})

all_ms = [t for op in ops for ms in results[op]["times_ms"] for t in ms]
bottom.set_yscale("log")
bottom.yaxis.set_major_formatter(FuncFormatter(lambda v, _: tick_label(v)))
bottom.set_ylim(min(all_ms) / 4, max(all_ms) * 3)
bottom.set_ylabel("Zeit bis alle fertig sind")
bottom.set_xlabel("Datengröße auf Rang 0")
bottom.set_title("Dauer der Operation  (logarithmische Achse)", loc="left")
bottom.grid(True, axis="y", alpha=0.3)
bottom.legend(loc="upper left", frameon=False)

fig.tight_layout()
png = path.with_suffix(".png")
fig.savefig(png, dpi=150)
print(f"\nBild gespeichert: {png}")
plt.show()