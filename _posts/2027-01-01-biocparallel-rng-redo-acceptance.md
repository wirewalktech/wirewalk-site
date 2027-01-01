---
layout: post
title: "Test BiocParallel RNG replay after a failed scientific task"
seo_title: "BiocParallel RNG replay and BPREDO acceptance test"
description: "Qualify per-element random streams, restart behavior, fixed task rosters and result identity for a BiocParallel 1.48.1 scientific pipeline."
summary: "An injected single-element failure separates deterministic replay from backend sizing and tests preservation of successful results."
date: "2027-01-01T16:39:08-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/biocparallel-rng-redo-acceptance/
tags: [Bioconductor, BiocParallel, R, RNG, Genomics, Reproducibility]
content_type: How-to
domain: HPC application performance
application: Bioconductor
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A permutation-test workflow running across thousands of samples must survive a failed task without changing the experiment. Retrying the same logical sample with a fresh random seed can produce numerically plausible but scientifically inconsistent output. Retrying all samples can also duplicate successful effects. These are recovery properties, not worker-throughput properties.

For BiocParallel 1.48.1, use the official [package release](https://bioconductor.org/packages/release/bioc/html/BiocParallel.html) and [Random Numbers vignette](https://bioconductor.org/packages/release/bioc/vignettes/BiocParallel/inst/doc/Random_Numbers.html) as the basis for this staging exercise. BiocParallel creates independent L'Ecuyer-CMRG substreams for elements of supported evaluations; reproducibility is conditional on how the parameter object is started and used. A global `set.seed()` call does not supply the BiocParallel cluster stream. Resetting RNG inside a worker could compromise stream independence.

The R procedure below is original and has not been executed in the local Wirewalk environment (Rscript is unavailable). A separate five-case restart admission model was actually executed locally in Python; it validates roster logic, not R's RNG implementation. No throughput or real scientific results are claimed.

## Build the scientific identity contract

Before using any scheduler or worker backend, freeze the full ordered roster of sample IDs, an input/manifest digest, the random seed and RNG use, package/library versions, the algorithm and its parameters. This roster must represent logical work, not an incidental worker rank, chunk number or current completion order. Establish a result key that includes the experiment identifier and sample ID. A changed roster or algorithm is a different experiment even if the total number of items is unchanged.

For a controlled qualification, use small synthetic input and no shared side effects. The task below creates a sign-permutation null statistic for a fixed five-element contrast with an ID-specific value. It repeats 32 draws. This is a toy stochastic kernel, not a prescription for statistical methodology or an adequate permutation count for real inference. Each returned record includes IDs, draw count and all integer-valued absolute scores. The naive count of how many null draws exceed an observed value cannot establish exact replay by itself; compare all draws in order.

## Native R procedure

Use a designated nonproduction allocation permitting two local worker processes, an approved R/Bioconductor 3.24 environment with BiocParallel 1.48.1, and the same environment throughout. Run from a private scratch directory. Verify local worker launch is permitted and avoid any fork backend for which installed packages or the site's policies are unsuitable. Do not install or upgrade the package as part of this test.

Save as `rng-redo.R`:

```r
library(BiocParallel)
stopifnot(packageVersion("BiocParallel") == "1.48.1")
roster <- 1:6
seed <- 314159L

compute <- function(i) {
    contrast <- c(-4L, 1L, 2L, 3L, i)
    scores <- replicate(32L, {
        signs <- sample(c(-1L, 1L), length(contrast), replace=TRUE)
        abs(sum(signs * contrast))
    })
    list(id=i, draws=length(scores), scores=scores)
}
fault <- function(i) {
    if (identical(i, 3L)) {
        sample(c(-1L, 1L), 5L, replace=TRUE)
        stop("controlled failure after consuming draws")
    }
    compute(i)
}
redo_only <- function(i) {
    if (!identical(i, 3L)) {
        stop("a retained success must not be recomputed")
    }
    compute(i)
}
check <- function(records) {
    stopifnot(length(records) == length(roster), all(bpok(records)))
    for (j in seq_along(roster)) {
        r <- records[[j]]
        stopifnot(identical(r$id, roster[[j]]),
                  r$draws == 32L, length(r$scores) == 32L,
                  all(is.finite(r$scores)),
                  all(r$scores >= 0),
                  all(r$scores <= 10L + r$id))
    }
}
same_results <- function(a, b) {
    check(a)
    check(b)
    stopifnot(all(vapply(seq_along(roster),
        function(j) identical(a[[j]], b[[j]]), logical(1))))
}

baseline <- bplapply(roster, compute,
                    BPPARAM=SerialParam(RNGseed=seed))
snow <- bplapply(roster, compute,
                 BPPARAM=SnowParam(workers=2, tasks=3, RNGseed=seed))
same_results(baseline, snow)

partial <- bptry(bplapply(
    roster, fault, BPPARAM=SerialParam(RNGseed=seed, stop.on.error=FALSE)
))
stopifnot(identical(which(!bpok(partial)), 3L))
for (j in which(bpok(partial))) {
    stopifnot(identical(partial[[j]], baseline[[j]]))
}
recovered <- bplapply(
    roster, redo_only, BPREDO=partial,
    BPPARAM=SerialParam(RNGseed=seed, stop.on.error=FALSE)
)
same_results(baseline, recovered)

check_active <- function() {
    param <- bpstart(SerialParam(RNGseed=seed))
    on.exit(bpstop(param), add=TRUE)
    a <- bplapply(roster, compute, BPPARAM=param)
    b <- bplapply(roster, compute, BPPARAM=param)
    same_results(baseline, a)
    check(b)
    stopifnot(!identical(a, b))
}
check_active()
cat("fixed roster, backend, retry and stream lifecycle gates passed\n")
sessionInfo()
```

```bash
Rscript --vanilla rng-redo.R
```

The test first changes backend and task grouping from sequential evaluation to two workers with three task groups; each record must retain its identity and exact sequence of scores. It then consumes random draws before failing item 3. Recovery deliberately defines every other item as an error if re-evaluated. A passing recovery therefore demonstrates that accepted elements were retained and the failed element begins with the correct initial stream position despite the failed attempt's consumption. The last gate shows why restarting a fresh parameter object differs from repeatedly calling into a persistent started parameter: the latter progresses the stream. The complete native test remains pending.

## Test the independent restart admission rule

The application's result collector also needs its own guard. It must reject duplicates, wrong IDs, missing tasks and a mismatched replay when compared to a deterministic reference. The following standalone artificial integers do not model BiocParallel streams; use the test to demonstrate the collector's intended invariants in an environment without R.


```python
# Independent roster/admission model; does not implement R's random streams.
roster = ("s1", "s2", "s3", "s4")
reference = {"s1": 71, "s2": 68, "s3": 74, "s4": 70}
retained = [("s1", 71), ("s3", 74), ("s4", 70)]

def admit(old, retry):
    rows = old + retry
    if len(rows) != len(roster) or {key for key, _ in rows} != set(roster):
        return False
    return dict(rows) == reference

cases = {
    "exact restart": ([("s2", 68)], True),
    "duplicate success": ([("s1", 71), ("s2", 68)], False),
    "missing task": ([], False),
    "different replay": ([("s2", 69)], False),
    "different roster": ([("s5", 68)], False),
}
for label, (retry, expected) in cases.items():
    actual = admit(retained, retry)
    assert actual == expected, label
    print(f"{label}: {'accept' if actual else 'reject'}")
```

Observed locally on January 1, 2027, using Python 3 with the artificial records:

```text
exact restart: accept
duplicate success: reject
missing task: reject
different replay: reject
different roster: reject
```

In a real experiment the deterministic reference may be larger or unavailable for every result. Preserve the complete ordered task keys and payload checksums independently of the control flow and compare a planned validation subset to a full reference run. Successful stochastic replay is not itself evidence of statistical validity. The real scientific pipeline must retain appropriate sample definitions and validate methodological assumptions.

## Failure, recovery and decision gates

This demonstration retries an in-process partial result with BPREDO. It does not establish that a serialized BPREDO object can be restored after an operating-system kill, an expired worker allocation or a package upgrade. In a separate isolated test, restart the entire experiment using the exact immutable manifest and documented supported checkpoint semantics; compare ordered successful outputs before promoting any durable recovery scheme. Never infer durability from the in-process test.

If running a later batch against a modified algorithm, dependency version or changed order, give it a new experiment identity and stage its results separately. If retry substitutes a nominally equivalent backend, compare against known results before admitting it. If output publication is separate from computation, store the result under a unique experiment/task identity with a controlled single publication step, rather than writing append-only scientific records directly from workers. Atomic file replacement or a transactional result store still needs duplicate and missing-key detection.

If any native gate fails, retain package, input and output manifests, stop publication, and restore the last validated pipeline/environment. Do not force a global random seed or reseed workers to obtain superficially identical aggregate p-values. Diagnose the first differing task and its stream lifecycle before reconsidering process count or task sizing.

## Related reading and primary references

- [Size BiocParallel workers for memory and throughput](/writing/bioconductor-biocparallel-worker-sizing/) complements the recovery test with backend resource sizing.
- [NumPy SeedSequence ensemble replay](/writing/numpy-seedsequence-hpc-ensemble-replay/) discusses a distinct Python random-stream interface.
- [HPC Applications](/applications/) contains other application qualification resources.
- [BiocParallel 1.48.1 package release](https://bioconductor.org/packages/release/bioc/html/BiocParallel.html) and [official random-number vignette](https://bioconductor.org/packages/release/bioc/vignettes/BiocParallel/inst/doc/Random_Numbers.html), especially sections 2.1, 2.3–2.5 and 3; release-path documents can change with the next Bioconductor release.
