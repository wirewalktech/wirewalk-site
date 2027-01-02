---
layout: post
title: "AMReX: qualify composite conservation when refined grids move"
seo_title: "AMReX Regridding: Composite Conservation Tests"
description: "Test coverage masks, fine-to-coarse restriction, conservation and rank-independent regridding before scaling adaptive-mesh simulations on CPU or GPU clusters."
summary: "Use a moving fine patch and a masked composite integral to separate AMR synchronization defects from load-balancing and performance changes."
date: "2027-01-01T19:31:30-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/amrex-regrid-composite-conservation-qualification/
tags: [AMReX, Adaptive Mesh Refinement, Numerical Methods, MPI, Benchmarking]
content_type: How-to
domain: HPC application performance
application: AMReX
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

An adaptive mesh can move refinement to where a flame front, shock or transport feature needs resolution. The number of cells can change, and the distribution of those cells among nodes can change. Neither event should inject conserved material into a closed domain. The difficulty is that a naive sum of all allocated cells does not represent the physical domain: coarse cells under fine patches describe the same region twice. A load balancer or GPU optimization that changes the patch layout can make that counting error look like an emerging numerical instability.

This validation method uses the [AMReX 26.06 source for the MultiFab utilities](https://raw.githubusercontent.com/AMReX-Codes/amrex/26.06/Src/Base/AMReX_MultiFabUtil.H) and the [AmrCore tutorial source from the same tag](https://raw.githubusercontent.com/AMReX-Codes/amrex/26.06/Docs/sphinx_documentation/source/AmrCore.rst). The accompanying small model is an actual local NumPy execution, not an AMReX run, fluid calculation or measurement of distributed regridding.

## Define the conserved observable

Use a cell-centered density, not a nodal diagnostic or a face flux. In a uniform Cartesian mesh, physical mass is density multiplied by cell volume and summed over the active cells. Extend that to each AMR level but suppress coarse valid cells covered by the next finer level. The finest level needs no finer-level mask. If the levels have synchronized physical time and valid nonoverlapping cell boxes, this composite sum counts every physical region once.

For a refinement ratio of two in all three dimensions, a covered parent represents the volume of eight child cells, not two. An anisotropic ratio requires its actual product. In embedded-boundary geometry, account for fluid volume fraction; in non-Cartesian geometry, use the physical cell volume. Do not apply the simple Cartesian count blindly. Ghost cells are copies or interpolated extensions that support stencils. They do not represent additional mass.

The published AMReX header defines `makeFineMask` with caller-selectable coarse and covered values. The default coarse value is zero and the covered value is one; multiplying density by that default mask counts the cells one intended to omit. An explicit choice of one for coarse-uncovered and zero for covered removes ambiguity in a valid-cell sum. Check the appropriate overload, index type and periodicity against the exact build. The [versioned Basics source](https://raw.githubusercontent.com/AMReX-Codes/amrex/26.06/Docs/sphinx_documentation/source/Basics.rst) distinguishes valid cells from grown ghost cells and describes the distribution mapping. Exclude the latter even when a mask happens to include them.

## Separate restriction from flux correction

A conservative fine-to-coarse restriction updates state under the fine patch from its child averages, with geometry and conservation weighting chosen for the variable. When those cells become uncovered during regrid, the new valid coarse representation must contain the corresponding conserved state. A coarse value stale from a previous advance may suddenly enter the composite integral.

Flux reconciliation has a different task. With time subcycling, coarse and fine updates can integrate different fluxes across the coarse-fine interface. The tutorial documents a flux register and reflux correction at synchronization; averaging down covered state is not a substitute for that correction. A valid conservation test needs separate ledger rows for advance, synchronization and regrid so a residual cannot be misattributed.

The fixture below isolates regrid accounting with no physical time advance. The fine patch moves right by one coarse cell. Deliberately stale coarse values under the old patch demonstrate why covered coarse state must not enter the old sum, and why restricting the old fine state before exposing cells matters.

## Run the isolated known-answer model

Use a private working directory with NumPy installed. Save the script as `amrex_coverage.py`; it uses no filesystem or network data. It is deliberately a one-dimensional, equal-volume arithmetic model with ratio two, not a simulation of AMReX internals.

```python
# Standalone mathematical model; no AMReX runtime is called.
import numpy as np

coarse=np.array([1.,9.,9.,4.])  # deliberately stale covered cells
dx=0.25
old_cells=np.array([1,2])
fine=np.array([[1.5,2.5],[2.5,3.5]])
def integrate(c, cells, f):
    keep=np.ones(c.size,dtype=bool)
    keep[cells]=False
    return c[keep].sum()*dx+f.sum()*dx/2
old=integrate(coarse,old_cells,fine)
bad_duplicate=coarse.sum()*dx+fine.sum()*dx/2
# Average down old fine state before uncovering old cell 1.
restricted=coarse.copy()
restricted[old_cells]=fine.mean(axis=1)
new_cells=np.array([2,3])
new_fine=np.array([[2.5,3.5],[3.5,4.5]])
new=integrate(restricted,new_cells,new_fine)
bad=integrate(coarse,new_cells,new_fine)
print(f"NumPy {np.__version__}; modeled coarse dx={dx}, refinement=2")
print(f"old composite={old:.6f}; double-counted={bad_duplicate:.6f}")
print(f"new composite={new:.6f}; stale derefinement={bad:.6f}")
print(f"correct mass defect={new-old:.6f}; stale defect={bad-old:.6f}")
assert old==2.5 and new==old and bad!=old and bad_duplicate!=old
```

Executed locally January 1, 2027 (ET):

```console
$ python amrex_coverage.py
NumPy 2.3.5; modeled coarse dx=0.25, refinement=2
old composite=2.500000; double-counted=7.000000
new composite=2.500000; stale derefinement=4.250000
correct mass defect=0.000000; stale defect=1.750000
```

The large bad results are engineered controls. They verify the diagnostic catches missing masking and stale derefinement; they do not quantify a defect in AMReX. Because the assigned densities and volume factors are exactly representable, this fixture uses exact equality. Real solutions require a physically justified tolerance.

## Acceptance procedure for a candidate AMReX build

Use a small isolated conservation case in the actual application's test suite; choose a periodic or closed domain with no source term, a documented conservative discretization and deterministic prescribed refinement tags. Save a clean restart artifact before experimenting. Do not switch reflux off, change production inputs, or modify solver code to force a pass. The test owner should instrument the already supported average-down and regrid hooks. Start with one CPU rank, then repeat with the site's candidate rank placements and GPU build if supported.

1. Record the application revision, AMReX revision, compiler, floating-point mode, MPI and device runtime, conserved component, cell measure, refinement vector, grid sizes, physics boundaries and regrid schedule.
2. Force a reproducible moving patch, with at least one covered-to-uncovered and one uncovered-to-covered coarse region. At a synchronized step immediately before change, save patch bounds, valid cell counts, covered counts and the volume-weighted integral using the hierarchy mask.
3. Measure the same composite integral immediately after regrid at the same physical time. Independently verify that the sum of active volumes equals the physical domain volume. For an embedded-boundary case, compare active fluid volume using the same geometric representation; do not assume it will be invariant for a moving boundary.
4. Advance with regrid disabled in a control run, keeping the same physics and time horizon. Track net boundary flux and sources where they exist. Record pre- and post-synchronization sums as distinct events, and verify the residual against the signed integrated flux/source balance.
5. Repeat with multiple ranks, then candidate rank/GPU placements, retaining the same tagging specification. Compare physical integrals and field error norms at matched resolution or on a common reconstructed mesh. Do not compare raw array positions or demand identical grid IDs across different distribution maps.

For a real run, freeze absolute and relative error allowances before comparing alternatives. Scale the absolute allowance to the physical error budget; use an appropriate scale such as initial mass or total magnitude rather than dividing by a nearly zero net conserved quantity. Fail any run with missing levels, unsynchronized timestamps, an incorrect mask-volume total, NaN/Inf, or a regrid discontinuity above the accepted bound. For a smooth known-answer advection problem, use an independent analytic or high-resolution fixed-grid comparison as well; global conservation alone can conceal a bad spatial solution.

## Measure the cost of a passing configuration

Measure local-cell updates, coarse/fine wall time, regrid wall time, patch migration bytes if available, peak memory, ghost/fill exchange time and reduction overhead separately. Report run-level time to a valid physical horizon rather than comparing cells per second across runs that refine different regions. Sampling only rank zero hides migration tails; report the slowest rank's phase time and level-by-level active cells.

An uneven patch can produce good average GPU occupancy but leave a slow rank on the critical path. Too many small boxes can also add ghost work and MPI messages. Compare box count and surface-to-volume ratio, not merely rank count. A candidate with a smaller memory footprint may still lose time to frequent regridding and communication. Preserve a fixed refinement-policy run as the baseline so a speedup cannot be bought by quietly removing physical resolution.

Promote only those build/layout candidates that satisfy the volume, per-regrid and conservation-ledger gates, field accuracy and reproducible restart. Retain the known-good configuration and restart artifact for rollback; do not overwrite the accepted output if the candidate fails.

## Related engineering guides

- [deal.II distributed vector ghost lifecycle](/writing/dealii-distributed-vector-ghost-lifecycle/) explains why cached ghost values are not additional degrees of freedom.
- [OpenFOAM signed boundary flux qualification](/writing/openfoam-signed-boundary-flux-qualification/) addresses conservation diagnostics with physical boundary flux.
- [WRF restart checkpoint continuity](/writing/wrf-restart-checkpoint-continuity-validation/) covers state continuity after restart.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize related solver and architecture workflows.

Related engineering method: [AMReX face-centered fluxes: qualify shared-face identity before computing divergence](/writing/amrex-shared-face-divergence-qualification/).
