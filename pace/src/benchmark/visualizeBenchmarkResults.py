import json
import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np

path = pathlib.Path(sys.argv[1])
with open(path, "r") as f:
    data = json.load(f)

for depth in data:
    x = [int(p) for p in data[depth]]
    avg_times = [np.mean(times) for times in data[depth].values()]
    plt.plot(x, avg_times, label=str(depth))

plt.gca().set_ylim(bottom=0, top=plt.gca().get_ylim()[1] * 1.25)
plt.xlabel("Number of processes")
plt.ylabel("Time in seconds")
plt.title("Benchmark: Calculate Pi")
plt.legend()

plt.savefig(path.with_suffix(".png"))