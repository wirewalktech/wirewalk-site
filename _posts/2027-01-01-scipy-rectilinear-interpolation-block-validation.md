---
layout: post
title: "SciPy grid interpolation: verify coordinates and blocked evaluation at scale"
seo_title: "SciPy RegularGridInterpolator Scientific Block Evaluation"
description: "Qualify rectilinear grid interpolation with nonuniform descending axes, a manufactured field, explicit out-of-domain masks, and bounded query batches."
summary: "Distinguish scalable evaluation from coordinate ordering errors, unintentional extrapolation and expensive spline construction in scientific postprocessing."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-rectilinear-interpolation-block-validation/
tags: [SciPy, Python, Interpolation, Scientific Data, Memory, CPU]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

Climate diagnostics, CFD sampling, imaging and multiphysics coupling often require evaluating a field at points that differ from its original grid. A rectilinear interpolation kernel may look embarrassingly parallel, yet coordinate order, boundary policy, grid construction and per-worker memory replication can dominate accuracy and cost. Treat interpolation as a scientific transformation rather than an interchangeable array copy.

The method uses the versioned SciPy 1.17.0 [RegularGridInterpolator documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.interpolate.RegularGridInterpolator.html), reviewed January 1, 2027. Its grid axes must be strictly monotonic and may be increasing or decreasing, and the values array must correspond to those axes in precisely that order. Rectilinear coordinates do not imply evenly spaced samples. The executed fixture used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 locally. No cluster or production remapping speed was measured.

## Specify the remapping contract

Write down whether each quantity is node-centered, cell-centered, or a cell-integrated quantity. A pointwise interpolator does not generally conserve integrals under transfer between meshes. Conservative remapping of fluxes or mass fractions requires a method designed to preserve the intended invariant, not a faster interpolation call. A field on a curvilinear grid cannot be represented by independent physical axes unless the coordinate transformation justifies doing so.

Validate input coordinate unit, vertical direction, time ordering and array dimension ordering against metadata. For components stored as trailing dimensions, preserve the component order with the field. Decide separately how vector quantities should transform if the coordinate bases differ. Choose an explicit boundary rule: reject out-of-domain requests, mask them, or accept extrapolation only when the physical specification permits it. A shift between cell centers and edges can create apparently valid but systematically biased values, especially at boundaries.

Linear interpolation should reproduce a field which is individually affine in every coordinate, including products such as xy. That provides a stronger fixture than a constant or a single ramp: an axis swap may accidentally pass a symmetric test, but not a field with different asymmetric coefficients and differently spaced axes.

## Manufactured three-dimensional test

The following deliberately uses a nonuniform x axis, a descending y axis and a nonuniform z axis. It tests the first and last grid nodes, distinct interior queries, and two out-of-range points. `indexing="ij"` creates array axes in the declared coordinate order. The independent field formula generates known answers; evaluating points in batches must preserve exactly the same physical sampling order.

```python
import numpy as np
from scipy.interpolate import RegularGridInterpolator
x = np.array([-1.,0.,2.,4.])
y = np.array([3.,1.,0.])
z = np.array([0.,.5,2.5])
def field(x,y,z):
    return 4 + 2*x - 3*y + .5*z + x*y
X,Y,Z = np.meshgrid(x,y,z,indexing="ij")
g = RegularGridInterpolator((x,y,z), field(X,Y,Z),
                            method="linear", bounds_error=False,
                            fill_value=np.nan)
q = np.array([[-1,3,0],[.5,.1,1.5],[4,0,2.5],[3,2,.25],
              [4.5,1,1],[0,-.1,0]])
inside = ((q >= [-1,0,0]) & (q <= [4,3,2.5])).all(axis=1)
out = g(q)
blocks = np.concatenate([g(q[i:i+2]) for i in range(0,len(q),2)])
np.testing.assert_allclose(out[inside], field(*q[inside].T),
                           rtol=1e-14, atol=1e-14)
np.testing.assert_array_equal(np.isnan(out), ~inside)
np.testing.assert_allclose(out, blocks, equal_nan=True)
print("in-domain:", int(inside.sum()), "masked:", int((~inside).sum()))
print("affine/mixed terms and blocked query: PASS")
```

