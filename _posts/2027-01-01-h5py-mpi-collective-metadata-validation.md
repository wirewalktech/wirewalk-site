---
layout: post
title: 'Parallel HDF5 with h5py: qualify collective metadata and slab ownership'
seo_title: Parallel HDF5 h5py MPI Collective Write Validation
description: Validate MPI-enabled h5py, collective metadata, disjoint slab writes,
  read-back checks and independent performance evidence.
summary: A known-answer distributed dataset catches incorrect ownership and unsupported
  HDF5 builds before timing.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/h5py-mpi-collective-metadata-validation/
tags:
- h5py
- HDF5
- MPI
- Python
- Parallel Storage
content_type: How-to
domain: HPC application performance
application: h5py
app_family: scientific-computing
---

A parallel simulation can appear compute-bound until output begins. A file writer that stalls at collective metadata operations, uses overlapping slabs, or was built without MPI is a correctness and deployment problem before it is a storage throughput problem. Validate a fixed file format and ownership contract before changing the filesystem or process count.

The [h5py Parallel HDF5 guide](https://docs.h5py.org/en/stable/mpi.html), documented for the h5py 3.x series, describes the MPIO driver, the parallel HDF5 requirement and collective metadata semantics. The MPI program below is documentation-reviewed and has not been executed with an MPI-enabled h5py build. Serial h5py functionality alone does not prove that parallel HDF5 works.

## Establish the runtime agreement

Build or install h5py against an approved parallel HDF5 build and use mpi4py with the same MPI ABI as HDF5. Do not assume the default packaged h5py wheel has MPI enabled. Record Python, h5py, HDF5, mpi4py, compiler and launcher versions on the compute allocation.

```bash
python -c 'import h5py; print(h5py.version.info); print("MPI:", h5py.get_config().mpi)'
python -c 'from mpi4py import MPI; print(MPI.Get_library_version())'
```

If the MPI flag is false, stop. Do not replace the working application environment on a shared cluster to try an arbitrary rebuild. Obtain a separately versioned environment and validate MPI compatibility first. Use a disposable file path on an approved scratch filesystem with adequate quota.

## Validate one collective object and disjoint writes

Save as `parallel_h5.py`. Global shape is constant even when process count changes. Every rank opens the shared file and creates the dataset; each then writes its own non-overlapping range. The file is created in exclusive mode so the test cannot truncate an existing result.

```python
import sys
import h5py
from mpi4py import MPI
import numpy as np

comm = MPI.COMM_WORLD
if not h5py.get_config().mpi:
    raise RuntimeError("parallel HDF5 build required")
n = 8192
lo = n*comm.rank//comm.size
hi = n*(comm.rank+1)//comm.size
if comm.size > n:
    raise ValueError("too many ranks for the fixture")
expected = np.arange(lo, hi, dtype=np.int64)**2
with h5py.File(sys.argv[1], "x", driver="mpio", comm=comm) as f:
    d = f.create_dataset("squares", shape=(n,), dtype="i8")
    d[lo:hi] = expected
comm.Barrier()
with h5py.File(sys.argv[1], "r", driver="mpio", comm=comm) as f:
    ok = np.array_equal(f["squares"][lo:hi], expected)
if not comm.allreduce(bool(ok), op=MPI.LAND):
    raise RuntimeError("read-back mismatch")
if comm.rank == 0:
    with h5py.File(sys.argv[1], "r") as f:
        np.testing.assert_array_equal(f["squares"][:],
                                      np.arange(n, dtype=np.int64)**2)
    print("accepted", n, "values")
```

```bash
mpiexec -n 2 python parallel_h5.py trial-r2.h5
mpiexec -n 4 python parallel_h5.py trial-r4.h5
```

Run only within an allocation with the matching process counts and MPI launcher. This small fixture exercises collective dataset creation, file close, independent disjoint slab writes and read-back. It deliberately avoids overlapping writes, compression filters, parallel resize or metadata creation from rank zero alone. A real application's metadata and filter combinations need their own support verification and collectivity tests.

## Measure the production layout

For large outputs, compare at fixed global logical bytes first, using a distinct run file for each repetition. Report separately collective open/create, write, flush/close and reader reconstruction time, including the maximum rank duration at each phase. Keep output bytes, data type, node count, striping and HDF5 collective I/O policy fixed unless that policy itself is the experimental variable. Many rank-local small writes may be worse than larger contiguous slabs; align chunks to the application's read pattern before selecting allocation size.

Distinguish completion observed by the writer from recovery after a storage-system failure. The successful read-back in this fixture is not a durability guarantee. Agree on stronger checkpoint recovery tests with operators if needed.

## Gate deployment on reader compatibility

Validate dimensions, types, complete coverage, expected values and a separate application reader. Failure or a hang can indicate unmatched collective metadata operations, incompatible MPI/runtime libraries, or a rank that exited before others reached a collective. Save the failing layout and logs before changing one factor; do not kill other users' processes or clear system storage caches.

Preserve the accepted library environment and I/O schema as rollback. The [parallel storage benchmark guide](/writing/ior-mdtest-parallel-storage/) and [restart validation guide](/writing/distributed-ai-checkpoint-storage-restart-testing/) support separate fabric and checkpoint durability testing.

Related engineering method: [h5py: qualify read-window alignment, chunk overhead and cache memory](/writing/h5py-chunk-window-amplification-cache-qualification/).
