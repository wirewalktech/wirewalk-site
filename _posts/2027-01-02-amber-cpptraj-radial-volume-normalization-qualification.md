---
layout: post
title: "Amber CPPTRAJ: qualify volume-normalized RDFs before merging trajectory shards"
seo_title: "CPPTRAJ Radial Distribution: Variable Volume and Shard Merge"
description: "Reconcile CPPTRAJ 6.29.13 raw radial shell counts, frame counts and mean unit-cell volume before combining distributed trajectory results."
summary: "An executed synthetic count model shows that weighting normalized RDF curves by frame count can still be wrong when shards have different volumes."
date: "2027-01-02T06:38:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/amber-cpptraj-radial-volume-normalization-qualification/
tags: [AMBER, CPPTRAJ, Molecular Dynamics, Radial Distribution, Scientific Computing, Parallel Analysis]
content_type: How-to
domain: HPC application performance
application: AMBER
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, storage, benchmarking, reliability]
---

For an MD post-processing pipeline, assigning roughly equal numbers of trajectory frames to independent workers is an appealing way to scale radial-distribution analysis. But pressure-coupled trajectories can have different mean volumes in different shards. If each worker independently normalizes its own counts using its own mean volume, even weighting the resulting curves by the number of processed frames can change the global result. This is a reduction-contract problem; it cannot be solved merely by specifying an additional MPI rank or adjusting output precision.

