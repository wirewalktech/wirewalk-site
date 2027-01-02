---
layout: post
title: "Qualify deal.II distributed vector ghost values across assembly epochs"
seo_title: "deal.II MPI ghost vector lifecycle and assembly correctness"
description: "A two-rank known-answer qualification separates ghost contribution accumulation, owned reduction, owner-to-ghost import and repeated finite-element assembly."
summary: "Verify the write and read states of deal.II 9.6.0 distributed vectors before optimizing finite-element communication."
date: "2027-01-01T16:39:08-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/dealii-distributed-vector-ghost-lifecycle/
tags: [deal.II, MPI, Finite Elements, Ghost Values, HPC]
content_type: How-to
domain: HPC application performance
application: deal.II
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking]
---

Distributed finite-element residuals are ownership problems as much as compute problems. A degree of freedom (DoF) on a partition interface may receive contributions computed on two ranks, but only one rank owns its canonical value. A later operator application on the neighboring rank may need to read that same value. The traffic is in opposite directions, and reusing the wrong buffer phase can yield plausible but incorrect solutions.

This procedure targets the MPI-enabled host-memory `LinearAlgebra::distributed::Vector&lt;double&gt;` in deal.II 9.6.0. The [version-specific API reference](https://dealii.org/9.6.0/doxygen/deal.II/classLinearAlgebra_1_1distributed_1_1Vector.html) describes its two ghost access states, `compress(VectorOperation::add)`, `update_ghost_values()` and `zero_out_ghost_values()`. The native two-rank procedure requires a deal.II development environment not available locally; it remains unexecuted. We did execute an independent Python model of the exact integer-valued assembly and norm below. That model is a known-answer oracle, not a benchmark or a verification of MPI/library internals.

## A two-rank ownership contract

Suppose the four global indices are divided into contiguous owned ranges 0–1 and 2–3. Rank 0 has ghost index 2, rank 1 has ghost index 1. Each rank contributes to its own two indices and its one remote index. These artificial numbers stand for local element contributions.

| Rank | Owned contributions | Contributions destined for the other rank | Expected ghost after import |
|---|---|---|---|
| 0 | 0:1, 1:2 | 2:10 | 2:13 |
| 1 | 2:3, 3:4 | 1:20 | 1:22 |

The expected assembled global vector is [1, 22, 13, 4]. The sum of squares over *owned* values is 670; wrongly counting the two copied ghosts as distinct degrees of freedom would produce 1,323. This creates a deliberately sensitive test to catch double-counting in diagnostics. The values are small integers so floating-point rounding is not the issue in this fixture.

The vector has an assembly phase in which ghost contributions are written, and an imported phase in which ghost values are read. Additive compression communicates contributions back to their canonical owners and clears the ghost array. Import does the reverse: it copies owner values into ghosts for read access. Do not use insert compression for additive finite-element assembly: its ownership semantics are different. Do not start a second additive assembly with a read-state vector still containing imported values.

## Execute the serial oracle

A Python arithmetic reference independent of the native communication is a useful sanity check. Save as `dealii-ghost-reference.py`.


```python
from math import fsum

def assemble(owned, outgoing):
    result = dict(owned)
    for contributions in outgoing:
        for key, value in contributions.items():
            result[key] += value
    return result

local = {0: 1, 1: 2, 2: 3, 3: 4}
assembled = assemble(local, ({2: 10}, {1: 20}))
assert assembled == {0: 1, 1: 22, 2: 13, 3: 4}
ghosts = (assembled[2], assembled[1])
assert ghosts == (13, 22)
squared_norm = fsum(x*x for x in assembled.values())
assert squared_norm == 670
assert fsum(x*x for x in (*assembled.values(), *ghosts)) == 1323
assert assemble(local, ({2: 10}, {})) != assembled
assert assemble(local, ({2: 10}, {1: 20}, {2: 13}, {1: 22})) != assembled
second = assemble({0: 7, 1: 8, 2: 9, 3: 10}, ({2: 2}, {1: 1}))
assert second == {0: 7, 1: 9, 2: 11, 3: 10}
print("epoch 1 owners:", list(assembled.values()))
print("epoch 1 ghost reads:", ghosts)
print("owned squared norm:", int(squared_norm))
print("incorrect duplicated squared norm: 1323")
print("epoch 2 owners:", list(second.values()))
print("missing and stale contributions: rejected")
```

Local Python execution on January 1, 2027 produced the following:

```text
epoch 1 owners: [1, 22, 13, 4]
epoch 1 ghost reads: (13, 22)
owned squared norm: 670
incorrect duplicated squared norm: 1323
epoch 2 owners: [7, 9, 11, 10]
missing and stale contributions: rejected
```

The second epoch is deliberately not identical to the first. Reusing stale data risks passing a test that repeatedly feeds identical inputs. The missing-contribution and stale-double-add models test that the oracle distinguishes errors.

## Native two-rank verification

Use an approved MPI-enabled deal.II 9.6.0 development installation and a private scratch build directory. Match the C++ compiler and MPI implementation used by the library; ensure exactly two MPI ranks and one CPU thread per rank for this small test. Use the site's approved launcher, not an independently chosen launcher that might cross allocation boundaries. The following source is a proposed native fixture, not yet built or executed locally; use a debug-enabled build where practical to exercise the library's access assertions. It uses collective agreement for numerical checks before failing, rather than allowing one rank to advance into another MPI call while its peer has already stopped.

```cpp
#include <deal.II/base/mpi.h>
#include <deal.II/base/index_set.h>
#include <deal.II/lac/la_parallel_vector.h>
#include <cmath>
#include <iostream>

using namespace dealii;

int main(int argc, char **argv)
{
  Utilities::MPI::MPI_InitFinalize mpi(argc, argv, 1);
  MPI_Comm comm = MPI_COMM_WORLD;
  const auto rank = Utilities::MPI::this_mpi_process(comm);
  if (Utilities::MPI::n_mpi_processes(comm) != 2)
    return 2;

  IndexSet owned(4), ghosts(4);
  owned.add_range(2*rank, 2*rank+2);
  ghosts.add_index(rank == 0 ? 2 : 1);
  owned.compress();
  ghosts.compress();
  LinearAlgebra::distributed::Vector<double> x(owned, ghosts, comm);
  bool ok = true;
  const unsigned int start = 2*rank;
  const unsigned int remote = rank == 0 ? 2 : 1;

  x[start] = rank == 0 ? 1 : 3;
  x[start+1] = rank == 0 ? 2 : 4;
  x[remote] = rank == 0 ? 10 : 20;
  x.compress(VectorOperation::add);
  ok &= !x.has_ghost_elements();
  x.update_ghost_values();
  const auto &read = x;
  ok &= x.has_ghost_elements();
  const double first[] = {1, 22, 13, 4};
  ok &= (read[start] == first[start]);
  ok &= (read[start+1] == first[start+1]);
  ok &= (read[remote] == first[remote]);
  ok &= (std::abs(read.norm_sqr()-670.0) < 1e-10);

  x.zero_out_ghost_values();
  ok &= !x.has_ghost_elements();
  x = 0.0;
  x[start] = rank == 0 ? 7 : 9;
  x[start+1] = rank == 0 ? 8 : 10;
  x[remote] = rank == 0 ? 2 : 1;
  x.compress(VectorOperation::add);
  x.update_ghost_values();
  const double second[] = {7, 9, 11, 10};
  ok &= (read[start] == second[start]);
  ok &= (read[start+1] == second[start+1]);
  ok &= (read[remote] == second[remote]);

  const unsigned int failures =
      Utilities::MPI::sum(ok ? 0U : 1U, comm);
  if (rank == 0)
    std::cout << (failures ? "FAIL" : "PASS") << '\n';
  return failures ? 1 : 0;
}
```

Save as `ghost-contract.cc` with this isolated build file:

```cmake
cmake_minimum_required(VERSION 3.13.4)
find_package(deal.II 9.6.0 EXACT REQUIRED HINTS ${DEAL_II_DIR})
deal_ii_initialize_cached_variables()
project(ghost_contract)
add_executable(ghost_contract ghost-contract.cc)
deal_ii_setup_target(ghost_contract)
```

```bash
cmake -S . -B build -DDEAL_II_DIR=/approved/deal.II/lib/cmake/deal.II
cmake --build build --parallel 1
# In an existing, approved two-rank Slurm allocation:
srun -n 2 -c 1 ./build/ghost_contract
```

The config path is a local placeholder and must identify the installation matching the test. For a non-Slurm environment use the center's documented MPI launcher within an equivalent allocation. Exit zero is the intended success criterion, not a published execution result.

## Extend the test to a real finite-element operator

Each operator should document its input read and output write phases. On a small mesh with a known exact solution or manufactured forcing, compare the assembled residual (including partition boundary DoFs) against a single-rank reference with a specified norm and tolerance. Change decomposition at fixed mesh, finite-element order, quadrature, constraint set and solver tolerances. An application may use additive assembly, owner-only insertion, or matrix-free operator operations; do not apply one exchange protocol blindly across them. Record index ownership after mesh refinement or repartition, because the communication plan must correspond to the new partition.

Once correctness holds, profile assembly, compression and import as different phases, plus local compute and total solve time. Blocking communications can be a sound baseline before overlap. The documented split-phase calls require matching start/finish operations and appropriate communication channels for concurrently active vectors; correctness must precede overlap. Verify whether meaningful independent computation exists rather than assuming nonblocking MPI calls eliminate latency. No performance results are available from this fixture.

If reducing communication appears to improve speed but changes ownership-invariant diagnostics or manufactured-solution error, reject the experiment. Restore the previously validated exchange sequence and partitioning; discard the affected residual/output. Keep old executable and build manifests, and never modify a shared production software install for these tests.

## Related reading and primary references

- [Trilinos Tpetra halo import/export qualification](/writing/trilinos-tpetra-halo-import-export-qualification/) describes a distinct distributed linear algebra interface.
- [PETSc MPIAIJ preallocation and assembly qualification](/writing/petsc-mpiaij-preallocation-assembly-qualification/) covers sparse assembly acceptance.
- [deal.II 9.6.0 distributed vector API](https://dealii.org/9.6.0/doxygen/deal.II/classLinearAlgebra_1_1distributed_1_1Vector.html); [deal.II build macros and CMake usage](https://dealii.org/9.4.0/users/cmake_user.html) (macro guidance from an older version; the native build pins 9.6.0 and still requires compilation).

Related engineering method: [AMReX: qualify composite conservation when refined grids move](/writing/amrex-regrid-composite-conservation-qualification/).
