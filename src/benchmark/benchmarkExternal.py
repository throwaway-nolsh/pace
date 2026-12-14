import json
import pathlib
import subprocess
import sys
import time
import os
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np

timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
benchmark_folder = pathlib.Path("benchmark")
benchmark_folder.mkdir(parents=True, exist_ok=True)

SCRIPT = os.path.expanduser("~/pace/src/proof-of-concept/calculatePiMPI.py")

if len(sys.argv) < 5:
	print(f"Usage: {sys.argv[0]} <hostfile> <max process number> <iterations> <depth (may be multiple Depths)>")
	sys.exit(1)

hostfile = sys.argv[1]
HIGHEST_PROCESS_COUNT = int(sys.argv[2])

data = {}

x = range(HIGHEST_PROCESS_COUNT, 0, -1)

for depth in sys.argv[4:]:
	data[depth] = {}
	for processNumber in x:
		data[depth][processNumber] = []

	for n in range(int(sys.argv[3])):
		y = []
		for processNumber in x:
			start = time.time()
			subprocess.run(
				[
					"mpiexec",
					"-n",
					str(processNumber),
					"--hostfile",
					hostfile,
					"python3",
					SCRIPT,
					depth,
				],
				check=True,
			)
			end = time.time()
			data[depth][processNumber].append(end - start)

	avg_times = [
		np.mean(data[depth][processNumber]) for processNumber in x
	]

	plt.plot(x, avg_times, label=str(depth))

with open(benchmark_folder / f"result_{timestamp}.json", "w") as fp:
	json.dump(data, fp, indent=4)

plt.gca().set_ylim(bottom=0, top=plt.gca().get_ylim()[1] * 1.25)
plt.xlabel("Number of processes")
plt.ylabel("Time in seconds")
plt.title("Benchmark: Calculate Pi")
plt.legend()

plt.savefig(benchmark_folder / f"result_{timestamp}.png")
