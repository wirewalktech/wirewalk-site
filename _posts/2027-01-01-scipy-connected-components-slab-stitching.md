---
layout: post
title: "SciPy connected components: qualify labels across volume slabs"
seo_title: "SciPy Connected Components: Distributed Label Stitching Tests"
description: "Verify global connected-component partitions, diagonal seam adjacency and nonoverlapping voxel ownership before scaling microscopy or scientific image segmentation."
summary: "Reconcile slab-local feature IDs into global connected components using an explicit seam adjacency graph, then validate equivalence instead of numeric label IDs."
date: "2027-01-01T19:31:30-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-connected-components-slab-stitching/
tags: [SciPy, Scientific Imaging, Python, Domain Decomposition, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A scientific segmentation pipeline may transform a three-dimensional binary volume into a list of connected regions, then derive pore volumes, cell counts, connected flow paths or particle morphology. A large volume can exhaust memory, making slab-local labels attractive. But a region touching two blocks is still one physical region. Adding the number of regions reported by each worker silently splits structures, and assigning global IDs by concatenating local label arrays cannot resolve the topology.

The first acceptance target is the connected-component partition itself: every pair of foreground voxels that should be connected belongs to the same component, and disconnected voxels remain distinct. The numeric label IDs have no physical significance. The local oracle uses [SciPy 1.17.0 ndimage.label](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) with an explicit [binary connectivity structure](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.generate_binary_structure.html). The small executed fixture below uses a two-dimensional binary array to expose face and diagonal boundary errors; the deployment procedure extends the idea to 3-D volumes.

## Define foreground, adjacency and boundary ownership

Freeze the segmentation threshold, invalid-voxel policy and connectivity before performance comparisons. SciPy treats nonzero input as foreground, so a nonbinary labeled field, an unmasked invalid value or a numerical noise artifact can become foreground unintentionally. Convert explicitly to a Boolean mask from a documented physical rule.

SciPy's default two-dimensional label connectivity includes axial neighbors, not all diagonals. An explicit rank-two connectivity-two structure includes diagonals too. In three dimensions a connectivity choice distinguishes face-only neighborhoods from those that also include edge or corner neighbors. Which is appropriate depends on the scientific measurement. For a thin fluid path, corner contact may or may not count as physical connectivity. This is a science decision, not a parallelism knob.

Divide the domain into disjoint owned slabs along one axis. Each worker labels its owned slab and provides a local component count. Give each nonzero local label a globally unique temporary identity, for example using an offset from a prefix sum of the local counts. Background stays zero. A compact tuple of shard and local label can be used instead where a single integer namespace would overflow.

Scan each neighboring pair of slab faces. Where the connectivity structure permits adjacent foreground voxels across the seam, create an undirected edge between their temporary component IDs. The global connected components of this graph are the merged physical regions; use disjoint-set union or another exact graph-component algorithm. With diagonal adjacency, a same-column check misses permitted cross-seam diagonal neighbors. For multidimensional block cuts, multiple edge/corner neighbors may be in separately owned blocks, requiring additional block-pair checks. A periodic physical boundary must connect the first and last slabs, as appropriate; the local fixture uses nonperiodic boundaries.

## Validate the full partition, not just the count

Save `scipy_component_seams.py` in a private directory with NumPy and SciPy. The mask includes a vertical region traversing multiple seams, a diagonal-only contact at one seam, another contact at a different seam, and an isolated region. The negative control intentionally ignores diagonal seam adjacency while the local labeling uses diagonal connectivity.

The script compares complete sets of foreground pixel indices per component against the full-array reference. This avoids comparing arbitrary numeric label IDs. It also checks that the assembled foreground support is exactly the input mask; missing or doubled voxels are disallowed.

```python
import numpy as np, scipy
from scipy.ndimage import label, generate_binary_structure

a=np.zeros((12,12),dtype=bool)
a[1:11,1]=True
a[3,5]=a[4,6]=True  # diagonal across first seam
a[7,8]=a[8,8]=True  # face across second seam
a[10,10]=True
block=4
s=generate_binary_structure(2,2)
ref,nref=label(a,s)
local=np.zeros(a.shape,dtype=np.int64)
nlocal=0
for lo in range(0,a.shape[0],block):
    l,n=label(a[lo:lo+block],s)
    local[lo:lo+block]=np.where(l>0,l+nlocal,0)
    nlocal+=n
def stitch(diagonal):
    parent=list(range(nlocal+1))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for row in range(block,a.shape[0],block):
        for col in range(a.shape[1]):
            u=int(local[row-1,col])
            if not u: continue
            for delta in ((-1,0,1) if diagonal else (0,)):
                j=col+delta
                if 0<=j<a.shape[1]:
                    v=int(local[row,j])
                    if v:
                        p,q=root(u),root(v)
                        parent[max(p,q)]=min(p,q)
    roots=np.array([root(i) for i in range(nlocal+1)])
    return roots[local]
good,bad=stitch(True),stitch(False)
def partition(l):
    return {frozenset(np.flatnonzero(l.ravel()==v)) for v in np.unique(l) if v}
pg,pb,pr=map(partition,(good,bad,ref))
print(f"NumPy {np.__version__}; SciPy {scipy.__version__}")
print(f"foreground={a.sum()} local_components={nlocal} full={nref}")
print(f"stitched={len(pg)} axial-only={len(pb)} matching_partition={pg==pr}")
print(f"component sizes={sorted(map(len,pg))}")
assert pg==pr and pb!=pr and len(pb)>nref
assert np.array_equal(good>0,a)
```

Executed locally January 1, 2027 (ET):

```console
$ python scipy_component_seams.py
NumPy 2.3.5; SciPy 1.17.0
foreground=15 local_components=8 full=4
stitched=4 axial-only=5 matching_partition=True
component sizes=[1, 2, 2, 10]
```

The deliberately flawed stitching produces an extra component. A different bug could split one component and merge another, preserving the total count while corrupting both physical objects. Count and volume distribution therefore complement but do not replace partition equivalence.

## Construct a scalable validation ledger

Start with a fixed, representative subvolume whose label partition fits in memory. Include manually constructed empty, single-component, checkerboard-like, and seam-sensitive cases. For a real segmented input, preserve the reference mask and its coordinate origin, shape, voxel spacing, axis order and physical connectivity. Freeze the mask before benchmarking so any contrast adjustment or thresholding does not change the problem.

Run a single process reference, then reproduce its partition with several different slab cuts. Include a short final slab, a one-voxel-wide separator, and a component that touches multiple seams. If using distributed ghost borders, verify each voxel has one owned copy and do not accumulate halo voxels into component volume. Labels assigned within different ghost slabs can disagree; only the owner and cross-owner graph determine the final partition.

In a candidate workflow, write per-shard counts and bounding boxes, edge records for adjacent shard IDs, and total foreground count. Validate each edge points to an existing nonzero label owned by one of the two expected shards. Deduplicate graph edges before communication if that saves memory without suppressing a distinct connection. Use a global transitive closure: a region extending through three or more slabs may connect endpoints even when those slabs are not neighbors. Do not remap a label independently at each seam without propagating the equivalence.

After merging, relabel owned voxels or aggregate per-local-component statistics by their final roots. Volume is the owned voxel count times the physical voxel measure for a uniform grid; nonuniform or weighted volume requires its corresponding physical weights. Bounding boxes, centroid coordinates and moment sums can be combined with appropriate sufficient statistics. Surface-area and interface measurements may need separate boundary accounting; they are not generally additive over local components.

For larger cases where explicit sets of voxel indices are expensive, compare the two partitions via a contingency mapping at every voxel: each reference component must map to exactly one candidate component and vice versa. Check background equality first and track cardinalities independently. Preserve a known-answer small case even when the representative production partition cannot be calculated on one worker. Cases without a feasible independent full-volume oracle should be labeled accordingly rather than called exhaustive verification.

## Budget topology reconciliation alongside local labeling

Let a slab have shape B by X by Y. A Boolean mask and an int64 label array require approximately BXY and 8BXY bytes of payload respectively. This arithmetic omits allocator overhead, labeler workspace, input copies, seam buffers and result data. Two opposing seam faces contain 2XY label entries before compression. For a fragmented input, many temporary labels and a large equivalence graph can dominate the coordinator's memory, even if each worker's local mask fits.

Measure phase times separately for reads, local labeling, seam exchange, global graph solve, statistic merge and final output writes. Include the coordinator peak memory, local rank peaks, communicated records, graph node/edge counts and slowest worker time. Sparse foreground may produce little seam traffic; dense diagonal connectivity may change graph shape. Compare both cases alongside representative science, and retain the same connectivity rather than weakening adjacency to reduce graph size.

Admit a configuration only after it matches the exact fixture partitions, the representative baseline where feasible, expected unique ownership and scientific component statistics. Distinguish a missing shard from an empty shard in the result ledger. If a candidate fails or is interrupted, retain its private diagnostics and regenerate from the accepted original mask and prior layout. Do not publish a provisional segmented volume as complete.

## Related engineering guides

- [SciPy Gaussian filter slab halos](/writing/scipy-gaussian-filter-halo-slab-qualification/) discusses a finite-neighborhood operation whose halo semantics differ from global graph closure.
- [SciPy periodic spatial-neighbor qualification](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) addresses domain-boundary geometry.
- [h5py chunk-window alignment and cache](/writing/h5py-chunk-window-amplification-cache-qualification/) covers data-access sizing for slab-oriented workloads.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize additional scientific computing methods.

Related engineering method: [SciPy sparse shortest paths: preserve zero edges, direction and vertex identity](/writing/scipy-sparse-shortest-path-edge-qualification/).
