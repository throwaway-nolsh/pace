import json
import pathlib
import subprocess
import sys
import time
from datetime import datetime

timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
benchmark_folder = pathlib.Path("benchmark")
benchmark_folder.mkdir(parents=True, exist_ok=True)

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
					"/src/proof-of-concept/calculatePiMPI.py",
					depth,
				],
				check=True,
			)
			end = time.time()
			data[depth][processNumber].append(end - start)

	avg_times = [ sum(data[depth]) / len(data[depth]) ]

with open(benchmark_folder / f"result_{timestamp}.json", "w") as fp:
	json.dump(data, fp, indent=4)