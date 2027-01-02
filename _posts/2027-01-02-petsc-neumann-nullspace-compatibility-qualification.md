---
layout: post
title: "PETSc Neumann pressure solves: qualify nullspace and source compatibility"
seo_title: "PETSc Neumann Laplacian: Nullspace and RHS Compatibility Test"
description: "Validate exact nullspaces, component-wise flux compatibility, gauge constraints and true residuals for singular PETSc pressure operators before scaling."
summary: "A six-degree-of-freedom negative control shows why a global zero-sum source can still be incompatible with disconnected Neumann components."
date: "2027-01-02T03:31:25-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/petsc-neumann-nullspace-compatibility-qualification/
tags: [PETSc, Linear Solvers, CFD, Neumann Boundary, MPI, Numerical Methods]
content_type: How-to
domain: HPC application performance
application: PETSc
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A pressure Poisson problem in a closed incompressible-flow domain often determines pressure differences, not the absolute pressure offset. The linear system can be physically well posed in that sense even though its matrix is singular. Conversely, a source vector assembled with a missing boundary flux may not admit any exact solution. An iterative solver can deliver an apparently stable least-squares answer, or converge after a source correction, while the original conservation condition remains unsatisfied. Tuning preconditioners before recognizing this distinction risks accepting the wrong discretized model.

