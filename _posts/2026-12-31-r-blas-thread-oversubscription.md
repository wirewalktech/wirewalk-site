---
layout: post
title: "Control R BLAS threads and process concurrency in HPC jobs"
seo_title: "R OpenBLAS and MKL HPC Tuning: Avoid Thread Oversubscription"
description: "Size R worker processes and BLAS threads against a fixed scheduler allocation, inspect numerical-library provenance, and verify a reproducible linear-solve fixture."
summary: "Compare process-level and library-level R parallelism under the same CPU allocation and correctness gate."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/r-blas-thread-oversubscription/
tags: [R, HPC, OpenBLAS, MKL, CPU, Reproducibility]
content_type: How-to
domain: HPC application performance
application: R
app_family: scientific-computing
---

An R workflow that starts multiple R processes can also invoke multithreaded BLAS and LAPACK routines inside each process. If those workers all use the node's default native-library thread count, a job can run far more runnable threads than its CPU reservation. Additional threads consume CPU time and may increase memory bandwidth contention. First establish which numerical-library implementation is actually loaded, then compare process and library concurrency with a reproducible dataset.

This guide uses R 4.6.2 documentation, base R socket workers and an optional diagnostic from RhpcBLASctl 0.23-42. The procedure is documentation-reviewed. No R runtime was available in the authoring environment, so the timings and acceptance results must be produced in staging.

## 1. Inspect the job environment

Capture the release, platform and numerical libraries in the allocation. Use the same environment module or container image for all comparisons. On Linux, record the allowed CPU list and the scheduler's requested resources, as those may differ from the whole host topology. Do not change the site's R installation, BLAS symlinks or system configuration.

```bash
grep -E 'Cpus_allowed_list|Mems_allowed_list' /proc/self/status
Rscript --vanilla -e 'sessionInfo()'
Rscript --vanilla -e 'print(extSoftVersion()); print(La_library())'
```

The [R administration manual](https://cran.r-project.org/doc/manuals/r-release/R-admin.html) describes alternative BLAS builds. A module label or configured thread count does not establish which library executes the routines. The [OpenBLAS variable reference](https://www.openmathlib.org/OpenBLAS/docs/runtime_variables/) distinguishes pthread and OpenMP builds. Environment variables must be interpreted for that build. The OpenMP variable may also change another OpenMP-enabled R package.

For the experiment, use a single node and reserve at least five CPU cores for four computation threads plus a client. Real jobs may require additional overhead. Explicitly limit worker counts using the known allocation, rather than automatically choosing a count from the host's visible CPUs.

## 2. Build a known-answer linear-solve fixture

Save this as `r_blas_trial.R`. Every trial solves identical case matrices from per-case seeds. The right-hand side is constructed so the mathematical solution is the vector of ones. Stop on a failed case and record the worst numerical error and warmed batch time. Socket workers start independent R sessions and copy objects between sessions, a cost that should be included in cold workflow measurements.

```r
solve_case <- function(i) {
  set.seed(1000L + i)
  n <- 512L
  g <- matrix(rnorm(n*n), n)
  a <- crossprod(g) + diag(n)
  b <- rowSums(a)
  x <- solve(a, b)
  max(abs(x - 1))
}
run_trial <- function(workers) {
  stopifnot(length(workers) == 1L, workers >= 1L)
  cl <- parallel::makePSOCKcluster(workers)
  on.exit(parallel::stopCluster(cl))
  print(parallel::clusterEvalQ(cl, {
    list(library = La_library(),
         blas_threads = if (requireNamespace("RhpcBLASctl", quietly=TRUE))
           RhpcBLASctl::blas_get_num_procs() else NA_integer_,
         requested = Sys.getenv(c("OPENBLAS_NUM_THREADS",
                                  "OMP_NUM_THREADS",
                                  "MKL_NUM_THREADS")))
  }))
  elapsed <- numeric(3L)
  worst_error <- 0
  for (rep in seq_len(4L)) {
    t <- system.time(errors <- unlist(
      parallel::parLapply(cl, seq_len(12L), solve_case)
    ))[["elapsed"]]
    stopifnot(all(is.finite(errors)), max(errors) < 1e-8)
    worst_error <- max(worst_error, errors)
    if (rep > 1L) elapsed[rep-1L] <- t
  }
  cat("workers=", workers, " median_seconds=", median(elapsed),
      " max_error=", worst_error, "\n", sep="")
}
run_trial(as.integer(commandArgs(TRUE)[1]))
```

The following settings are for isolated process-scoped comparisons. They divide the same four-core compute budget in different ways.

```bash
env OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 Rscript --vanilla r_blas_trial.R 1
env OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 Rscript --vanilla r_blas_trial.R 2
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 Rscript --vanilla r_blas_trial.R 4
```

If a linked runtime does not honor these limits, consult that runtime's configuration. The optional [RhpcBLASctl reference](https://cran.r-project.org/web/packages/RhpcBLASctl/refman/RhpcBLASctl.html) documents BLAS thread inspection and limitations. Confirm worker settings and observe CPU usage during the actual numerical phase. The reported library-level thread capacity may differ from the number of threads active for a specific matrix size.

## 3. Interpret the experiment

The acceptance threshold belongs to the generated, well-behaved test. Real data may involve ill-conditioned models or iterative fits. Retest with residuals and domain-specific tolerances before adopting a tuning change. Keep the R version, package versions, random streams, input data and solver path constant.

Separate cold worker startup, package loading, data distribution and warmed kernel time. For process-level concurrency, measure aggregate job memory because additional workers frequently require copies of large objects. On memory-intensive analyses, compare one worker per NUMA domain with additional smaller workers using the same allocation.

Retain the least costly resource geometry that meets the scientific result gate and turnaround requirement. Use core-seconds per accepted case and memory high-water marks to detect expensive speedups. Roll back by dropping the job-specific environment assignments and restoring the previous validated worker count. Keep the old and new terminal records with version and input provenance.


## Primary references

- [R administration manual](https://cran.r-project.org/doc/manuals/r-release/R-admin.html)
- [OpenBLAS runtime variables](https://www.openmathlib.org/OpenBLAS/docs/runtime_variables/)
- [RhpcBLASctl reference](https://cran.r-project.org/web/packages/RhpcBLASctl/refman/RhpcBLASctl.html)
