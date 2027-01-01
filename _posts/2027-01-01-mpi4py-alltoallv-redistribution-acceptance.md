---
layout: post
title: "mpi4py Alltoallv: verify uneven scientific data redistribution"
seo_title: "mpi4py Alltoallv Counts and Displacements Acceptance Test"
description: "Test uneven MPI array exchange in scientific Python with a known-answer fixture, zero-count peers, source-segment checks and per-rank memory admission."
summary: "Qualify count exchange, receive offsets, record conservation and skew before tuning all-to-all communication in distributed Python."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/mpi4py-alltoallv-redistribution-acceptance/
tags: [mpi4py, Python, MPI, Alltoallv, NumPy, Data Redistribution]
content_type: How-to
domain: HPC application performance
application: mpi4py
app_family: scientific-computing
---

A scientific workflow that repartitions particles, sparse rows or grid elements may send different numbers of records to every MPI peer. A correct reduction does not establish that such a redistribution preserves records or their intended destinations. An exchange can complete with an incorrectly packed receive buffer, duplicated input, or a severe receive-memory hotspot. Qualify the exchange contract before interpreting elapsed time.

This procedure targets mpi4py 4.0.3, whose [tutorial](https://mpi4py.readthedocs.io/en/4.0.3/tutorial.html) documents typed buffers and vector collective arguments, and [Comm reference](https://mpi4py.readthedocs.io/en/4.0.3/reference/mpi4py.MPI.Comm.html#mpi4py.MPI.Comm.Alltoallv) defines Alltoallv. Alltoallv accepts peer-specific element counts and displacements; the latter are in units of the respective MPI datatype's extent, not raw bytes in this contiguous integer fixture. All ranks in the communicator call the collectives, including those with no records to send or receive. The four-rank local test below executed on Open MPI 5.0.7 and NumPy 2.2.4; it is not a cluster performance or fabric measurement.

## 1. State the redistribution contract

For each source rank s and destination d, define an integer count C[s,d]. Rank s's send count vector is row s of C; rank d's receive vector is column d. To construct the receive vector without a globally replicated matrix, exchange exactly one count with each peer using Alltoall, then calculate prefix offsets. Once payloads arrive, destination d must find its source-s records in the receive segment beginning at that source's offset.

For a homogeneous contiguous 64-bit integer record:

| Step | Invariant |
|---|---|
| Pack | Records destined for d lie in its non-overlapping send segment |
| Count exchange | Receiver's source-s count equals C[s,d] |
| Allocate | Receive capacity is the sum of counts multiplied by eight bytes |
| Payload | Each receiver has the expected identities from every source, including empty segments |
| Global | Total records sent equals total records received and independently expected total |

Conservation alone is too weak: swapping two equally sized packets preserves the total. Test identities in source segments and the destination rule as well.

## 2. Execute the known-answer fixture

Use an isolated allocation or a workstation, a compatible MPI runtime and mpi4py environment, and two to sixteen ranks. Do not run this on a login node shared by unrelated users. The fixture has tiny integer payloads, intentionally unequal counts and zero-count peers. Save the following as `alltoallv_probe.py`.

```python
from mpi4py import MPI
import numpy as np
import mpi4py

comm = MPI.COMM_WORLD
r, p = comm.Get_rank(), comm.Get_size()
if not 2 <= p <= 16:
    raise SystemExit("fixture requires 2..16 ranks")

def expected_count(src, dst):
    return (2 * src + dst) % 4

def token(src, dst, j):
    return 10000 * src + 100 * dst + j

def displs(counts):
    return np.cumsum(np.r_[0, counts[:-1]], dtype=np.int64).astype(np.intc)

sc = np.array([expected_count(r, d) for d in range(p)], dtype=np.intc)
rc = np.empty(p, dtype=np.intc)
comm.Alltoall([sc, MPI.INT], [rc, MPI.INT])
sd, rd = displs(sc), displs(rc)
send = np.array([token(r, d, j) for d in range(p)
                 for j in range(int(sc[d]))], dtype=np.int64)
recv = np.full(int(rc.sum()), -1, dtype=np.int64)
comm.Alltoallv([send, sc, sd, MPI.INT64_T],
               [recv, rc, rd, MPI.INT64_T])

count_ok = rc.tolist() == [expected_count(s, r) for s in range(p)]
segments_ok = all(
    recv[rd[s]:rd[s] + rc[s]].tolist() ==
    [token(s, r, j) for j in range(expected_count(s, r))]
    for s in range(p)
)
sent = comm.allreduce(send.size, op=MPI.SUM)
received = comm.allreduce(recv.size, op=MPI.SUM)
expected_total = sum(expected_count(s, d) for s in range(p) for d in range(p))
ok = comm.allreduce(count_ok and segments_ok, op=MPI.LAND)
rows = comm.gather((r, sc.tolist(), rc.tolist(), recv.tolist()), root=0)
if r == 0:
    print(f"mpi4py={mpi4py.__version__}; NumPy={np.__version__}")
    for rank, sendcounts, recvcounts, data in rows:
        print(f"rank={rank} send={sendcounts} recv={recvcounts} data={data}")
    print(f"global records sent={sent} received={received} expected={expected_total}")
    print("source-segment checks:", "PASS" if ok else "FAIL")
if not (ok and sent == received == expected_total):
    raise SystemExit("redistribution contract failed")
```

The token layout encodes originating rank, target rank and sequence index. In the four-rank case, sources 0 and 2 each send counts [0,1,2,3], whereas sources 1 and 3 each send [2,3,0,1]. Correct destination totals are 4, 8, 4 and 8 respectively. Every rank uses `MPI.INT` with NumPy's C-int-sized counts and `MPI.INT64_T` with its contiguous int64 payload. The displacement cast is safe only for the bounded fixture.

Run with the launcher and interpreter from the same qualified stack. Here is the command and application stdout observed in a local sandbox on January 1, 2027. Explicitly selected shared-memory/self transport and no binding avoid claiming a physical fabric or placement measurement. Paths shortened to the documented file name.

```console
$ timeout 30 mpiexec --mca pml ob1 --mca btl self,sm --bind-to none -n 4 /usr/bin/python3 alltoallv_probe.py
mpi4py=4.0.3; NumPy=2.2.4
rank=0 send=[0, 1, 2, 3] recv=[0, 2, 0, 2] data=[10000, 10001, 30000, 30001]
rank=1 send=[2, 3, 0, 1] recv=[1, 3, 1, 3] data=[100, 10100, 10101, 10102, 20100, 30100, 30101, 30102]
rank=2 send=[0, 1, 2, 3] recv=[2, 0, 2, 0] data=[200, 201, 20200, 20201]
rank=3 send=[2, 3, 0, 1] recv=[3, 1, 3, 1] data=[300, 301, 302, 10300, 20300, 20301, 20302, 30300]
global records sent=24 received=24 expected=24
source-segment checks: PASS
```

Runtime diagnostics included an inaccessible sysfs topology directory and denied UCX VFS socket creation in the sandbox; both were emitted on stderr, omitted from the stdout excerpt. All four ranks completed and the source-segment gate passed. This supports correctness of the small local exchange only. For production qualification preserve all stderr and resolve topology/transport anomalies in the actual environment before using performance results.

## 3. Make production-scale memory admission explicit

The fixture deliberately uses simple C-int-sized counts and offsets. Do not extend the prefix offsets by silently casting a large integer to that type. Before allocation, calculate counts, offsets and ends in a wider integer representation; reject negative values, overflow for the chosen implementation's count/displacement API, or a local segment end beyond the payload capacity. If the required counts are not supported by the installed MPI/mpi4py pair, test a bounded chunked exchange with explicit per-round identities; do not assume that an advertised MPI version alone certifies large-count support.

For each rank j, estimate the simultaneous live allocation:

- Packed send buffer: B times the total records this rank sends.
- Packed receive buffer: B times its incoming records.
- Source data and any additional live output, sorting, indexing or unpacking arrays.
- Counts, displacements, Python overhead, MPI staging and the runtime's measured reserve.

B is the record width in bytes. Use the maximum across ranks, not a rank-average number. For instance, an illustrative 24-byte record exchange in which one rank sends 1,000,000 and receives 4,000,000 records requires 120,000,000 bytes for these two payload buffers alone, approximately 114.4 MiB; it does not imply that the process can operate under that memory limit. Reserve more for explicitly measured allocator and communication overhead. Exchange and validate admission decisions collectively before payload communication: if one rank refuses allocation, all ranks must leave the phase or abort the isolated job rather than other ranks waiting indefinitely.

## 4. Separate skew, packing and network cost

Freeze the input identifiers, destination function and total record count when comparing configurations at fixed scale. Record the count-vector distribution, maximum receiver size, number of nonempty peer edges, MPI/mpi4py/NumPy tuple, per-rank peak RSS, node placement and fabric/transport. Time packing, count exchange, allocation, payload exchange and unpacking separately; synchronize only at defined phase boundaries, report maximum elapsed phase time across ranks and keep end-to-end wall-clock time for the accepted work.

Compare balanced partitions to a deliberately skewed but reproducible destination function at the same total input size. A slow rank with a large receive buffer is not necessarily a congested network link. An optimization that reduces communication time while dropping or moving record identities incorrectly is rejected even if the total count still matches. Once the known-answer test passes, add realistic multi-field records, dtype/byte order verification, per-field value checks and a small actual science dataset; GPU buffers require separately verified MPI GPU-buffer support and stream readiness.

A larger production fixture should use one stable unique identifier per input record and verify the output belongs to the expected mathematical partition, not simply check rank-local sums. Compare a global canonical-ID digest or a full sorted multiset on a suitably small validation sample to catch duplicates. Use repeat trials with fixed seeds and retain failure records instead of averaging them out.

Further reading: [mpi4py rank binding and reduction validation](/writing/mpi4py-rank-binding-reduction-validation/), [MPI-IO file views and offsets](/writing/mpi-io-file-view-offset-qualification/) and the [scientific computing application hub](/applications/scientific-computing/).
