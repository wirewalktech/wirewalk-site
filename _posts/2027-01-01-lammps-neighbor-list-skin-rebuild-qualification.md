---
layout: post
title: "LAMMPS neighbor lists: qualify skin distance and rebuild cadence"
seo_title: "LAMMPS Neighbor List Skin and Rebuild Performance Testing"
description: "Test LAMMPS neighbor skin and rebuild policy against a safe LJ reference, force checks, energy drift, neighbor statistics, and MPI timing."
summary: "Separate pair-search cost from list-build and migration cost while validating that no force interactions are lost."
date: "2027-01-01T10:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/lammps-neighbor-list-skin-rebuild-qualification/
tags: [LAMMPS, Molecular Dynamics, MPI, Neighbor Lists, Correctness, Benchmarking]
content_type: How-to
domain: HPC application performance
application: LAMMPS
app_family: open-scientific-applications
---

LAMMPS frequently trades short-range pair computation against the work to find those pairs. Increasing the neighbor skin can amortize list-building overhead at the expense of more pair candidates and a larger communication region. Delaying list updates too aggressively can also omit a pair that enters the force cutoff after a list was built. A tuning campaign that reports only timesteps per second without proving comparable forces and trajectory validity is incomplete.

The procedure below targets the LAMMPS 30 December 2026 documented release. The official [neighbor command](https://docs.lammps.org/neighbor.html), [neigh_modify command](https://docs.lammps.org/neigh_modify.html) and [run output reference](https://docs.lammps.org/Run_output.html) were checked January 1, 2027. The LJ simulation is a reproducible staging recipe, not an executed LAMMPS benchmark. A separate local geometry fixture illustrates one missed-pair invariant.

## A bounded single-node problem

Prepare a disposable directory in an approved four-core MPI test allocation. Use a CPU executable built with MPI and the standard LJ pair style. Verify the executable with `lmp -h`, pin ranks with the site-approved launcher, and record the release, compiler, precision, rank count and node profile. Keep any production force field, constraints, integration settings and accuracy criteria separate from the toy system; this example is not a prescription for those settings.

Save the following as `in.skin`. The FCC system is a synthetic periodic short-range workload, not a material or biological simulation. The larger 12-by-12-by-12 lattice contains 6,912 atoms.

```text
units lj
atom_style atomic
boundary p p p
lattice fcc 0.8442
region domain block 0 12 0 12 0 12
create_box 1 domain
create_atoms 1 box
mass 1 1.0
velocity all create 1.0 84917 mom yes rot no dist gaussian

pair_style lj/cut 2.5
pair_coeff 1 1 1.0 1.0 2.5
pair_modify shift yes
neighbor ${skin} bin
neigh_modify every 1 delay 0 check ${check}
timestep 0.002
fix dynamics all nve
thermo_style custom step atoms temp pe ke etotal press
thermo 100
dump snapshots all custom 1000 traj.dump id x y z fx fy fz
dump_modify snapshots sort id
run 5000
```

The `skin` distance here is in reduced LJ units and does not transfer numerically to a simulation using `metal` or `real` units. The baseline uses `check no` with a rebuild every eligible step; compare it with guarded `check yes` candidates, which permit a build when the displacement criterion is met. Preserve every physics and integration parameter across cases.

```bash
for case in reference tight medium wide; do
  mkdir "$case" || exit 1
  cp in.skin "$case/"
done
(cd reference && mpiexec -n 4 lmp -in in.skin -var skin 0.3 -var check no)
(cd tight     && mpiexec -n 4 lmp -in in.skin -var skin 0.2 -var check yes)
(cd medium    && mpiexec -n 4 lmp -in in.skin -var skin 0.4 -var check yes)
(cd wide      && mpiexec -n 4 lmp -in in.skin -var skin 0.8 -var check yes)
```

The three candidate distances are proposed trial settings. Do not test reduced rebuild frequency by setting `check no` and a large `every` value on a valuable simulation. The documented `every`, `delay` and `check` jointly constrain the rebuild decision; displacement checking cannot protect the timesteps at which a check is not eligible. Restart writes and certain fixes can require a rebuild, so keep their cadence unchanged across timed comparisons.

## Correctness comes before timings

Compare the initial state and the forces for identical coordinates. Sorted atom IDs simplify this check; coordinate trajectories will eventually diverge under floating-point reorderings. For selected snapshots from a candidate, re-evaluate the force field on those *same* configurations with the reference policy before considering performance. Ensure boundaries, image coordinates, atom identities and all interaction settings match in that comparison. In this isolated NVE case compare relative energy drift and maximum short-window deviation with the reference under predefined tolerances. Do not assume that zero reported dangerous builds alone proves scientific equivalence.

A useful invariant can be checked even without the MD executable. This one-dimensional, nonperiodic, two-particle geometry deliberately ignores periodicity and dynamics:

```python
cutoff, skin = 2.5, 0.4
old = (0.0, 3.0)
new = (0.3, 2.7)
listed = abs(old[1] - old[0]) <= cutoff + skin
interacts = abs(new[1] - new[0]) < cutoff
assert not listed and interacts
assert max(abs(a-b) for a,b in zip(old,new)) > skin/2
print("missed-pair counterexample: PASS")
```

This invariant was executed with local Python on January 1, 2027 and returned:

```text
missed-pair counterexample: PASS
```

That demonstrates why a neglected list update *can* miss an interaction; it does not measure LAMMPS or assert that any of its default policies fail.

## Interpret the output in terms of cluster design

For every accepted repetition, collect wall time, loop time, atom-steps/s, neighbor builds and dangerous-build count, per-rank memory and neighbor count, plus Pair, Neigh and Comm timing breakdown. Check imbalance across ranks, especially when changing skin raises ghost-atom work. Run repeated paired comparisons on the same reserved resources and alternate order. Output and setup overhead matter for end-to-end throughput; when eliminating diagnostic dumps from performance repetitions, remove them from every candidate and separately retain the validated diagnostics.

| Observation | Follow-up |
| --- | --- |
| Neigh time falls while Pair and Comm grow | A larger list may be shifting cost rather than saving time |
| A large skin raises memory or rank imbalance | Recheck decomposition and memory headroom at the intended node density |
| Faster timing with failed force comparison or concerning build diagnostics | Reject the candidate; restore the validated neighbor policy |
| Candidate passes all checks and reduces allocation time on multiple representative cases | Promote only for the tested force style, build, scale and dynamics envelope |

Accelerated packages can impose additional neighbor-list constraints or use their own implementations. Repeat the same acceptance checks with the exact accelerator package and supported settings rather than applying CPU conclusions unchanged. See [LAMMPS Kokkos rank/thread qualification](/writing/lammps-kokkos-rank-thread-precision-qualification/) and [scientific simulation guide collection](/applications/open-scientific-applications/).

Related engineering method: [LAMMPS MSD: qualify displacement references across restart partitions](/writing/lammps-msd-restart-reference-continuity/).

Related engineering method: [LAMMPS per-atom stress: reconcile global pressure and rank ownership](/writing/lammps-per-atom-stress-pressure-reconciliation/).
