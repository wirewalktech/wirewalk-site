---
layout: post
title: "AMReX face-centered fluxes: qualify shared-face identity before computing divergence"
seo_title: "AMReX 25.11 Shared Face Flux and Finite-Volume Divergence"
description: "Qualify AMReX face-centered MultiFab overlap ownership, synchronization and conservation across box layouts before CPU/GPU scaling tests."
summary: "A finite-volume flux balance detects inconsistent duplicate face data that ghost fills and equal box counts alone cannot validate."
date: "2027-01-02T07:33:42-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/amrex-shared-face-divergence-qualification/
tags: [AMReX, Finite Volume, Flux, MPI, GPU, Scientific Correctness]
content_type: How-to
domain: HPC application performance
application: AMReX
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, accelerators]
---

Finite-volume applications built on AMReX commonly distribute cell-centered state across boxes while storing flux or velocity on faces. Two adjacent boxes can contain the same physical face in their respective face-centered valid regions. That is not simply a ghost-cell problem: a valid face can have more than one representation, and the values need to be reconciled according to the mathematical role of the field. If the copy used on one side of a cell interface disagrees with the copy used on the other, internal fluxes fail to cancel. The result depends on box decomposition even before the system encounters a coarse-fine boundary or repartitions an AMR hierarchy.

The test here addresses a single Cartesian level and the duplicate face-value contract before calculating discrete divergence in AMReX 25.11. It deliberately complements [AMReX composite conservation after regridding](/writing/amrex-regrid-composite-conservation-qualification/), which treats covered coarse cells and hierarchy changes. This method neither replaces coarse-fine flux registers/reflux nor evaluates real application throughput. No AMReX binaries, GPU kernels or distributed application were run for this article; the local fixture is exact rational finite-volume arithmetic.

## Know which index space owns the observable

