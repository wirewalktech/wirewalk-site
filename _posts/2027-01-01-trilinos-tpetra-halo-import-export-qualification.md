---
layout: post
title: "Trilinos Tpetra: qualify halo copies and additive assembly"
seo_title: "Trilinos Tpetra Import Export Halo and Assembly Correctness Test"
description: "Test one-to-one and overlapping Tpetra Maps, halo Import, additive Export and reusable communication plans before scaling distributed Trilinos solvers."
summary: "A deterministic ring-halo fixture separates ownership, copied values and assembled contributions for HPC sparse linear algebra."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/trilinos-tpetra-halo-import-export-qualification/
tags: [Trilinos, Tpetra, MPI, Sparse Linear Algebra, Kokkos, Halo Exchange]
content_type: How-to
domain: HPC application performance
application: Trilinos
app_family: open-scientific-applications
---

A distributed sparse solver can have correct residuals at one rank and fail at scale if ghost entries are read from the wrong process, ownership is ambiguous or finite-element contributions are lost during assembly. The failure may be intermittent if only a small number of shared global indices are affected. A benchmark of matrix-vector multiply throughput cannot substitute for proving the data redistribution contract.

The procedure below targets Trilinos 17.2.1, listed by the [project release page](https://github.com/trilinos/Trilinos/releases). The project's [Tpetra redistribution lesson](https://trilinos.github.io/docs/tpetra/_tpetra__lesson05.html) explains the Map, Import and Export roles. API signatures and Map count semantics were checked against the release-tagged [Import declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/tpetra/core/src/Tpetra_Import_decl.hpp), [Export declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/tpetra/core/src/Tpetra_Export_decl.hpp), [Map declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/tpetra/core/src/Tpetra_Map_decl.hpp) and [DistObject declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/tpetra/core/src/Tpetra_DistObject_decl.hpp). These header links pin a release rather than promising that all possible build tuples support the same scalar, ordinal and device instantiations. Only the independent Python ownership oracle was executed locally; the Trilinos C++ test was not compiled or run there.

## 1. Keep global identity separate from local indexing

The one-to-one owned Map assigns each global ID to exactly one process. An overlapping Map may hold the local owned values plus read-only halo copies from neighboring ranks. Import moves data from the unique ownership distribution into the potentially overlapping one. Export moves data from the overlapping distribution to the unique one; when combining finite-element contributions, explicitly request the appropriate additive mode rather than treating repeated global IDs as competing owners.

For a small periodic process ring, rank r owns two IDs, 2r and 2r+1, and reads the final ID from its predecessor. At three ranks:

| Rank | Owns | Overlap GIDs |
|---|---|---|
| 0 | 0, 1 | 0, 1, 5 |
| 1 | 2, 3 | 2, 3, 1 |
| 2 | 4, 5 | 4, 5, 3 |

The unique Map has six physical unknowns. Nine overlap slots exist, with three IDs represented twice. Map constructors for arbitrary distributions support specifying an invalid global count sentinel and computing the sum of local entries; do not confuse that count on an overlapping Map with the number of unique unknowns.

Initialize each unique value as 10g+1, where g is its global ID. Import should place that value at every matching overlap slot, regardless of local index. Separately, write one contribution at every overlap slot and export into an initially zero unique vector using ADD. Even IDs should have value one, odd IDs value two. The total assembled value is three times the rank count. A missing halo, wrong ownership or incorrect combination policy changes these invariants.

## 2. Run the independent ownership oracle

The following small Python program uses no MPI or Trilinos. It establishes reference identity and overlap multiplicity without relying on the runtime under test.

```python
from collections import Counter
for p in (2, 3, 4, 8):
    owned = [[2*r, 2*r+1] for r in range(p)]
    halo = [ids+[2*((r-1)%p)+1] for r,ids in enumerate(owned)]
    values = {g: 10*g+1 for ids in owned for g in ids}
    copied = [[values[g] for g in ids] for ids in halo]
    contributions = Counter(g for ids in halo for g in ids)
    assert len(values) == 2*p
    assert all(contributions[g] == 1+g%2 for g in values)
    assert sum(contributions.values()) == 3*p
    print(f"ranks={p} unique={len(values)} halo_entries={3*p} total_contributions={sum(contributions.values())}")
    if p == 3:
        for r, ids in enumerate(halo):
            print(f"r{r}: gids={ids}; imported={copied[r]}; owned_totals={[contributions[g] for g in owned[r]]}")
print("map/assembly reference checks: PASS")
```

Executed on January 1, 2027, in local Python:

```console
$ python tpetra_oracle.py
ranks=2 unique=4 halo_entries=6 total_contributions=6
ranks=3 unique=6 halo_entries=9 total_contributions=9
r0: gids=[0, 1, 5]; imported=[1, 11, 51]; owned_totals=[1, 2]
r1: gids=[2, 3, 1]; imported=[21, 31, 11]; owned_totals=[1, 2]
r2: gids=[4, 5, 3]; imported=[41, 51, 31]; owned_totals=[1, 2]
ranks=4 unique=8 halo_entries=12 total_contributions=12
ranks=8 unique=16 halo_entries=24 total_contributions=24
map/assembly reference checks: PASS
```

## 3. Qualify the installed Trilinos stack

Use an isolated CPU test allocation, MPI-enabled Tpetra build with a supported double scalar and the Map's default local ordinal, global ordinal and node tuple, the same compiler/MPI stack used for Trilinos, and two to sixteen ranks. Confirm the library build, C++ standard and installed package config; do not change a cluster-wide installation. The source below is a proposed C++ fixture for the tagged API rather than a compiled benchmark. Save it as `halo_probe.cpp`.

```cpp
#include <Tpetra_Core.hpp>
#include <Tpetra_Map.hpp>
#include <Tpetra_Vector.hpp>
#include <Tpetra_Import.hpp>
#include <Tpetra_Export.hpp>
#include <Teuchos_CommHelpers.hpp>
#include <Teuchos_OrdinalTraits.hpp>
#include <Teuchos_RCP.hpp>
#include <iostream>

int main(int argc, char** argv) {
  Tpetra::ScopeGuard scope(&argc, &argv);
  auto comm = Tpetra::getDefaultComm();
  const int r = comm->getRank(), p = comm->getSize();
  if (p < 2 || p > 16) return 2;

  using Map = Tpetra::Map<>;
  using LO = Map::local_ordinal_type;
  using GO = Map::global_ordinal_type;
  using Node = Map::node_type;
  using Vec = Tpetra::Vector<double, LO, GO, Node>;
  using Import = Tpetra::Import<LO, GO, Node>;
  using Export = Tpetra::Export<LO, GO, Node>;
  const GO own_ids[] = {GO(2*r), GO(2*r+1)};
  const GO overlap_ids[] = {
    own_ids[0], own_ids[1], GO(2*((r+p-1)%p)+1)
  };
  using GS = Tpetra::global_size_t;
  const GS invalid = Teuchos::OrdinalTraits<GS>::invalid();
  auto own = Teuchos::rcp(new Map(GS(2*p), own_ids, LO(2), GO(0), comm));
  auto overlap = Teuchos::rcp(new Map(invalid, overlap_ids, LO(3),
                                      GO(0), comm));
  if (!own->isOneToOne()) return 3;
  Import copy_plan(own, overlap);
  Export assembly_plan(overlap, own);

  Vec values(own), ghosts(overlap), pieces(overlap), assembled(own);
  for (GO g : own_ids) values.replaceGlobalValue(g, 10.0*g+1.0);
  ghosts.putScalar(-1.0);
  ghosts.doImport(values, copy_plan, Tpetra::INSERT);

  int local_fail = 0;
  {
    auto data = ghosts.getData();
    auto gids = overlap->getLocalElementList();
    for (LO i = 0; i < LO(3); ++i)
      if (data[i] != 10.0*gids[i]+1.0) ++local_fail;
  }

  pieces.putScalar(1.0);
  assembled.putScalar(0.0);
  assembled.doExport(pieces, assembly_plan, Tpetra::ADD);
  double local_sum = 0.0;
  {
    auto data = assembled.getData();
    auto gids = own->getLocalElementList();
    for (LO i = 0; i < LO(2); ++i) {
      if (data[i] != 1.0+double(gids[i]%2)) ++local_fail;
      local_sum += data[i];
    }
  }
  int total_fail = 0;
  double total_sum = 0.0;
  Teuchos::reduceAll(*comm, Teuchos::REDUCE_SUM, 1, &local_fail, &total_fail);
  Teuchos::reduceAll(*comm, Teuchos::REDUCE_SUM, 1, &local_sum, &total_sum);
  if (r == 0)
    std::cout << "ranks=" << p << " assembled=" << total_sum
              << " mismatches=" << total_fail << "\n";
  return (total_fail == 0 && total_sum == 3.0*p) ? 0 : 1;
}
```

The [Trilinos build reference](https://trilinos.github.io/TrilinosBuildReference.html) documents the generated downstream CMake imported targets. For an installation exposing the package targets, start with this `CMakeLists.txt` in a new working directory. A missing package or explicit-instantiation mismatch is a failed prerequisite, not permission to silently change the tested type tuple.

```cmake
cmake_minimum_required(VERSION 3.24)
project(TpetraHaloProbe LANGUAGES CXX)
find_package(Tpetra CONFIG REQUIRED)
add_executable(halo_probe halo_probe.cpp)
target_link_libraries(halo_probe PRIVATE Tpetra::all_libs)
```

With the site's approved compiler wrapper and launcher (the actual install path below is supplied by the operator):

```bash
cmake -S . -B build -DCMAKE_PREFIX_PATH="$TRILINOS_PREFIX" \
      -DCMAKE_CXX_COMPILER=mpicxx
cmake --build build --parallel 2
mpiexec -n 3 ./build/halo_probe
```

Expected three-rank conditions derived from the oracle are an assembled total of 9, zero mismatches and a successful exit. Run several admitted rank counts, including a different rank-to-node mapping on real resources if authorized. The test exercises exact integer-valued doubles, so no rounding tolerance is needed for this fixture. Production application floating-point sums require declared tolerances that preserve the scientific purpose.

## 4. Compare plan construction with the steady-state operation

For a real mesh, audit unique GID count, overlap multiplicity, per-rank remote IDs, bytes per dataclass, equality of the expected Maps and total contribution conservation. Preserve the origin element IDs in a small independently computed mesh case. Use distinct values tied to the originating element so duplicated and omitted contributions cannot cancel invisibly. Reset the assembly destination according to the algorithm's semantics before every rebuild.

The documented Tpetra Import/Export objects retain a communication plan so repeated work can reuse it while Maps remain compatible. Record plan creation time separately from repeated import, computation and export; also measure full setup-to-solution time. Reuse is invalid when the mesh ownership, communicator, or mapping changes. Compare cold rebuild and fixed-map reuse at a fixed accepted workload, with the same scalar precision and convergence criteria. Profile MPI and device/runtime costs only after the CPU known-answer and representative mesh tests pass. A lower halo time with a changed matrix or incorrect convergence is rejected.

For related qualification, see [PETSc sparse matrix preallocation](/writing/petsc-mpiaij-preallocation-assembly-qualification/), [mpi4py collective correctness](/writing/mpi4py-rank-binding-reduction-validation/) and the [open scientific application collection](/applications/open-scientific-applications/).

Related method: [deal.II distributed-vector ghost and assembly acceptance](/writing/dealii-distributed-vector-ghost-lifecycle/).

Related engineering method: [Trilinos Belos: qualify every right-hand side with an explicit residual](/writing/trilinos-belos-multi-rhs-explicit-residual-qualification/).