The [PETSc 3.26.3 KSP manual on singular systems](https://petsc.org/release/manual/ksp/#solving-singular-systems) describes handling an exact nullspace, including the constant mode of a Neumann Laplacian. [MatSetNullSpace](https://petsc.org/release/manualpages/Mat/MatSetNullSpace/) attaches such a space to the operator that KSP solves. PETSc documents the compatibility requirement on the transpose nullspace and distinguishes an inconsistent original system from the projected problem. The method here is scoped to real symmetric graph-Laplacian-like operators with exact constant modes, and extends only through explicitly validated component bases. It does not assume that every pressure discretization, stabilization scheme or boundary condition produces that operator.

## Test two separate invariants

For a symmetric matrix A and normalized constant vector z, a connected pure Neumann operator can satisfy A z = 0. The linear equations A x = b then have an arbitrary constant solution offset: if x satisfies the equations, x + alpha z does too. To report absolute pressure relative to a chosen reference, specify a gauge independently of solver convergence. In the finite equal-volume fixture the zero-arithmetic-mean solution is appropriate. In a production finite-volume model, the physical gauge may instead be volume-weighted, depending on the discretization and reporting requirement.

The second invariant is compatibility: zᵀ b = 0 if b lies in the range of A. For a general nonsymmetric operator, the relevant compatibility basis instead belongs to the nullspace of Aᵀ; identifying right null vectors alone is not sufficient. Form the test on the actual assembled operator and right-hand side, with their exact weighting and boundary terms. A continuum equation describing divergence is not proof that its assembled source satisfies the discrete requirement.

A disconnected domain is a particularly valuable negative control. Each connected pressure region may have its own constant mode, so a single global source sum can vanish even when regional sums are nonzero and inconsistent. In a real mesh, disconnectedness may be deliberate, or may come from blocked faces, filtering or topology errors. Establish the expected physical connectivity before choosing a basis. On mesh repartition, rebuild it using stable region identities rather than worker ownership.

## Run a deterministic numerical oracle

The fixture below uses a path graph and a two-component block-diagonal graph to model a simple equal-weight Neumann problem. A matrix of first differences defines the positive-semidefinite operator. The dense NumPy pseudoinverse is purely a small reference solver; it is not a scalable alternative to PETSc. The incompatible source is created by adding a known offset, then its constant component is removed algebraically. Measure residuals against both the original and the projected source, and inspect the removed norm. The disconnected case has equal and opposite source totals in its two components. The net global sum is exactly zero, but the component sums violate compatibility.

Save as petsc_nullspace_fixture.py; the terminal block is from a local NumPy 2.3.5 execution. These are measured arithmetic results on an artificial matrix, not PETSc iterations, native benchmark timings or CFD field results.

```python
import numpy as np

def path_L(n):
    D = np.diff(np.eye(n), axis=0)
    return D.T @ D

A = path_L(5)
u_true = np.array([1., -2., 2., -1., 0.])
b = A @ u_true
z = np.ones(5)/np.sqrt(5)
A_pinv = np.linalg.pinv(A, rcond=1e-12)
print("NumPy", np.__version__)
print(f"operator-null defect={np.linalg.norm(A@z):.3e}")
assert np.linalg.norm(A@z) < 1e-12
x = A_pinv @ b
np.testing.assert_allclose(x, u_true, atol=1e-12, rtol=0)
np.testing.assert_allclose(A@(x+4), b, atol=1e-12, rtol=0)
bad = b + 0.2
projected = bad - z*(z@bad)
x_proj = A_pinv @ projected
r_orig = np.linalg.norm(A@x_proj-bad)
r_proj = np.linalg.norm(A@x_proj-projected)
assert r_orig > 0.4 and r_proj < 1e-12
print(f"compatible residual={np.linalg.norm(A@x-b):.3e}")
print(f"bad RHS removed norm={np.linalg.norm(bad-projected):.6f}")
print(f"residual to projected RHS={r_proj:.3e}")
print(f"residual to original RHS={r_orig:.6f}")

C = np.zeros((6,6))
C[:3,:3] = path_L(3)
C[3:,3:] = path_L(3)
Z = np.zeros((6,2))
Z[:3,0] = 1/np.sqrt(3)
Z[3:,1] = 1/np.sqrt(3)
bad2 = np.array([1., 1., 1., -1., -1., -1.])
assert bad2.sum() == 0
assert np.linalg.norm(C@Z) < 1e-12
print(f"disconnected global sum={bad2.sum():.1f}")
print("component compatibility=", np.round(Z.T @ bad2, 6))
assert np.linalg.norm(Z.T @ bad2) > 2
print("connected and disconnected compatibility checks: PASS")
```

```console
$ python petsc_nullspace_fixture.py
NumPy 2.3.5
operator-null defect=0.000e+00
compatible residual=5.421e-15
bad RHS removed norm=0.447214
residual to projected RHS=5.617e-15
residual to original RHS=0.447214
disconnected global sum=0.0
component compatibility= [ 1.732051 -1.732051]
connected and disconnected compatibility checks: PASS
```

A small projected residual is attainable in the deliberately incompatible case, yet the residual to the original right-hand side is approximately 0.447. The missing condition has neither been solved nor made physically acceptable by projection. The disconnected test exposes the additional basis requirement. Thresholds for actual operators must be scaled to their units, matrix norm, arithmetic precision, source norm and acceptable physical mass-balance defect. Do not copy the fixture's floating-point tolerance to a large pressure solve.

## Add a PETSc-specific admission check

Use a small synthetic or approved mesh with known Neumann boundaries, a known compatible reference solution, and a deliberately incompatible source. Keep a short one-rank baseline and separate small MPI allocation for parallel validation, with immutable mesh and physics parameters. Verify that the connected component count, boundary-type inventory, assembled matrix checksum or equivalent stable audit and source metadata agree. Avoid using an operational CFD run or production cluster as the experimental target.

The following PETSc sequence is a C API fragment for integration into a tested application after its matrix and vectors have been assembled. It is not a complete standalone program and was not compiled or executed here. In this single-component, symmetric case, A is the actual assembled solver operator, b_original is the undeformed input vector, and b_work is a separately allocated compatible vector. Use the common matrix communicator on all participant ranks, error-check every PETSc call, and check the boolean result before proceeding.

```c
MatNullSpace ns;
PetscBool valid;
PetscCall(MatNullSpaceCreate(PetscObjectComm((PetscObject)A),
                             PETSC_TRUE, 0, NULL, &ns));
PetscCall(MatNullSpaceTest(ns, A, &valid));
PetscCheck(valid, PetscObjectComm((PetscObject)A), PETSC_ERR_ARG_WRONG,
           "Expected physical nullspace is not valid for the operator");
PetscCall(MatSetNullSpace(A, ns));
PetscCall(VecCopy(b_original, b_work));
/* Only after independent physical approval of source projection: */
PetscCall(MatNullSpaceRemove(ns, b_work));
PetscCall(MatNullSpaceDestroy(&ns));
```

The relevant API references are [MatNullSpaceCreate](https://petsc.org/release/manualpages/Mat/MatNullSpaceCreate/), [MatNullSpaceTest](https://petsc.org/release/manualpages/Mat/MatNullSpaceTest/) and [MatNullSpaceRemove](https://petsc.org/release/manualpages/Mat/MatNullSpaceRemove/). MatNullSpaceCreate supports an explicit orthonormal basis for additional modes. For multiple components, form nonoverlapping normalized component indicators in the same parallel vector layout as A. Pass the full basis with no separately declared constant mode, or construct a correctly orthonormal basis that includes the global constant mode separately. Passing both a separate constant flag and redundant component indicators violates the basis requirement. Use independent norms of A applied to the basis and verify completeness against domain topology; passing the library test for one vector does not establish completeness.

In a consistent case retain b_original without modification. For a deliberately inconsistent test, record the projection size and both residuals. In a production physical model any projection that changes net mass or flux requires an explicitly approved interpretation of that change. Otherwise reject the source and repair assembly rather than quietly shifting it. If solving a nonsymmetric problem, use the verified transpose nullspace for compatibility and the exact right nullspace for solution gauge. PETSc's singular-system procedure specifically cautions about the preconditioning side; use left preconditioning for this test and independently validate the chosen solver and preconditioner rather than assuming interchangeable behavior.

## Require accepted physics before solver timing

After solution, save the true residual vector or its independently computed norm against the original b, plus against any authorized projected b. Record the nullspace and source defects by component, chosen pressure gauge, boundary flux closure, and a physical observable insensitive to arbitrary gauge, such as a pressure difference between two interior locations. Verify that pressure correction results do not conceal an unintended global or regional flux adjustment. Use a manufactured reference with expected discrete pressure differences where possible, not merely a previous output treated as truth.

Repeat the same accepted test with an MPI decomposition cutting across regions and compare global results after applying the same gauge convention. A parallel assembly can omit or duplicate terms at partition boundaries, and an operator constructed differently by rank count might no longer possess the expected nullspace. Include a negative-control source imbalance and test that the acceptance gate rejects it even when a projected solve returns successfully. Record solver/preconditioner parameters, matrix and vector types, scalar precision, PETSc configuration and actual rank layout.

Only then time preconditioner setup, solve, compatibility checking and the accepted outer physics step separately. Pressure offsets, convergence reason and iteration count are individually insufficient measures. A pinned-degree-of-freedom formulation can be a valid alternative gauge strategy if its conservation properties are separately qualified, but do not compare it against a changed source or boundary representation. When compatibility fails, preserve the original vectors, quarantine the candidate assembly and restore the accepted mesh and boundary handling. Do not promote a new solver purely because it is faster on a silently corrected problem. See also the [PETSc preconditioner scaling procedure](/writing/petsc-ksp-preconditioner-convergence-scaling/) and [MPIAIJ assembly validation](/writing/petsc-mpiaij-preallocation-assembly-qualification/) for the adjacent performance and assembly layers.
