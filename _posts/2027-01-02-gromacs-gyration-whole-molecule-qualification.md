---
layout: post
title: "GROMACS gyration: qualify whole-molecule reconstruction and atom weights"
seo_title: "GROMACS Radius of Gyration: PBC and Mass-Weighted Validation"
description: "Validate molecular radius of gyration in GROMACS 2025.6 with whole-molecule reconstruction, mass and atom identity, axis checks and a shard acceptance method."
summary: "A geometric NumPy oracle separates periodic wrapping and atomic weighting errors from actual conformational changes before scaling trajectory analysis."
date: "2027-01-02T03:31:25-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gromacs-gyration-whole-molecule-qualification/
tags: [GROMACS, Molecular Dynamics, Radius of Gyration, Scientific Computing, Trajectory Analysis]
content_type: How-to
domain: HPC application performance
application: GROMACS
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, storage, benchmarking, reliability]
---

Radius of gyration is often used to compare the compactness of a protein or polymer over a molecular simulation. A batch analysis can produce a discontinuity in this observable even when the molecule itself has not changed shape. The discontinuity may be caused by periodic coordinates, a changed set of atoms, or a different mass convention. This matters particularly when an ensemble is processed by separate workers, each reading a trajectory segment and reconstructing coordinates independently. More parallel workers can accelerate the wrong physical interpretation.

