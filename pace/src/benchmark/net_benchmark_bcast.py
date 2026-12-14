import json
import sys

from mpi4py import MPI

if len(sys.argv) < 2:
    print("Usage: mpiexec -n <prozesse> --hostfile <hostfile> python3 coll.py <iterations>")
    sys.exit(1)

comm = MPI.COMM_WORLD
import pathlib
import sys
from datetime import datetime

from mpi4py import MPI

if len(sys.argv) < 2:
    print("Usage: mpiexec -n <prozesse> --hostfile <hostfile> python3 coll.py <iterations>")
    sys.exit(1)

comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()

SIZES = [0, 500, 1_000, 5_000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000]
iterations = int(sys.argv[1])

buf = bytearray(max(SIZES))
chunk_buf = bytearray(max(SIZES) // size + 1)
bcast_times = {n: [] for n in SIZES}
scatter_times = {n: [] for n in SIZES}

for low in range(size):
    for high in range(low + 1, size):
        if rank == high:
            comm.send(None, dest=low)
        elif rank == low:
            comm.recv(source=high)

if rank == 0:
    print(f"Start: {size} Prozesse, {iterations} Iterationen", flush=True)

for i in range(iterations):
    for n in SIZES:
        chunk = n // size

        comm.Barrier()
        start = MPI.Wtime()
        comm.Bcast([buf, n, MPI.BYTE], root=0)
        bcast_time = comm.reduce(MPI.Wtime() - start, op=MPI.MAX, root=0)

        comm.Barrier()
        start = MPI.Wtime()
        comm.Scatter([buf, chunk, MPI.BYTE], [chunk_buf, chunk, MPI.BYTE], root=0)
        scatter_time = comm.reduce(MPI.Wtime() - start, op=MPI.MAX, root=0)

        if rank == 0:
            bcast_times[n].append(bcast_time)
            scatter_times[n].append(scatter_time)
            print(f"{n:>11} B   bcast {bcast_time * 1000:9.1f} ms   scatter {scatter_time * 1000:9.1f} ms", flush=True)

    if rank == 0:
        print(f"Iteration {i + 1}/{iterations} fertig", flush=True)

if rank == 0:
    timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    benchmark_folder = pathlib.Path("benchmark")
    benchmark_folder.mkdir(parents=True, exist_ok=True)
    path = benchmark_folder / f"collective_{timestamp}.json"
    with open(path, "w") as fp:
        json.dump({"processes": size, "bcast": bcast_times, "scatter": scatter_times}, fp, indent=4)
    print(f"Gespeichert: {path}", flush=True)

rank = comm.Get_rank()
size = comm.Get_size()

SIZES = [0, 500, 1_000, 5_000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000]
iterations = int(sys.argv[1])

buf = bytearray(max(SIZES))
chunk_buf = bytearray(max(SIZES) // size + 1)
bcast_times = {n: [] for n in SIZES}
scatter_times = {n: [] for n in SIZES}

for low in range(size):
    for high in range(low + 1, size):
        if rank == high:
            comm.send(None, dest=low)
        elif rank == low:
            comm.recv(source=high)

if rank == 0:
    print(f"Start: {size} Prozesse, {iterations} Iterationen", flush=True)

for i in range(iterations):
    for n in SIZES:
        chunk = n // size

        comm.Barrier()
        start = MPI.Wtime()
        comm.Bcast([buf, n, MPI.BYTE], root=0)
        bcast_time = comm.reduce(MPI.Wtime() - start, op=MPI.MAX, root=0)

        comm.Barrier()
        start = MPI.Wtime()
        comm.Scatter([buf, chunk, MPI.BYTE], [chunk_buf, chunk, MPI.BYTE], root=0)
        scatter_time = comm.reduce(MPI.Wtime() - start, op=MPI.MAX, root=0)

        if rank == 0:
            bcast_times[n].append(bcast_time)
            scatter_times[n].append(scatter_time)
            print(f"{n:>11} B   bcast {bcast_time * 1000:9.1f} ms   scatter {scatter_time * 1000:9.1f} ms", flush=True)

    if rank == 0:
        print(f"Iteration {i + 1}/{iterations} fertig", flush=True)

if rank == 0:
    timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    benchmark_folder = pathlib.Path("benchmark")
    benchmark_folder.mkdir(parents=True, exist_ok=True)
    path = benchmark_folder / f"collective_{timestamp}.json"
    with open(path, "w") as fp:
        json.dump({"processes": size, "bcast": bcast_times, "scatter": scatter_times}, fp, indent=4)
    print(f"Gespeichert: {path}", flush=True)