The [CPPTRAJ 6.29.13 release](https://github.com/Amber-MD/cpptraj/releases/tag/v6.29.13) and its [release-pinned radial action implementation](https://raw.githubusercontent.com/Amber-MD/cpptraj/v6.29.13/src/Action_Radial.cpp), especially `SyncAction` and `Print`, establish the scope of this procedure. The [developer-maintained radial command reference](https://amberhub.chpc.utah.edu/radial-rdf/) identifies the `rawrdf`, `volume` and fixed-density policies. The hub documentation is rolling, so confirm installed help and source compatibility. This article focuses on two static, disjoint atom masks, regular distance shells, and volume normalization over a chosen frame roster. It does not qualify center-based or molecule/residue-site modes, changing topology membership, exclusions, or arbitrary cell geometry. CPPTRAJ itself was not run; the local control verifies the normalization arithmetic using synthetic counts.

## Establish the precise denominator contract

Let C_j denote the accumulated raw pair count in shell j over F frames. Let N1 and N2 be the fixed selected atom counts for two disjoint masks, P=N1*N2, and V_f the positive unit-cell volume at frame f. For the selected ordinary RDF mode, the 6.29.13 source uses the average cell volume Vbar=(sum V_f)/F when `volume` is active. The shell volume for bin j with spacing dr is

```text
S_j = (4 pi / 3) * (((j+1)*dr)^3 - (j*dr)^3)
g_j = C_j / (F * S_j * (P / Vbar))
    = C_j * Vbar / (F * S_j * P)
```

The implementation uses a general overlap correction for common atoms when calculating the pair-population factor. This contract is intentionally limited to disjoint masks so that the correction vanishes. It also distinguishes this convention from a mean of framewise density-normalized values. If a scientific analysis intentionally uses a different definition, that is a separate method and must have a separately validated baseline.

For a shard s, the local normalized curve equals C_sj * Vbar_s / (F_s * S_j * P). Frame-count weighting of those finished curves computes a sum of C_sj * Vbar_s, divided by global F * S_j * P. The global CPPTRAJ convention instead multiplies the sum of the counts by the global average volume. The two operations coincide in special cases, including identical shard mean volumes. In a general varying-volume trajectory these products need not agree. An equal-shard average adds frame-count bias on top of this effect.

The safe reduction consists of three independent additive statistics: each raw shell count, the actual number of contributing frames, and the sum of those frames' cell volumes. Use the same shell edges and population factor throughout, combine additive statistics once, then normalize once. The pinned `SyncAction` implementation sums volume, frame total and histogram bins in MPI builds before the final normalization; external job-level sharding should respect the same contract. Do not assume that all MPI builds, GPU backends or independent wrappers exercise the same source path; verify the actual installed build and compare its native output.

## Arithmetic fixture with unequal shards and changing volume

Consider two disjoint fixed selections of sizes two and three, so that P=6. In shard A, four frames have volume 1000 and raw counts 2 and 4 in the two shells. In shard B, two frames have volume 2000 and raw counts 3 and 1. Every frame has at most six eligible pair distances. Some pairs may be outside the range, so the accumulated count in the chosen bins need not equal P times F. These are intentionally synthetic counts in two shells; they need not describe an equilibrium distribution or predict the expected RDF magnitude of any material.

Save as `cpptraj_radial_fixture.py`. The standard-library script implements the formula above, contrasts two incorrect reductions, and verifies a special case where frame weighting becomes valid because mean volumes coincide.

Local execution, January 2, 2027 (ET):

```python
from math import pi, isclose
from dataclasses import dataclass
@dataclass(frozen=True)
class Shard:
    frames: int
    volume_sum: int
    bins: tuple
# Synthetic counts for fixed disjoint selections: 2 * 3 = 6 pairs/frame.
P, dr = 6, 1.0
a = Shard(4, 4*1000, (2,4))
b = Shard(2, 2*2000, (3,1))
def combine(shards):
    return Shard(sum(s.frames for s in shards),
                 sum(s.volume_sum for s in shards),
                 tuple(sum(c) for c in zip(*(s.bins for s in shards))))
def normalize(s):
    density = P/(s.volume_sum/s.frames)
    shell = [4*pi/3*((i+1)**3-i**3)*dr**3 for i in range(len(s.bins))]
    return tuple(c/(v*density*s.frames) for c,v in zip(s.bins,shell))
full=combine([a,b])
ga,gb,g=normalize(a),normalize(b),normalize(full)
wrong_eq=tuple((x+y)/2 for x,y in zip(ga,gb))
wrong_f=tuple((a.frames*x+b.frames*y)/full.frames for x,y in zip(ga,gb))
for i in range(len(g)):
    print(f"bin={i} raw={full.bins[i]} global={g[i]:.8f} "
          f"equal_shards={wrong_eq[i]:.8f} frame_weighted={wrong_f[i]:.8f}")
assert full == Shard(6,8000,(5,5))
assert not isclose(g[0],wrong_eq[0]) and not isclose(g[0],wrong_f[0])
# Equal volume is a special case where frame-weighted g is valid.
same = Shard(b.frames,b.frames*1000,b.bins)
gf=normalize(combine([a,same])); gs=normalize(same)
assert all(isclose(z,(a.frames*x+same.frames*y)/(a.frames+same.frames))
           for x,y,z in zip(ga,gs,gf))
print("Recombine raw counts, frame totals and volume sums: PASS")
```

```console
$ python cpptraj_radial_fixture.py
bin=0 raw=5 global=44.20970641 equal_shards=69.63028760 frame_weighted=53.05164770
bin=1 raw=5 global=6.31567234 equal_shards=5.68410511 frame_weighted=5.68410511
Recombine raw counts, frame totals and volume sums: PASS
```

In the first bin the exact reference to the modeled combined statistics is 44.20970641; equal-shard averaging gives 69.63028760 and frame weighting gives 53.05164770. In the second bin the two incorrect computations happen to agree with each other but still disagree with the correct reference. A plausible smooth curve can conceal either error. These values are actual output from the synthetic arithmetic script, not measured AMBER trajectory statistics or speedups. The high RDF magnitudes reflect the intentionally tiny count fixture and are not evidence of a physical concentration.

## Stage the native series with reproducible denominators

Choose an immutable staging file, topology and modest reference range. The two mask expressions must be confirmed against the topology and must be disjoint and static. Validate atom identities and selection counts rather than relying on residue naming conventions. Record exact trajectory format and decoded precision, frame indices/times, unit-cell geometry, and all relevant preparation actions. The periodic-distance convention and maximum radius must be physically valid for the trajectory box throughout the range. For a cubic or orthorhombic control, keep the maximum radius strictly below half the shortest box dimension in *every* selected frame; a general triclinic cell needs a separately derived geometric limit. Use an integral number of shell widths and avoid artificial input distances directly on bin boundaries.

The [trajin reference](https://amberhub.chpc.utah.edu/trajin/) defines start/stop/offset trajectory selection, and the [volume action reference](https://amberhub.chpc.utah.edu/volume/) describes reporting the cell volume. For a staging file in which the selected trajectory frames and masks have been checked, the following proposed command input illustrates one shard. It is not an executed CPPTRAJ session. Here the water oxygen and first-residue CA masks are placeholders for verified atom selections in the approved topology, not a selection applicable to every Amber system.

```text
trajin staged.nc 1 4 1
radial out radial.dat 1.0 2.0 :WAT@O :1@CA volume rawrdf raw.dat
volume CellVol out cellvol.dat
run
```

Use a fresh working directory per invocation and explicitly bind the same topology and trajectory. The [CPPTRAJ release-tagged CLI implementation](https://raw.githubusercontent.com/Amber-MD/cpptraj/v6.29.13/src/Cpptraj.cpp) documents and parses its input-file and topology-file options. For an approved standalone run, placing the immutable links and input in the unique scratch directory, the proposed command is:

```bash
cpptraj -p staged.parm7 -i radial.in > radial.log 2>&1
```

Retain the actual exit status and inspect the action logs; neither file presence nor shell exit code alone proves that the intended frame range was accepted. For the whole-trajectory reference change only the `trajin` range to cover all selected frames. Run one shard per disjoint subset of that exact frame roster. Read the `rawrdf` output and unit cell volumes, and confirm that each represented frame appears once. Test the conversion of the volume output into a sum at sufficient precision; the radial action itself prints the average volume for cross-checking. If the output precision is too low for the declared acceptance limits, capture an appropriately accurate volume ledger using the installed documented formatting controls or another verified reader. Do not assume a rounded text value reconstructs binary accumulators exactly.

Check the raw bin axes and number of bins; for the integral spacing example the pinned source aligns bin coordinates at the shell centers rather than lower edges. Preserve the exact precision of the emitted data. Verify that counts in a small control are nonnegative integers and that each shell count respects the fixed eligible-pairs bound. The raw data may be represented as doubles in the output, so a very large histogram merits additional integer-range and precision checks rather than silently rounding it. Confirm that no action skipped or duplicated frames. Merge only if the mask counts, site mode, exclusion policy, radius, shell spacing, imaging policy and topology identities agree. The volume policy must remain identical across trials; replacing it with a convenient constant density defines a different calculation.

Compare the independently normalized combined histogram against the whole-trajectory native curve. First compare raw counts exactly where the small deterministic target supports it, then compare volume sums and normalization within an approved tolerance consistent with output precision. Add checks for important cumulative shell occupancies and peak location, not merely a global RMS curve error. GPU arithmetic and bin-edge placement deserve separate testing: the command documentation notes a GPU single-precision path for the basic RDF calculations. If a fractional difference is observed, use known distances away from boundaries as a control and do not assume every near-edge discrepancy is a merge error.

## Resource and operations gate

Record the actual included frame count, atom counts, compressed bytes read, trajectory format, execution backend, elapsed time including shard staging and merge, peak memory, and filesystem concurrency. A shard that fails halfway through, or processes a subtly different topology, contributes no accepted output until recovered. Retry using the immutable range manifest; do not append its complete retry histogram to partial old statistics. Keep the complete monolithic control and shard-local counts to support rollback and future version audits.

For a fixed system and approved binning, the job-level parallel scheme is admitted only when the reconstructed result agrees with the same complete native population. A reduction that produces a faster file but changes the normalization is not a faster calculation. If whole-reference comparison becomes expensive at scale, retain a small representative varying-volume known-answer case for routine CI and periodically rerun a larger reference. Keep the original analysis configuration as rollback. This guide reports no measured MPI efficiency, native AMBER execution time or GPU benefit.

## Related reading

- [CPPTRAJ RMSD reference and shard validation](/writing/amber-cpptraj-rmsd-shard-reference-validation/) — freeze frame and topology identities before distributing a different analysis.
- [GROMACS RDF shard normalization](/writing/gromacs-rdf-shard-normalization-qualification/) — related geometric control with distinct normalization modes; do not transfer its denominator mechanically to CPPTRAJ.
- [GROMACS checkpoint restart qualification](/writing/gromacs-checkpoint-append-restart-qualification/) — preserve upstream trajectory identity and recovery evidence.
