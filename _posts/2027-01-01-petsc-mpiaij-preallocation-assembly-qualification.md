---
layout: post
title: "PETSc MPIAIJ preallocation: qualify sparse matrix assembly before timing solves"
seo_title: "PETSc MPIAIJ Sparse Matrix Preallocation and Assembly Benchmark"
description: "Test PETSc sparse assembly by counting local and remote column nonzeros, checking matrix allocation and manufactured matvec correctness, then measuring setup."
summary: "Find avoidable allocation during assembly without confusing the cost of constructing the matrix with the cost of using a Krylov solver."
date: "2027-01-01T10:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/petsc-mpiaij-preallocation-assembly-qualification/
tags: [PETSc, MPI, Sparse Matrices, Finite Elements, CPU, Performance Engineering]
content_type: How-to
domain: HPC application performance
application: PETSc
app_family: open-scientific-applications
---

When a PETSc workload assembles sparse operators many times, the node memory profile and setup latency may be dominated by changes to matrix structure rather than the iterative solver. In distributed AIJ storage, the column ownership split matters: entries in owned rows but belonging to remote vector columns require the off-diagonal portion of local storage. Counting mathematical diagonal entries alone is not preallocation.

This staged procedure targets PETSc 3.26, using the official [MatCreateAIJ](https://petsc.org/release/manualpages/Mat/MatCreateAIJ/), [MatMPIAIJSetPreallocation](https://petsc.org/release/manualpages/Mat/MatMPIAIJSetPreallocation/), [MatSetOption](https://petsc.org/release/manualpages/Mat/MatSetOption/) and [MatGetInfo](https://petsc.org/release/manualpages/Mat/MatGetInfo/) documentation, checked January 1, 2027. The C/PETSc example below is documentation-reviewed and unexecuted here: there is no PETSc build in the local test environment. The separate Python ownership-count invariant was locally executed; it is not a PETSc measurement.

## Count nonzeros by ownership, not geometric proximity

Take a one-dimensional, tridiagonal operator of order eight, with diagonal value 2 and off-diagonal value -1. Partition it into contiguous local row and column ranges `[0,4)` and `[4,8)`. Rank 0's row 3 contains columns 2, 3 and 4, so two live in its local column block and one belongs outside it. Rank 1's row 4 has the mirror case. In general, collect *unique* structural columns per owned row before counting, especially when finite element contributions from several incident elements repeat the same column.

Verify the small manufactured example with this Python reference, without PETSc:

```python
n = 8
rows = [set(range(max(0, i-1), min(n, i+2))) for i in range(n)]
owners = [(0,4), (4,8)]
counts = []
for lo, hi in owners:
    d = [sum(lo <= j < hi for j in rows[i]) for i in range(lo,hi)]
    o = [len(rows[i])-local for i,local in zip(range(lo,hi),d)]
    counts.append((d,o))
assert counts == [([2,3,3,2],[0,0,0,1]), ([2,3,3,2],[1,0,0,0])]
assert sum(sum(d)+sum(o) for d,o in counts) == 3*n-2
print("ownership counts and 22 structural entries: PASS")
```

Executed locally on January 1, 2027:

```text
ownership counts and 22 structural entries: PASS
```

This checks the mathematical inputs to preallocation, not allocator behavior. Rectangular matrices and unequal row/column distributions require the actual vector column ownership; the matched ranges below are intentional only for the square test.

## Create two allocation profiles on an isolated MPI reservation

The C example sets explicit local matrix sizes from the MPI rank distribution. It builds exactly the same operator both with per-row preallocation and with intentionally small storage (growth allowed only in that control case). Store this as `assembly.c`. Keep the matrix size bounded while commissioning the experiment, and use a PETSc installation that provides its MPI development headers and link options.

```c
#include <petscmat.h>

int main(int argc, char **argv)
{
  Mat A;
  Vec x, y, expected;
  MatInfo info;
  PetscMPIInt rank, size;
  PetscInt N = 64, m, lo, hi, a, b, *d, *o;
  PetscBool exact = PETSC_TRUE;
  PetscReal err;
  PetscCall(PetscInitialize(&argc, &argv, NULL, NULL));
  PetscCallMPI(MPI_Comm_rank(PETSC_COMM_WORLD, &rank));
  PetscCallMPI(MPI_Comm_size(PETSC_COMM_WORLD, &size));
  PetscCall(PetscOptionsGetInt(NULL,NULL,"-n",&N,NULL));
  PetscCall(PetscOptionsGetBool(NULL,NULL,"-exact",&exact,NULL));
  PetscCheck(N >= size && N >= 2,PETSC_COMM_WORLD,PETSC_ERR_ARG_OUTOFRANGE,
             "Require at least one row per rank and N >= 2");
  m = N/size + (rank < N%size);
  lo = rank*(N/size) + PetscMin(rank,N%size);
  hi = lo + m;
  PetscCall(PetscCalloc1(m,&d));
  PetscCall(PetscCalloc1(m,&o));
  for (PetscInt i=lo; i<hi; ++i) {
    for (PetscInt j=PetscMax(0,i-1); j<PetscMin(N,i+2); ++j) {
      if (lo<=j && j<hi) ++d[i-lo]; else ++o[i-lo];
    }
  }
  PetscCall(MatCreateAIJ(PETSC_COMM_WORLD,m,m,N,N,
                         exact ? 0 : 1,exact ? d : NULL,
                         0,exact ? o : NULL,&A));
  PetscCall(MatSetOption(A,MAT_NEW_NONZERO_ALLOCATION_ERR,exact));
  PetscCall(MatGetOwnershipRange(A,&a,&b));
  PetscCheck(a==lo && b==hi,PETSC_COMM_WORLD,PETSC_ERR_PLIB,
             "Unexpected ownership");
  for (PetscInt i=lo; i<hi; ++i) {
    for (PetscInt j=PetscMax(0,i-1); j<PetscMin(N,i+2); ++j)
      PetscCall(MatSetValue(A,i,j,(i==j)? 2.0 : -1.0,INSERT_VALUES));
  }
  PetscCall(MatAssemblyBegin(A,MAT_FINAL_ASSEMBLY));
  PetscCall(MatAssemblyEnd(A,MAT_FINAL_ASSEMBLY));
  PetscCall(MatGetInfo(A,MAT_GLOBAL_SUM,&info));
  PetscCall(MatCreateVecs(A,&x,&y));
  PetscCall(VecSet(x,1));
  PetscCall(VecDuplicate(y,&expected));
  PetscCall(VecSet(expected,0));
  for (PetscInt i=lo; i<hi; ++i)
    if (i==0 || i==N-1)
      PetscCall(VecSetValue(expected,i,1,INSERT_VALUES));
  PetscCall(VecAssemblyBegin(expected));
  PetscCall(VecAssemblyEnd(expected));
  PetscCall(MatMult(A,x,y));
  PetscCall(VecAXPY(y,-1,expected));
  PetscCall(VecNorm(y,NORM_INFINITY,&err));
  PetscCheck(err==0 && info.nz_used==(PetscLogDouble)(3*N-2),
             PETSC_COMM_WORLD,PETSC_ERR_PLIB,"Incorrect matrix");
  PetscCall(PetscPrintf(PETSC_COMM_WORLD,
            "nnz=%g allocated=%g mallocs=%g max_error=%g\n",
            (double)info.nz_used,(double)info.nz_allocated,
            (double)info.mallocs,(double)err));
  PetscCall(VecDestroy(&expected));
  PetscCall(VecDestroy(&x));
  PetscCall(VecDestroy(&y));
  PetscCall(MatDestroy(&A));
  PetscCall(PetscFree(d));
  PetscCall(PetscFree(o));
  PetscCall(PetscFinalize());
  return 0;
}
```

Confirm the configured PETSc MPI implementation and compiler. Use the matching PETSc compiler wrapper and installed package configuration, not whichever `mpicc` first appears on a shared login node. Some installations use PETSc's generated makefiles instead of a pkg-config entry; in an environment exposing the `PETSc` pkg-config module:

```bash
pkg-config --modversion PETSc
mpicc -std=c99 $(pkg-config --cflags PETSc) assembly.c \
  $(pkg-config --libs PETSc) -o assembly
mpiexec -n 2 ./assembly -n 64 -exact true -log_view > exact-64.log
mpiexec -n 2 ./assembly -n 64 -exact false -log_view > growth-64.log
```

Both cases must assemble and produce 190 structural entries when N=64; that is a derived expectation, not measured output. The vector of all ones has a product of one in the endpoint rows and zero inside. These simple values are exactly representable with standard floating-point scalar configurations. The exact branch disallows unanticipated allocation growth, while the deliberately underallocated branch permits growth to expose its cost. A dynamic-allocation control is not a recommended production default.

## Separate construction, insertion and communication costs

For a larger matrix, run on a reserved staging allocation and choose N from a prior per-rank memory and quota check. Use paired blocks on the identical communicator, with the same matrix and insertion ownership. Repeat at 2 and 4 ranks, retaining fixed dimensions for the strong-scaling pair. Capture allocation/used-entry summaries, allocation-growth diagnostics, PETSc event timings and per-rank memory. For global summed counts do not confuse sum with maximum memory pressure. A complete trial includes creating the structure, inserting values, assembly synchronization and validation; do not time only the final assembly barrier.

For genuine mesh assembly, count the cost of deriving the sparsity pattern and distributing it as well. If an application legitimately sends contributions to remote rows through PETSc's assembly interface, the example's owner-only insertions do not reproduce that workload. Qualify its insertion path separately and do not enable settings that discard off-process entries. If structurally identical matrices are rebuilt many times, report first construction and subsequent value updates separately, preserving the original mathematical structure in both.

Promote a candidate only when the numerical gate and structural counts pass, peak memory remains inside the resource reservation, and setup or total time improves under the real reuse policy. If the structure changes, rebuild and validate it; do not silence allocation errors just to obtain a faster timing. Restore the previous accepted assembly profile if correctness or memory protection regresses. Pair this with [PETSc KSP preconditioner qualification](/writing/petsc-ksp-preconditioner-convergence-scaling/) and the [open scientific applications collection](/applications/open-scientific-applications/).

Related engineering method: [SciPy COO assembly: distinguish shared coordinates from replayed elements](/writing/scipy-coo-finite-element-assembly-admission/).

Related engineering method: [DOLFINx assembly: qualify load-vector ghost accumulation before parallel solves](/writing/dolfinx-load-vector-ghost-accumulation-qualification/).
