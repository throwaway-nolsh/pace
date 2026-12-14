import json
import pathlib
import sys
from datetime import datetime

from mpi4py import MPI

if len(sys.argv) < 2:
    print("Usage: mpiexec -n 2 --hostfile <hostfile> python3 net.py <iterations>")
    sys.exit(1)

comm = MPI.COMM_WORLD
rank = comm.Get_rank()

SIZES = [0, 500, 1_000, 5_000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000, 500_000_000]
iterations = int(sys.argv[1])

buf = bytearray(max(SIZES))
data = {size: [] for size in SIZES}


def pingpong(size):
    msg = [buf, size, MPI.BYTE]
    if rank == 0:
        start = MPI.Wtime()
        comm.Send(msg, dest=1)
        comm.Recv(msg, source=1)
        return (MPI.Wtime() - start) / 2 # roundtrip
    comm.Recv(msg, source=0)
    comm.Send(msg, dest=0)

if rank == 1:
    comm.send(None, dest=0)
else:
    comm.recv(source=1)
    print(f"Start: {iterations} Iterationen", flush=True)

for size in SIZES[:6]:  # um initiale delays hoffentlich zu verhindern
    pingpong(size)

for i in range(iterations):
    for size in SIZES:
        t = pingpong(size)
        if rank == 0:
            data[size].append(t)
    if rank == 0:
        print(f"Iteration {i + 1}/{iterations} fertig", flush=True)

if rank == 0:
    timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    benchmark_folder = pathlib.Path("benchmark")
    benchmark_folder.mkdir(parents=True, exist_ok=True)
    path = benchmark_folder / f"network_{timestamp}.json"
    with open(path, "w") as fp:
        json.dump(data, fp, indent=4)
    print(f"Gespeichert: {path}", flush=True)