This procedure targets [GROMACS 2025.6 gmx gyrate](https://manual.gromacs.org/2025.6/onlinehelp/gmx-gyrate.html). Its documentation specifies mass weighting by default, permits geometry and charge weighting, describes the axis components as radii about the axes, and enables frame-wise whole-molecule reconstruction by default. The utility introduced in GROMACS 2024 is distinct from the older legacy implementation. Here the scientific question is the size of a single connected molecule with fixed atom membership, not a cluster of independently wrapped molecules. The installed local environment supplies NumPy, not GROMACS; the executed fixture below validates algebra and a simple periodic chain, not a native GROMACS calculation.

## Separate shape, embedding and weight

Let atom i have position r_i and positive mass m_i, and let M be the sum of masses. Compute the center c = sum(m_i r_i) / M, then the squared radius Rg² = sum(m_i |r_i − c|²) / M. Translation of every atom by a common vector cannot change Rg, nor can a rigid rotation change the scalar radius. Rotation can change the axis components, so compare those only in a common coordinate frame or test their invariant sum. For orthogonal Cartesian components, the squared radii about x, y and z add up to 2 Rg²; each component omits the displacement parallel to its own axis.

Coordinates stored in a periodic cell are equivalence classes of positions. If independently wrapped atoms are treated as a single Cartesian object, a small bonded molecule can appear to be stretched across a box. One cannot correct this error by subtracting a different center of mass after wrapping; the relative atom displacements are wrong. Reconstruct a coherent image of the molecule from a trusted topology and cell before computing its center. Moving that whole image to a different box origin should be harmless for the scalar observable.

Weighting is a second independent contract. A geometry-weighted radius assigns the same weight to each selected atom. A mass-weighted radius can emphasize a compact heavy-atom core even when peripheral light atoms occupy a larger volume. A pipeline that switches between those definitions mid-ensemble can manufacture apparent compaction. Preserve the topology and selected atom identities, including masses, total mass, bond topology and coordinate units. The selection's textual name is insufficient because two index files can contain different atom numbers under the same group name.

## Reproduce a boundary-crossing connected chain

The following bounded fixture builds a four-atom synthetic chain in a cubic periodic cell, using unequal positive weights. It reconstructs each bond displacement by minimum-image arithmetic along a known ordered chain. This deliberately excludes rings, ambiguous bonds crossing more than half a cell, branched topology, unconstrained independent molecules, and triclinic cells. Do not substitute this routine for production molecular reconstruction. A separate pair-distance identity provides an independent scalar reference from known unwrapped coordinates.

Save as gyrate_fixture.py and run locally with NumPy 2.3.5. The output below records an actual local execution. It is a geometric test, not an MD trajectory or a timing measurement.

```python
import numpy as np

m = np.array([1., 12., 16., 2.])
box = np.array([10., 10., 10.])
chain = np.array([[8.8, 4., 2.], [9.6, 4.2, 2.],
                  [10.4, 4.5, 2.2], [11.1, 4.8, 2.4]])

def whole_chain(wrapped):
    delta = np.diff(wrapped, axis=0)
    delta -= box * np.rint(delta / box)
    return np.vstack((wrapped[0], wrapped[0] + np.cumsum(delta, axis=0)))

def gyrate(r, mass):
    centered = r - (mass @ r) / mass.sum()
    var = (mass @ centered**2) / mass.sum()
    return np.sqrt(np.r_[var.sum(), var.sum() - var])

def pair_oracle(r, mass):
    d2 = ((r[:, None] - r[None, :])**2).sum(axis=2)
    return np.sqrt((mass[:, None] * mass[None, :] * d2).sum()
                   / (2 * mass.sum()**2))

print("NumPy", np.__version__)
ref = gyrate(chain, m)
for shift in ([0., 0., 0.], [2., -6., 9.], [21., 1., -30.]):
    raw = (chain + shift) % box
    restored = gyrate(whole_chain(raw), m)
    np.testing.assert_allclose(restored, ref, atol=1e-12, rtol=0)
    np.testing.assert_allclose(restored[0], pair_oracle(chain, m),
                               atol=1e-12, rtol=0)
    np.testing.assert_allclose((restored[1:]**2).sum(),
                               2 * restored[0]**2, atol=1e-12, rtol=0)
    print(f"translation={shift} raw_Rg={gyrate(raw, m)[0]:.6f} "
          f"whole_Rg={restored[0]:.6f}")
uniform = gyrate(chain, np.ones(4))[0]
assert abs(uniform - ref[0]) > 1e-2
print(f"mass_Rg={ref[0]:.6f} geometry_Rg={uniform:.6f}")
print("pair identity, axis identity, translations: PASS")
```

```console
$ python gyrate_fixture.py
NumPy 2.3.5
translation=[0.0, 0.0, 0.0] raw_Rg=4.481910 whole_Rg=0.558819
translation=[2.0, -6.0, 9.0] raw_Rg=0.558819 whole_Rg=0.558819
translation=[21.0, 1.0, -30.0] raw_Rg=1.614225 whole_Rg=0.558819
mass_Rg=0.558819 geometry_Rg=0.928036
pair identity, axis identity, translations: PASS
```

All three translations have exactly the same intended arrangement of atoms. The raw calculation varies substantially as wrapping changes, whereas reconstruction and the independent pair-distance identity give the same mass-weighted answer. The distinct geometry-weighted answer is also expected; it is not evidence that one weighting scheme is more accurate. Each answers a different question. The tolerance in the fixture applies to small, deterministic float64 numbers. A real trajectory has sampling and coordinate quantization error; an acceptance threshold must reflect its actual precision, units and scientific question.

## Configure a native application acceptance job

Use a short, authorized, immutable trajectory and its matching full run input topology. Include a reference conformation in which bonded atoms are intact and one that traverses a periodic boundary. Use copies of the files in a new scratch directory with a small CPU allocation. Record the GROMACS version, command help, simulation coordinate representation, cell type, topology and index hashes, selection and frame time units. Check that a named index group contains the intended atoms and forms one molecule in the topology. If the trajectory contains only a subset of atoms, verify its stored atom mapping explicitly instead of assuming an index from the full topology applies unchanged. Do not reconstruct whole molecules if necessary atoms are missing.

The following command is a documented candidate, not a command executed for this article. Substitute a group named `Molecule` in the supplied index and file copies appropriate to the site. Retain the XVG metadata, particularly the series legends and time units, to validate the parser. Choose a fresh output filename per test.

```bash
gmx --version
gmx gyrate -h
gmx gyrate -s short_run.tpr -f short_run.xtc -n selected.ndx \
  -sel 'group "Molecule"' -rmpbc -mode mass -o check-mass.xvg
```

Make a separate run with `-mode geometry` only as a negative control for the parser and the scientific definition, not as an interchangeable result. A separate `-normpbc` control on a deliberately broken wrapped conformation should expose the boundary risk; this is not a recommended production setting. Compare both against a known whole conformation and independent reference calculations from the same coordinate values and masses. If material differences arise, stop before trying rank or thread changes. [GROMACS trjconv 2025.6](https://manual.gromacs.org/2025.6/onlinehelp/gmx-trjconv.html) documents multiple distinct periodic treatments; a continuous image across time and a molecule made whole within one frame are not the same operation. Do not stack preprocessing operations without checking their effects on the selection and recorded coordinates.

## Partition output ownership instead of averaging shard radii

For a fixed connected molecule, the frame-wise result can be computed independently for each owned frame under the tested reconstruction and weighting rules. Give each work item a stable identity consisting of trajectory identity plus original frame ordinal and time. Restrict the input interval and output ownership explicitly. If overlapping segments are read for convenience, compare overlapping outputs and fail on a mismatch before removing duplicates. Do not rely solely on rounded printed time, which might collide across independent trajectories or restart files.

Compare a serial whole-trajectory analysis with at least two shard layouts, including one seam where the molecule crosses the box. Check that every frame in scope appears exactly once and in intended order. First compare scalar values and the axis-squared identity. Then compare individual axis values only if the coordinate frame stayed fixed. For a rotated trajectory, use a common aligned frame before demanding component equality. An ensemble reduction should preserve the meaning of every frame and replica, and a time average should apply the declared time or frame weights. Averaging the worker means equally biases the result if the shards contain unequal numbers of frames; if sampling intervals vary, even a global frame average requires an explicit rationale.

Measure performance only after the accepted whole and sharded results agree. Collect accepted frames per elapsed second, worker CPU time, peak memory and input bytes, plus the output merge and data staging time. Multiple readers of the same trajectory may compete for shared storage; bounded arrays of sequentially partitioned files may be preferable to launching a reader per frame. Keep one fixed trajectory, selection and precision when varying workers. Do not count duplicate frames or rejected analyses as throughput, and do not use these synthetic four-atom numbers to size real hardware.

## Acceptance and rollback

Admit a parallel configuration only if topology, mass totals and frame coverage are consistent; periodic controls and scalar invariances pass within predetermined tolerances; the reference and sharded observables agree; and a repeat run yields an accepted result. A lost atom, changed mass, ambiguous image, unsupported cell reconstruction or unexplained axis inconsistency rejects the configuration. For an aggregate of separate molecules, add a separate reference defining their relative periodic images; making each molecule individually whole does not establish the intended aggregate embedding.

On failure, retain immutable inputs and negative-control evidence, quarantine only derived analysis, and revert to the accepted serial command and image procedure. Do not modify an MD checkpoint or original trajectory to repair an analysis problem. The accepted baseline and full manifest give the next experiment a reproducible starting point. For adjacent trajectory workflows, see [RDF shard normalization](/writing/gromacs-rdf-shard-normalization-qualification/) and [checkpoint append and restart validation](/writing/gromacs-checkpoint-append-restart-qualification/). They answer different questions but use the same discipline of preserving scientific identity before optimizing computation.

Related engineering method: [MDAnalysis NoJump: qualify time-continuous unwrapping before trajectory sharding](/writing/mdanalysis-nojump-time-continuity-qualification/).
