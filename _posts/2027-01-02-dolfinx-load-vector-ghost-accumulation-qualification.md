---
layout: post
title: "DOLFINx assembly: qualify load-vector ghost accumulation before parallel solves"
seo_title: "DOLFINx 0.9.0 PETSc Load Assembly and Ghost Accumulation"
description: "Verify finite-element load-vector ownership, ghost accumulation, Dirichlet lifting and solution ghost refresh across MPI decompositions before solver benchmarks."
summary: "A two-element reference isolates distributed additive assembly from later owner-to-ghost solution synchronization."
date: "2027-01-02T07:33:42-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/dolfinx-load-vector-ghost-accumulation-qualification/
tags: [DOLFINx, FEniCS, PETSc, Finite Element, MPI, Assembly]
content_type: How-to
domain: HPC application performance
application: DOLFINx
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking]
---

A parallel finite-element solver can report a normal Krylov convergence history while solving the wrong assembled load vector. When a degree of freedom is shared by elements assigned to different MPI ranks, assembly produces contributions to that physical unknown from more than one process. A global algebraic vector has one owning rank per degree of freedom, but the local work arrays include ghosts. If the ghost-side contributions are never accumulated onto the owner, then the load and resulting solution change when the same mesh is partitioned differently. Additional solver throughput does not compensate for missing physics.

This qualification uses DOLFINx 0.9.0 with PETSc vectors and a scalar, conforming continuous Lagrange space as the minimum case. It separates the additive reverse exchange used in assembly from the owner-to-ghost forward refresh used before evaluating the solution. It complements [PETSc MPIAIJ preallocation qualification](/writing/petsc-mpiaij-preallocation-assembly-qualification/) and [Trilinos Tpetra halo import/export qualification](/writing/trilinos-tpetra-halo-import-export-qualification/), but focuses on element contributions, physical reference loads and Dirichlet treatment in the finite-element workflow. No DOLFINx, MPI or PETSc target process was run here; the only local execution is an independent exact arithmetic fixture.

## Establish the assembly contract, not a timing label

