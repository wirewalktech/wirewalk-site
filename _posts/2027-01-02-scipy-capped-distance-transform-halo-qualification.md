---
layout: post
title: "SciPy distance transforms: prove a physical-radius halo before tiling"
seo_title: "SciPy distance_transform_edt: Exact Capped Distance Halo Validation"
description: "Validate tiled Euclidean distance transforms for anisotropic scientific volumes with a physically derived halo, explicit boundaries and an independent nearest-site oracle."
summary: "A local SciPy fixture checks a radius-capped distance field against direct physical-coordinate distances and identifies no-halo seam errors."
date: "2027-01-02T01:31:56-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-capped-distance-transform-halo-qualification/
tags:
- SciPy
- Scientific Imaging
- Distance Transform
- Domain Decomposition
- Benchmarking
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Euclidean distance fields appear in scientific imaging, geometry processing, segmentation, materials simulation and voxel-based diagnostics. For a binary volume, a distance transform assigns each foreground cell its Euclidean distance to a background site. An unrestricted transform is a global nearest-site problem: the closest background location can be far outside the local tile. A rank that computes only its stored slab has no general exactness guarantee, even if adjacent slabs share a few ghost cells. In some applications, however, the downstream observable intentionally saturates the distance at a declared physical threshold. A clipped distance function has a finite dependency region that can be derived in physical units before allocating halos.

The [SciPy 1.17.0 distance_transform_edt documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.distance_transform_edt.html) defines the exact Euclidean distance from foreground to background, conversion of input to a binary mask, dimension-specific sampling, and optional nearest-feature indices. The following test uses the distance-only function with positive anisotropic spacing and a deliberately capped output. It does not establish a distributed implementation of the unrestricted transform, correctness of nearest-feature identities, periodic boundaries, a particular clinical measurement, or hardware performance. A local native fixture was executed using SciPy 1.17.0.

## Define distance, sampling and output semantics

Agree on which Boolean value denotes the foreground and which denotes a background site, the voxel spacing along every array axis, units and true boundary behavior. A background site might denote an actual interface, a pore or a segmented material class depending on the problem. The mask in SciPy is interpreted as zero versus nonzero. This is not a signed distance field: all foreground distances are nonnegative, and zeros are background. To represent a signed field, define both sides and independently qualify the physical sign convention and interface placement.

For this clipped-distance problem, every global foreground index i gets the minimum of R and the nearest physical Euclidean distance to any in-domain background site; a background cell has distance zero. R is positive and specified in physical units. If the global mask lacks any background sites, define the field as entirely R under the clipped in-domain definition. This mathematical convention must not be assumed to match whatever a particular native transform returns for an all-foreground array. Handle the case explicitly and record it as a domain state, not evidence of an observed surface. The fixture does not model a physical background outside the volume, wraparound or periodic boundary.

For a tile cropped from a uniformly spaced Cartesian image, let spacing along axis k be s_k. Any feature that can yield an unclipped distance less than R must differ from the target index along that axis by less than R/s_k. Thus a conservative integer halo depth ceil(R/s_k) along every partitioned axis contains all potential background sites that can change the clipped result. A rectangular halo is sufficient even though the relevant physical neighborhood is a ball, because the box encloses that ball. At the true nonperiodic volume boundary crop the available halo; do not invent extra zero-valued background cells. For interior windows evaluate the nearest distance to the actual background within the window, clip at R and keep only core outputs. If the window contains no background, return R for that region before invoking any native transform. Optional nearest-site indices can still differ legitimately in ties or refer outside a local coordinate frame and are not qualified by this distance-only proof.

## Native anisotropic slab fixture

Save the following as `distance_halo.py`. A nine-by-twelve synthetic mask has three background sites placed away from a uniform pattern, with row spacing two physical units and column spacing one unit. Partition into three row slabs with an acceptance cap of four physical units, hence a conservative two-row halo at each artificial boundary. The entire column axis remains available. The brute-force oracle enumerates all three global background sites and computes distance from every target in physical coordinates. That oracle is intentionally tiny and would be prohibitively expensive for a production scientific volume.

