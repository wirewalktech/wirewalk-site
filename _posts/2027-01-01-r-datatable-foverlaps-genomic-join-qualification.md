---
layout: post
title: "R data.table foverlaps: qualify genomic interval joins at scale"
seo_title: "R data.table foverlaps: Genomic Interval Join Correctness and Memory"
description: "Validate coordinate conventions, multi-hit joins, contig partitioning and peak memory before scaling genomic interval annotations on an HPC cluster."
summary: "Use an explicit interval-pair oracle to verify all hits and unmatched queries before choosing an annotation join layout."
date: '2027-01-01T10:26:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/r-datatable-foverlaps-genomic-join-qualification/
tags: [R, data.table, Genomics, Bioinformatics, HPC, Memory]
content_type: How-to
domain: HPC application performance
application: R
app_family: scientific-computing
---

Large genomic annotation joins combine two very different costs: finding overlapping coordinates and materializing the matching pairs. Thousands of reads or regions can overlap multiple genes, peaks or reference windows simultaneously. A computation can become much faster after changing the join's handling of multiple hits, but that is a change in scientific semantics, not necessarily an optimization. Partitioning annotation data by coordinate rather than by contig can also miss crossing intervals.

This procedure targets the `foverlaps` interface in the [data.table 1.18.6.1 CRAN reference manual](https://cran.r-project.org/web/packages/data.table/data.table.pdf), dated August 24, 2026. The [maintainer's development-version function reference](https://rdatatable.gitlab.io/data.table/reference/foverlaps.html) describes an overlap operation using a keyed reference table, the handling of multiple matches and the index-pair output mode. The release manual documents that nondefault gap and minimum-overlap options are not implemented. The fixture below retains default gap and overlap settings. It was reviewed against the published API; R is unavailable in the local execution environment, so the R fixture has **not been executed**, and no genomics timing is claimed.

## Fix coordinate and identity semantics first

Use one declared assembly, sequence-name mapping and coordinate convention across the query and annotation tables. The fixture uses one-based inclusive intervals: endpoints in contact overlap by one coordinate, and a start equal to end is a valid one-position interval. For a source using zero-based half-open coordinates, a nonempty interval with start 0 and end 10 becomes inclusive [1, 10]; a half-open interval with identical endpoints is empty and needs explicit handling before conversion. Do not compare integer coordinates from incompatible genome assemblies merely because chromosome labels coincide. If strand or assembly matters, normalize it and include it as an equality key.

Store a unique stable ID per input row before sorting or sharding. Declare whether duplicate source records are expected or should fail validation. Every matched query-feature pair is a result—not just each query's first match. Keep unmatched IDs explicit in any downstream accounting, even if the join itself drops them for an all-match pairs table.

## Test exact interval identities

Save as `interval_gate.R`. Run in a fresh, approved R environment with data.table 1.18.6.1; this script requires no private genomic data, network request or scheduler. It deliberately uses a boundary touch, a multiple hit, an unmatched query, two contigs and a one-position query. The independent predicate provides an exhaustive tiny oracle; do not use the quadratic oracle for production-size joins.

```r
library(data.table)
stopifnot(as.character(packageVersion("data.table")) == "1.18.6.1")
setDTthreads(1)
x <- data.table(
    q=c("q1","q2","q3","q4","q5"),
    chr=c("chr1","chr1","chr1","chr2","chr1"),
    start=c(5L,20L,25L,10L,17L),
    end=c(10L,23L,30L,20L,17L))
y <- data.table(
    g=c("g1","g2","g3"),
    chr=c("chr1","chr1","chr2"),
    start=c(10L,18L,11L), end=c(20L,24L,11L))

stopifnot(!anyDuplicated(x$q), !anyDuplicated(y$g),
          all(x$start <= x$end), all(y$start <= y$end))
setkey(y, chr, start, end)
p <- foverlaps(x,y,by.x=c("chr","start","end"),
               by.y=c("chr","start","end"),
               type="any",mult="all",nomatch=NULL,which=TRUE)
observed <- sort(paste(x$q[p[[1L]]],y$g[p[[2L]]],sep=":"))
oracle <- character()
for (i in seq_len(nrow(x))) {
    for (j in seq_len(nrow(y))) {
        if (x$chr[i] == y$chr[j] &&
            x$start[i] <= y$end[j] &&
            x$end[i] >= y$start[j]) {
            oracle <- c(oracle,paste(x$q[i],y$g[j],sep=":"))
        }
    }
}
stopifnot(identical(observed, sort(oracle)))
stopifnot(identical(observed,
    c("q1:g1","q2:g1","q2:g2","q4:g3","q5:g1")))
stopifnot(identical(setdiff(x$q,x$q[p[[1L]]]),"q3"))
cat("Interval identities, multiplicity, unmatched IDs: PASS\n")
print(sessionInfo())
```

```bash
Rscript interval_gate.R
```

The asserted five pairs and unmatched q3 follow from the artificial intervals. They are expected values, not an execution transcript. Index pairs refer to the row positions in the corresponding input tables at the time of the join; because `setkey` reorders the reference table, the fixture translates the pair indices to immutable feature IDs using the sorted reference. Do not join these index pairs to an independently reordered copy of the inputs.

## Bound memory and avoid shard seams

The reference manual explains that lookup construction depends on distinct endpoint values in the keyed reference. Separately, the number of matched pairs can be much larger than either input. Measure peak resident memory and pair count, including the output conversion and write; a successful lookup does not establish that a fully materialized expanded table fits.

On an approved staging node, group by contig and preserve the complete reference table for that contig. Split very large query tables into row batches rather than spatial windows where possible. An unequal contig size may justify different batch sizes. If spatial tiling is necessary, include all reference intervals that could overlap any query in each tile and keep each query assigned exactly once; test spanning intervals, seam contacts and duplicate pairs. Start with a conservative batch size and abort if memory headroom or scratch capacity falls below the declared safety budget.

Compare total valid pairs and distinct matched and unmatched queries against a controlled unpartitioned reference. Validate per-query multiplicity distribution, sorted ID-pair digests on reduced datasets, and known coordinate cases. Then use one independent process per disjoint query batch, explicitly controlling internal data.table threading with `setDTthreads` within each allocated CPU budget. The API's thread setting does not guarantee parallel speedup for the overlap operation itself.

Accept a layout only when complete hit identities, output row count, unmatched-query accounting and per-case downstream annotations agree. Measure end-to-end wall time, memory and scratch space separately, and report valid query throughput per allocated core-hour. Never trim the join to one hit to fit memory unless that is an explicit scientifically reviewed decision. Restore the previous validated coordinate manifest and batch layout if the candidate misses any intended match.

Related: [BiocParallel worker sizing](/writing/bioconductor-biocparallel-worker-sizing/), [GATK PairHMM thread sizing](/writing/gatk-haplotypecaller-pairhmm-thread-sizing/), [R library-thread controls](/writing/r-blas-thread-oversubscription/) and the [scientific computing application collection](/applications/scientific-computing/).