Read the 0.9.0 [dolfinx.fem.petsc API](https://docs.fenicsproject.org/dolfinx/v0.9.0/python/generated/dolfinx.fem.petsc.html) and [elasticity example](https://docs.fenicsproject.org/dolfinx/v0.9.0/python/demos/demo_elasticity.html). The assembly routines explicitly return matrices or vectors whose ghost contributions may not be finalized. The elasticity example assembles a PETSc matrix and finalizes it, assembles the load vector, applies lifting for Dirichlet constraints, accumulates ghost entries onto the owning rank with an additive reverse ghost update, and sets the constrained boundary entries. After solving, the example refreshes solution ghosts with a forward scatter. This is a useful ordering template, not a promise that every mixed-space, nested-vector or nonlinear form shares a single API signature.

The relevant ledger includes mesh partition, cell ownership, global physical degree-of-freedom identity, basis and block size, geometry, quadrature, coefficients, boundary markers and constraints, local vectors with their ghost entries, assembled owner entries, finalized matrix and solved coefficients. At the first qualification run, use one scalar component, a simple continuous P1 space and real coefficients; expand to vector/mixed spaces only after the identity mapping and norms are defined for block indices and components. Local index zero is not a cross-rank physical identifier. Use the global index map or a controlled nodal coordinate identity for the analytical fixture. Geometric coordinates alone can be ambiguous for a multi-component or discontinuous space.

```text
rank 0 owned element           rank 1 owned element
        [0 ---- 1]       [1 ---- 2]
                 |        |
                 +-- additive reduction --> owner of global DOF 1

owner value (completed solution coefficient)
                 +-- forward insert --> read-only neighbor ghost copy
```

The reverse operation combines contributions, not competing copies of an already completed value. The forward operation distributes the owner value, not another additive reduction. In iterative workflows, repeating a reverse accumulation on unchanged ghost contributions can add them again; reset or regenerate the local vector before assembling the next right-hand side. Conversely, forwarding the owner value prior to reverse assembly can overwrite a local contribution. Treat exchange order and epoch as part of the assembly logic.

The [DOLFINx linear algebra API](https://docs.fenicsproject.org/dolfinx/v0.9.0/python/generated/dolfinx.la.html) identifies local vectors and their index maps, including scatter operations. Do not combine a local sum that includes ghosts on every rank and call it a global norm. For a conforming global vector, each physical degree of freedom is counted once. Use PETSc's distributed vector operations after completed assembly or explicitly reduce owned entries only for a controlled audit.

## Local two-element arithmetic control

The model uses two neighboring two-node elements and three global degrees of freedom. The element contributions are rational nodal loads; they are intentionally unequal between elements to expose a missing contribution. A rank owns the common degree of freedom, while the other rank contributes to its local ghost. The serial reference is a global reduction by physical degree-of-freedom identity. This is not DOLFINx assembly output.

Save the following as `dolfinx_ghost_fixture.py`. Local execution with Python 3.12.16, January 2, 2027 ET:

```python
from fractions import Fraction as Q

# Two unit two-node elements; local load vectors, shared global DOF 1.
parts = [(0, (0,1), (Q(1,2),Q(1,2))),
         (1, (1,2), (Q(1),Q(1)))]
owner = {0:0,1:0,2:1}
local = {}
for rank,ids,b in parts:
    local[rank] = dict(zip(ids,b))
owned_before = {i:local[r][i] for i,r in owner.items()}
owned_after = dict(owned_before)
for rank,values in local.items():
    for i,x in values.items():
        if owner[i] != rank:
            owned_after[i] += x
serial = {i:sum(v.get(i,Q(0)) for v in local.values())
          for i in owner}
def show(label, values):
    print(label," ".join(f"{i}:{values[i]}" for i in sorted(values)),
          "sum",sum(values.values()))
show("owned before reverse add",owned_before)
show("owned after reverse add",owned_after)
show("serial reference",serial)
print("local rank1 ghost before forward:",local[1][1])
local[1][1] = owned_after[1]
print("local rank1 ghost after forward:",local[1][1])
assert owned_after == serial and owned_before!=serial
assert local[1][1] == serial[1]
print("ownership and conservation PASS")
```

```console
$ python dolfinx_ghost_fixture.py
owned before reverse add 0:1/2 1:1/2 2:1 sum 2
owned after reverse add 0:1/2 1:3/2 2:1 sum 3
serial reference 0:1/2 1:3/2 2:1 sum 3
local rank1 ghost before forward: 1
local rank1 ghost after forward: 3/2
ownership and conservation PASS
```

The owner-only sum before reverse accumulation is two rather than the reference three. The correct vector owner values are recovered with an additive exchange. The forward update subsequently makes the rank-one ghost equal to the completed owner value without altering the owner. The two gates establish the difference between assembly and field synchronization. A convergence test after a solve would not necessarily discover the first error, since the solver sees the incomplete right-hand side as its requested problem.

## Build a native one- and two-rank reference

Use a non-production allocation and a controlled environment containing DOLFINx 0.9.0, compatible MPI, PETSc/petsc4py, FFCx and Basix. Record versions, MPI implementation, scalar precision/type, PETSc index width, compiler/runtime, mesh partitioner and mapping. Do not mix PETSc builds or runtime MPI libraries across ranks. The [Poisson example](https://docs.fenicsproject.org/dolfinx/v0.9.0/python/demos/demo_poisson.html) shows the conforming Lagrange space and variational form structure.

The next script is an unexecuted proposed native test. It creates two equal elements on the unit interval, with scalar CG1 nodal basis and unit source. Since the integral of each basis function over an element of length 1/2 is 1/4, the global nodal vector in spatial order is [1/4, 1/2, 1/4], with total load one. No boundary constraints are applied in this assembly probe, so the integral identity is simple. No PDE is solved. The two-rank run is meaningful only if both ranks own cells and the shared DOF is an actual distributed interface; check the observed local cell counts and ghost map instead of assuming the partitioner assignment. The scalar coordinate mapping is deliberately restricted to this tiny continuous interval.

```python
from mpi4py import MPI
from petsc4py import PETSc
from dolfinx import mesh, fem
from dolfinx.fem import petsc
import ufl
import numpy as np

comm = MPI.COMM_WORLD
msh = mesh.create_unit_interval(comm, 2)
V = fem.functionspace(msh, ("Lagrange", 1))
v = ufl.TestFunction(V)
source = fem.Constant(msh, PETSc.ScalarType(1))
L = fem.form(source * v * ufl.dx)
b = petsc.assemble_vector(L)
imap = V.dofmap.index_map
n = imap.size_local
cells = msh.topology.index_map(msh.topology.dim).size_local
before = np.array(b.array_r[:n], copy=True)
b.ghostUpdate(addv=PETSc.InsertMode.ADD,
              mode=PETSc.ScatterMode.REVERSE)
after = np.array(b.array_r[:n], copy=True)
x = V.tabulate_dof_coordinates()[:n, 0]
rows = list(zip(x.tolist(), after.tolist()))
gathered = comm.gather(rows, root=0)
coverage = comm.gather((cells, n, imap.num_ghosts), root=0)
before_sum = comm.allreduce(before.sum(), op=MPI.SUM)
after_sum = comm.allreduce(after.sum(), op=MPI.SUM)
ok = True
if comm.rank == 0:
    ordered = sorted(item for rank in gathered for item in rank)
    print("cell/owned-DOF/ghost counts", coverage)
    print("owner sums", before_sum, after_sum)
    print("ordered nodal load", ordered)
    ok = (len(ordered) == 3 and
          np.allclose([r[0] for r in ordered], [0,.5,1],
                      rtol=0, atol=1e-12) and
          np.allclose([r[1] for r in ordered], [.25,.5,.25],
                      rtol=0, atol=1e-12))
ok = comm.bcast(ok, root=0)
b.destroy()
if not ok:
    raise SystemExit("nodal load identity failed")
```

Save as `load_probe.py` and, only in an approved test allocation under its launcher policy, execute the separate trials below. The tolerance shown is an example requirement for a double-precision build on this simple exact polynomial, not a universal mixed-precision tolerance. Adjust and record it before testing other types.

```bash
mpiexec -n 1 python load_probe.py
mpiexec -n 2 python load_probe.py
```

No output or successful launch is asserted for those commands. The proposal should include a third failure-control variant that logs the owned entries without reverse accumulation before reaching the acceptance gate. The serial run is expected to have no cross-rank contribution; the two-rank control can detect omission only when both ranks have relevant ownership/ghost coverage. If there is no actual shared assembled DOF, mark the decomposition test inconclusive and enlarge the mesh until the ownership map provides coverage. Retain the matrix/vector identities and record the printed pre/post sums, not just return codes.

## Extend the gate to constrained PDEs

A correctly assembled raw load does not guarantee that lifted boundary conditions are handled correctly. For an inhomogeneous Dirichlet problem, identify the constrained unknown values, verify that the finalized matrix represents the approved elimination or modification strategy, and include terms moved to the right-hand side as prescribed by the form. Use the documented sequence in the elasticity demo: finalize the matrix; assemble the vector; apply lifting; reverse-add ghost contributions; set prescribed known entries. For the actual solved field, scatter the owner coefficients forward before postprocessing neighbors or evaluating expressions that read ghost values. Reused functions containing ghost coefficients need an appropriate forward synchronization before assembling dependent forms. Keep the raw-load check separate from any boundary-modified sum; after imposing constraints, the raw integral-one invariant need not hold.

Then qualify the solution using a manufactured solution or separately converged scientific reference. Record norm, mesh, field identity, coefficient source and discretization error, as well as true algebraic residual and free/constrained row behavior. Compare the same mesh across one rank and multiple ranks, including at least one distinct interface location. Check supported PETSc option settings, nonlinear tolerances where relevant and partition stability. Floating-point reductions can differ slightly by order; choose scientifically justified tolerances and report unresolved errors rather than tightening solver tolerance to hide incorrect assembly.

Time mesh reading/partitioning, JIT compilation, local assembly, lifting, reverse communication, matrix finalization, preconditioner setup, solves, forward ghost updates, error evaluation and output separately. Hold the numerical formulation and accepted error fixed while comparing rank/thread placement and node topology. A high throughput figure produced by skipping reverse accumulation is irrelevant. If any reference check fails, keep the candidate assembly out of production, reconstruct the previous certified solver environment in a separate run directory, reassemble from the approved original forms and rerun the ownership and correctness tests. Do not reuse incomplete vectors or accept damaged solution files based on a converged solver flag.

The procurement conclusion should tie capacity to accepted finite-element solves, including necessary communication and constraint handling. The acquisition team should retain the actual cell/DOF distribution, raw and constrained gates, residual, accepted field accuracy and stage timings with each CPU/fabric comparison.
