---
layout: post
title: "GROMACS RDF: qualify normalization before merging trajectory shards"
seo_title: "GROMACS RDF: Parallel Shards, Pair Counts and Normalization"
description: "Validate gmx rdf reference counts, periodic distances, shell volumes and shard-weighted pair distributions before scaling molecular trajectory analysis."
summary: "A deterministic periodic-distance oracle demonstrates why unequally sized trajectory shards cannot simply have their radial distribution curves averaged."
date: "2027-01-01T20:36:14-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gromacs-rdf-shard-normalization-qualification/
tags: [GROMACS, Molecular Dynamics, Trajectory Analysis, RDF, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: GROMACS
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, storage, benchmarking, reliability]
---

Analysis of a large molecular trajectory frequently becomes an independent HPC workflow. Splitting trajectory frames among nodes can accelerate pair-distance analysis, but the resulting curves are often already normalized. Averaging those curves equally when workers processed unequal numbers of frames changes the radial distribution function (RDF). Changing selection membership, periodic treatment or the normalization density introduces additional differences. The scientific error is not apparent from a successful batch job or a plausible-looking first peak.

This procedure targets [GROMACS 2025.6 gmx rdf](https://manual.gromacs.org/2025.6/onlinehelp/gmx-rdf.html) and its [radial distribution function reference](https://manual.gromacs.org/2025.6/reference-manual/analysis/radial-distribution-function.html). The fixture below is actually executed with NumPy; it is an independent geometric and arithmetic model, not an executed GROMACS trajectory calculation.

## Establish the population and normalization contract

An RDF describes how population density varies with distance relative to a reference population. In a cubic periodic cell, a simple fixed-population calculation counts reference-to-target distances into radial shells, divides by the reference count and number of frames, then divides by the spherical shell volume and target number density. If the populations are distinct and constant, the raw pair count is particularly easy to inspect. Changing the scientific question changes the required normalization. An atom-based RDF is not interchangeably a molecule's center-of-mass RDF, and an intramolecular exclusion policy changes which pairs contribute.

The command documentation identifies three normalization factors: average number of reference positions, bin volume, and average selection density. The `-norm rdf` option uses all three; `-norm number_density` uses the first two; `-norm none` still scales with bin width and average reference count. Despite its name, `none` does not return a raw integer histogram. Integrating that curve over distance yields pair counts under its reference normalization.

The documentation also states that topology exclusions do not alter the nominal normalization factor. Do not use a different factor for a shard merely because it contains fewer eligible pairs. Freeze reference and target selections, whole-molecule options, PBC, bin spacing, maximum radius, and topology/exclusion policy. In the simple orthorhombic fixture, take a radius shorter than half the box edge; a general triclinic or fluctuating cell requires its own valid distance and density conventions.

For static nonchanging reference populations and uniform frame weights, recover or combine `-norm none` curves using the number of included frames. When the reference population varies, a raw pair tally and a denominator ledger are safer than an average of finished curves; normalization involving average reference counts and average selection density may not commute with a shard-local normalized result. Do not assume frame weighting of fully normalized RDFs is exact for changing density.

## Run a small pair-count oracle

The script uses four frames, one reference and three target positions in a cubic box of edge 10 arbitrary length units. Distances below 3 are binned in unit-width shells. The first shard has only one frame and the second has three, intentionally exposing a weighting mistake. Several targets are close under minimum-image periodicity but far in the wrapped-coordinate representation. All distances are away from bin boundaries.

Save the following as `gmx_rdf_shards.py` in a private scratch directory. It uses the elementary orthorhombic minimum-image operation and exact spherical-shell volumes as an independent model. It does not predict a particular GROMACS file's bin-center conventions or infer instrument noise.

```python
import numpy as np

edges=np.arange(4.0); dr=edges[1]-edges[0]; box=10.
reference=np.array([0.2,0.,0.])
targets=np.array([[9.7,0,0],[1.7,0,0],[2.7,0,0],
                  [0.6,0,0],[0.8,0,0],[4.2,0,0],
                  [9.5,0,0],[1.8,0,0],[4.0,0,0],
                  [9.8,0,0],[0.7,0,0],[1.9,0,0]]).reshape(4,3,3)
def counts(block, pbc=True):
    d=block-reference
    if pbc:
        d-=box*np.rint(d/box)
    return np.histogram(np.linalg.norm(d,axis=-1),edges)[0]
all_counts=counts(targets)
shards=(targets[:1],targets[1:])
nref=1
none=[counts(s)/(len(s)*nref*dr) for s in shards]
merged=sum(v*len(s) for v,s in zip(none,shards))/len(targets)
unweighted=np.mean(none,axis=0)
no_pbc=counts(targets,pbc=False)
shell=4*np.pi/3*np.diff(edges**3)
rho=3/box**3
rdf=all_counts/(len(targets)*nref*shell*rho)
print(f"NumPy {np.__version__}; frames={len(targets)}; bins={edges.tolist()}")
print(f"counts={all_counts.tolist()} no_pbc_counts={no_pbc.tolist()}")
print(f"shard curves={none[0].tolist()}, {none[1].tolist()}")
print(f"weighted={merged.tolist()} unweighted={unweighted.tolist()}")
print(f"pairs_per_ref={merged.sum()*dr:.6f} RDF_bin0={rdf[0]:.6f}")
assert np.array_equal(all_counts,[6,3,1])
assert not np.array_equal(no_pbc,all_counts)
assert np.allclose(merged,all_counts/(len(targets)*nref*dr),atol=1e-14,rtol=0)
assert not np.allclose(unweighted,merged)
```

Actual local execution January 1, 2027 (ET):

```console
$ python gmx_rdf_shards.py
NumPy 2.3.5; frames=4; bins=[0.0, 1.0, 2.0, 3.0]
counts=[6, 3, 1] no_pbc_counts=[3, 3, 1]
shard curves=[1.0, 1.0, 1.0], [1.6666666666666667, 0.6666666666666666, 0.0]
weighted=[1.5, 0.75, 0.25] unweighted=[1.3333333333333335, 0.8333333333333333, 0.5]
pairs_per_ref=2.500000 RDF_bin0=119.366207
```

The bad unweighted curve changes the histogram integral and its radial shape. Ignoring PBC removes three near pairs. Neither negative control corresponds to a measured GROMACS defect. This synthetic low-population fixture has no physically meaningful equilibrium distribution; the large modeled first RDF bin is a consequence of that artificial geometry.

## Qualification on the actual GROMACS analysis pipeline

On an approved staging allocation, use a small, immutable trajectory with documented atom ordering and time stamps, topology, and user-defined index groups. Choose fixed disjoint atom selections and a box/radius combination supported by the geometry. For the baseline, generate a single-run reference curve; then run the exact identical settings against unequal sharded trajectory files. Use existing tested frame-splitting tools, and validate the shard manifest against the original frame IDs and counts before reading results. Match all selections and atom order across shards, including the group of atoms actually retained in each trajectory.

The following documentation-based staging command assumes the topology and index file already exist and a fresh private output directory. Assign a distinct output path for every whole-file and shard run; do not run concurrently against the same output. Verify that the installed command accepts the documented options, and record the exact selection definitions. The shell variables are explicit so the command cannot confuse the intended trajectory files with some default input.

```bash
: "${TRAJ:?Approved staging trajectory}"
: "${TOP:?Matching topology}"
: "${INDEX:?Matching index groups}"
: "${OUT:?Unique scratch output path}"
: "${REFSEL:?Fixed reference selection expression}"
: "${TARGETSEL:?Fixed target selection expression}"
: "${RMAX:?Validated radius in nm}"
gmx --version
gmx rdf -f "$TRAJ" -s "$TOP" -n "$INDEX" \
  -ref "$REFSEL" -sel "$TARGETSEL" -pbc \
  -bin 0.02 -rmax "$RMAX" -norm none -xvg none -o "$OUT"
```

This command was not executed here. The radius and bin width are explicit; adjust both only as part of a newly declared numerical test. If using different molecule-whole or exclusion behavior from the defaults, specify it consistently. GROMACS's topology exclusion option requires atom-based selections; a center-based selection answers a different question.

Before merging, check the output radius columns match exactly to the precision emitted by the program. Verify one record per completed shard and independently count represented frames; reject gaps, duplicate frames, conflicting step times and changing reference membership in this simple fixed-population method. Weight each shard's curve by the included number of frames, divide by their total, and compare against the whole-trajectory `-norm none` baseline using a predefined absolute and relative tolerance informed by output precision and expected counts. For the fixture, also compare the curve integral against independently known near-pair counts. For a physical trajectory compare cumulative coordination numbers and important peak positions, not only pixel similarity of the curve. If density or reference membership varies, establish a separate verified raw-count/density protocol rather than extrapolating this merge.

## Time accepted curves rather than successful workers

Benchmark end-to-end elapsed time from trajectory availability to a validated merged result, including any shard extraction, file staging, parse/merge overhead, and retries. Record frames per second only for complete and accepted data; a job that silently skips frames will look faster if analysis throughput is computed from its nominal requested range. Include actual selection sizes, radius, atom count, trajectory precision, chunk sizes, rank/thread settings, filesystem mount and worker peak memory. Separate I/O and pair-search phases when reliable evidence identifies their boundaries.

Candidate deployments with many readers may generate metadata pressure or compete for the same compressed trajectory file. Staging per-node copies can shift cost to the initial distribution and local capacity. Compute the useful throughput for the complete workflow before deciding to buy more nodes or storage bandwidth.

Promote only when the accepted curve agrees with the whole-file baseline, frame and selection identities close, and scientific observables meet their agreed bounds. Retain the unmodified trajectory, baseline settings, command records and last known-good merge. If the candidate fails, quarantine its outputs and revert to the accepted single-file or prior sharding configuration, without altering the source evidence.

## Related engineering guides

- [GROMACS checkpoint restart and append safety](/writing/gromacs-checkpoint-append-restart-qualification/) establishes complete continuation and frame identity.
- [Amber CPPTRAJ fixed RMSD reference](/writing/amber-cpptraj-rmsd-shard-reference-validation/) illustrates a distinct trajectory-shard reference contract.
- [SciPy periodic-neighbor qualification](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) covers periodic geometry in scientific analysis.
- [HPC Applications](/applications/) and [Reference Library](/library/) organize reproducibility and performance guides.

Related engineering method: [SciPy quaternion trajectories: reconcile sign continuity between shards](/writing/scipy-quaternion-shard-orientation-qualification/).

Related engineering method: [GROMACS gyration: qualify whole-molecule reconstruction and atom weights](/writing/gromacs-gyration-whole-molecule-qualification/).

Related engineering method: [GROMACS dihedral analysis: qualify circular means across trajectory shards](/writing/gromacs-dihedral-circular-shard-qualification/).