Review the tagged [AMReX Basics source documentation](https://github.com/AMReX-Codes/amrex/blob/25.11/Docs/sphinx_documentation/source/Basics.rst), particularly the Box index type, ghost exchange and nodal synchronization sections. A cell-centered box converted to face-centered storage along x acquires an extra index in x while remaining cell-centered in the other directions. The face-centered boxes can share valid indices on their boundaries. This is not the same as wider ghost regions around a cell-centered field.

Store an independent ledger of cell box IDs, index type per axis, distribution mapping, field component order, units, cell spacing, coordinate system, periodicity, ghost width, and the producer epoch of the face values. For this test, define the stored scalar as a signed face-normal velocity (or unit-cross-section flux in the one-dimensional model). Its physical units and orientation are specified by the owner application. Calculate divergence for the matching spatial direction rather than deriving it from a cell-centered average. A correct-looking sum of local face values does not necessarily represent a meaningful physical total, and double counting shared faces can invalidate it.

The [25.11 MultiFab header](https://github.com/AMReX-Codes/amrex/blob/25.11/Src/Base/AMReX_MultiFab.H) includes `OverlapMask`, which counts duplicate entries, and `OwnerMask`, whose documented owner rule is the lowest grid number containing the data. The actual owner policy must be recorded in the scientific method; a change in the order of boxes can change which copy becomes the owner. The header also differentiates average, weighted and owner-override synchronization. If two copies are contributions rather than independently computed estimates of the same value, different combining rules may apply. Do not choose average merely because it makes both values equal.

The Basics source explains that `FillBoundary` does not modify valid cells. Providing geometry periodicity enables periodic ghost exchange but does not, by itself, establish equality of valid overlapping face values. The owner-override operation serves that distinct role. Inspect missing face producers, inconsistent values or stale generation before rewriting anything; choose the synchronization rule on scientific grounds. Owner override can hide an incorrect face calculation if it is performed automatically before checking that the producer obeyed the integration method.

```text
cell box A     [ cell 0 | cell 1 ]
faces              0    1    2
cell box B                   [ cell 2 | cell 3 ]
faces                         2    3    4
                              ^
                    two copies of one physical face
```

The two copies at face index 2 should represent the same signed flux in the single-level model. In a periodic domain, corresponding periodic boundary faces are also one logical interface under the chosen wrapping convention; do not apply a nonperiodic ownership mask to test a periodic field.

## Derive a local cancellation test

For a Cartesian finite-volume cell with volume V and face-normal velocity u, the integrated discrete divergence is the sum of outward face areas times signed face velocities. The same internal face must enter the two adjacent balances with opposite signs. Summing cell-integrated divergence over a connected region should collapse to the specified external boundary flux. In one dimension with unit length and cross-section, cell divergence is simply the right-face value minus the left-face value.

The independent local fixture records two box arrays with different values at the shared interface, mimicking an application producer error. It models an ownership repair using the known approved face value, not an assumption that any chosen owner is correct. Save as `amrex_face_fixture.py`. Local execution with Python 3.12.16, January 2, 2027 ET:

```python
from fractions import Fraction as Q

# Unit spacing, unit cross-section; two tiles share x-face index 2.
left = {0:Q(1),1:Q(2),2:Q(3)}
right = {2:Q(9),3:Q(4),4:Q(5)}
def measure(a,b):
    div = [a[i+1]-a[i] for i in range(2)]
    div += [b[i+1]-b[i] for i in range(2,4)]
    boundary = b[4]-a[0]
    return div,sum(div),boundary
def show(label,a,b):
    ds,s,bd = measure(a,b)
    print(label,"divergence",",".join(map(str,ds)),
          "sum",s,"boundary",bd,"residual",s-bd)
    return s-bd
assert show("inconsistent",left,right) == -6
# Known reference determines accepted face value, not arbitrary average.
right[2] = left[2]
assert show("shared owner",left,right) == 0
# Equal duplicate values: summing face copies would double flux.
print("one shared flux",left[2],"sum of duplicate copies",
      left[2]+right[2])
print("face identity and telescoping PASS")
```

```console
$ python amrex_face_fixture.py
inconsistent divergence 1,1,-5,1 sum -2 boundary 4 residual -6
shared owner divergence 1,1,1,1 sum 4 boundary 4 residual 0
one shared flux 3 sum of duplicate copies 6
face identity and telescoping PASS
```

The per-cell values make the failure visible: divergence over the two-box domain sums to -2 while the approved external boundary flux is four. The discrepancy results exactly from the two unequal face copies. The corrected test yields the right reference divergence in each cell and the right integrated sum. Adding two equal duplicate copies would introduce a different error by counting the same physical flux twice. A global conservation test alone is not complete: errors at multiple interfaces can cancel in the global sum. Retain per-interface mismatch and cell-wise comparison with the approved reference.

The AMReX [MultiFab utility header](https://github.com/AMReX-Codes/amrex/blob/25.11/Src/Base/AMReX_MultiFabUtil.H) declares `computeDivergence` taking a cell-centered destination, an array of face-data MultiFab pointers and geometry. The [version-tagged implementation](https://github.com/AMReX-Codes/amrex/blob/25.11/Src/Base/AMReX_MultiFabUtil.cpp) checks matching component counts and accesses each corresponding face array in the cell-box iterator; the Cartesian branch uses inverse cell spacing and the two-dimensional RZ branch uses areas and volume. The implementation does not perform a valid-face synchronization as part of the divergence call. Do not blindly reuse this unit-volume arithmetic for cylindrical, curvilinear, embedded-boundary or composite AMR calculations.

## Execute a native qualification on the intended decomposition

Use a dedicated test binary linked against AMReX 25.11 with recorded version tag/commit, dimension, parallel runtime, accelerator backend, precision, compiler flags and MPI mapping. Run first in CPU double precision if available, then with the approved precision and execution backend. Keep the production application and input deck unchanged. Allocate two boxes on a single nonperiodic level along x and at least one cross-rank face if validating MPI exchange. Verify the DistributionMapping and actual box-to-rank layout; a multi-rank launch does not prove shared-face communication occurred. A single-box reference supplies the same canonical face values and cell geometry.

A useful multidimensional analytical control is a face-normal velocity proportional to the face index or coordinate in x, with all other normal velocities zero. Choose constants and spacing so expected cell divergence is exactly one specified scalar for every cell; record the independently computed net flux at both x boundaries. For a second, periodic control, use a coordinate-periodic discrete face field and compare the integral over the whole periodic region to the expected zero; record how coincident periodic faces are identified. Use the actual signed vector components consistently. Preserve input component names and units so a seemingly correct divergence of the wrong component is not admitted.

The following native C++ fragment is *proposed and unexecuted*. It assumes a correctly initialized AMReX application with nonempty MultiFabs, a cell-centered destination `div`, an array of mutable face-field pointers `flux` and matching `geom`. Each `flux[d]` is converted from the cell BoxArray to face type in direction d with the same distribution mapping, and has the same component count/order as the destination. All valid entries have been initialized in one approved producer epoch. Inspect overlap and per-copy errors independently before the owner synchronization. The explicit owner-mask overload shown here is documented in the release header and implemented in the [25.11 MultiFab source](https://github.com/AMReX-Codes/amrex/blob/25.11/Src/Base/AMReX_MultiFab.cpp).

```cpp
amrex::Array<amrex::MultiFab const*, AMREX_SPACEDIM> face_in{};
for (int d = 0; d < AMREX_SPACEDIM; ++d) {
    // Separate phase: record and qualify each duplicate valid-face value.
    auto owners = flux[d]->OwnerMask(geom.periodicity());
    flux[d]->OverrideSync(*owners, geom.periodicity());

    // Fill ghost cells separately if the application stencil needs them.
    flux[d]->FillBoundary(geom.periodicity());
    face_in[d] = flux[d];
}
amrex::computeDivergence(div, face_in, geom);
```

The test requires completion of the application producer and face-exchange phases before evaluation; honor the chosen runtime's stream and asynchronous completion contract. Synchronization at the host timing boundary alone is not a substitute for the application's data dependency. In the initial small test, construct both analytical values and independently marked duplicate copies; record the pre-sync face error by physical index, not merely the average of owner values. A failure-control copy intentionally offset at an internal face should fail the pre-sync identity check and the discrete local reference. The correct known synthetic owner then permits an isolated recovery test. This is a bounded fixture; never inject perturbations into a production fluid solve.

Check maximum per-face discrepancy, number of duplicate logical interfaces and owners, maximum cell-wise divergence error, volume-integrated residual, finite values and physical boundary flux. A ghost fill that completes without error or a passed global pressure residual is not the same as these checks. If the owner policy changes with the box ordering but the agreed mathematical flux is correctly computed, the valid scientific observable should not change beyond tolerance. Repeat with smaller boxes, alternate DistributionMapping, different rank/GPU assignment and a second periodicity condition that exercises communication. Report decomposition coverage, not just the number of tasks.

## Separate valid work from synchronization cost

Time face production, duplicate reconciliation, ghost exchange, divergence, independent checks and output separately. AMReX can change tiling and communication patterns with GPU configuration or grid size, so compare the same cell/face problem, timestep and accepted numerical tolerance. Report wall time per accepted time step or physical interval and memory footprint, then separately quantify the cost of validation outside steady-state timing. A scientifically invalid answer obtained by suppressing synchronization is not a performance improvement.

The full simulation also needs its original conservation and stability tests, especially coarse-fine flux matching and physical boundary conditions; cancellation on a uniform level is necessary but not sufficient. If a candidate fails, discard its derived flux/divergence fields, revert to the previous approved box/flux producer and synchronization policy, reconstruct the field from a clean checkpoint and revalidate before rerunning. Do not treat a changed box grid that hides the interface as a correction. Retain the validated input/method/box map and stage results with [HPC layered MPI validation](/writing/mpi-layered-test-methodology/) and the [MPI neighborhood order qualification](/writing/mpi-neighborhood-collective-halo-order-qualification/), since shared-face semantics and MPI transport/order are independent properties of a scalable solver.