```python
import math
import numpy as np, scipy
from scipy.ndimage import distance_transform_edt
m=np.ones((9,12),dtype=bool)
m[1,2]=False; m[5,9]=False; m[8,4]=False
spacing=(2.,1.)
radius=4.
whole=np.minimum(distance_transform_edt(m,sampling=spacing),radius)
def capped_distance(region):
    if region.all():
        return np.full(region.shape,radius)
    return np.minimum(distance_transform_edt(region,sampling=spacing),radius)
def slabs(halo):
    out=[]
    for a,b in zip([0,3,6],[3,6,9]):
        lo=max(0,a-halo); hi=min(m.shape[0],b+halo)
        out.append(capped_distance(m[lo:hi])[a-lo:b-lo])
    return np.concatenate(out)
exact=slabs(math.ceil(radius/spacing[0]))
naive=slabs(0)
# Independent all-sites distance oracle for this tiny fixture.
zeros=np.argwhere(~m)
oracle=np.empty(m.shape)
for i,j in np.ndindex(m.shape):
    oracle[i,j]=min(radius,min(math.hypot((i-u)*spacing[0],(j-v)*spacing[1])
                               for u,v in zeros))
print('SciPy',scipy.__version__)
print('row halo:',math.ceil(radius/spacing[0]))
print('no-halo mismatches:',int(np.count_nonzero(~np.isclose(naive,oracle))))
print('capped halo matches:',bool(np.allclose(exact,oracle)))
print('global EDT matches:',bool(np.allclose(whole,oracle)))
assert np.allclose(exact,oracle) and np.allclose(whole,oracle)
assert not np.allclose(naive,oracle)
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python distance_halo.py
SciPy 1.17.0
row halo: 2
no-halo mismatches: 6
capped halo matches: True
global EDT matches: True
```

Without halos, six cell values differ from the independent nearest-site oracle. With two rows of halo, the complete capped field matches the oracle, as does the full-volume SciPy calculation in this fixture. A no-halo tile can still produce a believable distance gradient; displaying one visually smooth rendered image is not an acceptance check. Because the requested output stops at four units, an omitted site beyond the derived bound cannot reduce the value below the clip threshold. If downstream work starts consuming the full distance, a different radius, or exact nearest-feature IDs, the qualification is invalid and the new requirements need an algorithm appropriate to those dependencies.

## Model memory and storage amplification

For a three-dimensional core of B_x by B_y by B_z cells and halos H_x, H_y and H_z, the interior expanded working volume is the product of B_k+2H_k, assuming all axes are partitioned. The ratio to the core volume measures the ideal input read amplification from independently loaded tiles. For a modeled core of 64 by 128 by 128 cells and physical spacings of 2, 1 and 1 units, with a cap R=8 units, the halo depths are 4, 8 and 8. Expanded volume is 72 by 144 by 144 cells, versus 64 by 128 by 128; the ratio is approximately 1.424. These numbers describe cells before cache, backing-store compression, workspace allocation, binary input conversion and output payload. The native distance output is float64 in the documented interface. At eight bytes per cell the expanded distance array alone would be about 11.94 MB in decimal units for this modeled tile, excluding the input and all other working allocations. Measure actual bytes, dtype and peak working set for the intended version.

A seemingly economical slab can become expensive on anisotropic data if the physical voxel spacing is small along the partitioned axis and therefore requires deep halos. Measure source chunk geometry, input read and decode, distance transform, clipping and crop, accepted output write and validation. Choose an appropriate memory cap before launching many concurrent tiles on one node. Record the actual core and expanded regions, process/rank placement, memory limit and scientific cap. Compare accepted core voxels per second and complete-generation time under fixed correctness requirements. A tile size that is fast because it silently reduces the cap or changes spacing has failed the test.

## Admission and rollback

Construct several tiny synthetic reference volumes with background at a tile face, corner, edge and true outer boundary, with one all-foreground tile and a complete no-background case. Include anisotropic spacing, different tilings, deep and shallow halos, and sites exactly at the cap. For multidimensional partitioning test diagonal neighbors crossing several artificial boundaries. Use independent Euclidean-distance arithmetic for the fixtures, and exact domain-specific checks or additional high-accuracy references on sanitized representative volumes. Verify disjoint core ownership, complete extent and expected physical metadata as well as the numeric field. Reject a mismatched spacing order, unsupported outside-domain padding, incomplete mask generation or undocumented change in radius. A comparison of only a histogram of distances can miss a localized but critical seam.

Perform the validation against immutable input generation IDs on approved scratch resources. Do not replace a source segmentation or previous accepted distance field in place. Keep the predecessor field and manifest until the restricted tiled result passes numeric, ownership and scientific observable checks. If a requirement changes to unrestricted distance, revert to a qualified global implementation or a separately validated distributed algorithm; a finite local halo does not generally suffice. If a safety limit prevents enough halo in memory for the declared radius, reduce the core size or change the deployment design, not the scientific radius merely to make the job fit.

## Related engineering guides

- [SciPy Gaussian filter halo slab qualification](/writing/scipy-gaussian-filter-halo-slab-qualification/) — derive a different halo from finite filter support.
- [SciPy connected-components slab stitching](/writing/scipy-connected-components-slab-stitching/) — global identity across tile boundaries.
- [SciPy periodic nearest-neighbor search qualification](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) — a distinct nearest-site boundary policy.
- [HPC Applications](/applications/) and [Reference Library](/library/).