Executed locally January 1, 2027:

```text
in-domain: 4 masked: 2
affine/mixed terms and blocked query: PASS
```

A NaN in the output denotes an out-of-domain point **in this fixture**, because the input grid has no missing values. A real dataset with NaNs in the source can produce additional NaNs. Carry an independently computed geometry mask and distinguish source invalidity from geometry rejection. Retain query order and mask as part of the result rather than filtering values without the original IDs. The tight tolerances above are for a small manufactured double-precision field, not a recommended universal tolerance.

## Choose construction and query geometry independently

Linear and nearest-neighbor methods have different scientific contracts. The spline methods slinear, cubic and quintic construct a tensor-product interpolant using a sparse solver; SciPy 1.17 documents the iterative default solver and allows a different construction solver and arguments. Higher degree also imposes a minimum number of grid nodes per dimension. Compare each interpolation order against appropriate accuracy and smoothness requirements rather than merely comparing requests per second.

For a production qualification, create a separate representative field and query set under scratch storage. Use the intended interpolation method, units, masking and storage formats. Time construction of the object, then evaluate fixed consecutive query blocks. Keep the same query coordinates in each trial; output must agree against a trusted serial subset within the domain tolerance.

| Experiment | Capture |
| --- | --- |
| Construct once, then evaluate repeatedly | Construction wall time and peak memory; amortized time versus number of query batches |
| Block sizes increasing geometrically | Peak resident memory, valid points per second, output/mask write cost |
| One worker versus multiple processes | Aggregate memory of grid and construction state, affinity, valid output in original order |
| Grid coverage by region | Counts inside and outside, error distribution including boundaries |
| Linear versus approved spline | Maximum and RMS error on manufactured nonlinear fields, monotonicity or physically required bounds |

A block containing B query points in d dimensions requires at least 8Bd bytes for a float64 coordinate array before results and temporaries. As a modeled lower bound, 1,000,000 three-dimensional points occupy 24 MB in decimal units just for coordinates; actual process memory can be substantially higher. Avoid constructing the entire mesh of evaluation points when the postprocessing pipeline only needs an output slab. Store chunk identifiers and destination slices, write or aggregate each bounded result without retaining the whole collection in RAM, and make output completion transactional at the application level.

Multiple processes may allocate independent interpolation state. When using MPI to partition queries, start with a common validated grid visible to every rank. A domain-decomposed input grid with spline or linear interpolation needs an explicitly chosen overlap/halo policy at each partition boundary; splitting the input grid into adjacent nonoverlapping blocks can leave candidates without the required local stencil. The replicated-grid baseline often uses more memory but provides an independent correctness check.

## Admission criteria

Admit a candidate only when source version and metadata are preserved, the manufactured tests and representative query comparisons pass, out-of-bounds treatment is explicit, and the downstream physical invariant remains acceptable. Select a query block size that fits the whole job's memory budget and meets a useful throughput target. Report valid interpolation throughput separately from geometrically rejected queries and any I/O backpressure. If a memory optimization changes an invariant, restore the previous method and investigate coordinate layout, partition overlap or dtype before continuing. Do not optimize away invalid points to inflate throughput.

Related: [SciPy streaming filter state across blocks](/writing/scipy-sos-streaming-filter-state-acceptance/), [Dask array chunk and task overhead](/writing/dask-array-chunk-task-overhead-hpc/), and [scientific computing application guides](/applications/scientific-computing/).

Related engineering method: [SciPy Gaussian filtering: qualify slab halos before scaling scientific images](/writing/scipy-gaussian-filter-halo-slab-qualification/).
