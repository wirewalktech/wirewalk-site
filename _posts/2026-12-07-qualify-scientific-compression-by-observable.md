---
layout: post
title: "Qualify scientific compression by observable"
seo_title: "Scientific Storage: Qualify Lossy Compression by Observable"
description: "Wirewalk Analysis proposes a reproducible acceptance test for error-bounded scientific data compression, with observable tolerances and end-to-end I/O."
summary: "Measure whether the compressed output preserves the conclusions researchers need, then count the usable capacity savings."
date: "2026-12-07T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/qualify-scientific-compression-by-observable/
tags: [HPC, Storage, Benchmarking]
---

**Opinion.** An error bound belongs in the configuration for a scientific compressor. The acceptance criterion belongs in the downstream science. Storage teams should count compressed capacity only for the workflows and observables they have qualified.

## Why one tolerance can hide the wrong error

A [December preprint on cosmological particle snapshots](https://arxiv.org/abs/2612.06704), covered in [Research Frontiers](/signal/2026-12-07/#research-frontiers-apz-compresses-cosmology-snapshots-while-preserving-tested-observables), reports that its APZ compressor improves compression ratios over tested alternatives. The authors measured the codec on an AMD EPYC system and integrated it into a HyperMillennium workflow on Sugon 8000. In their power-spectrum comparison, a relative error bound of 0.001 preserved the broad behavior at low wavenumbers while suppressing power at high wavenumbers. The same decoded data can serve one analysis and distort the signal another needs.

## Put the science checks in the storage test

Have each workflow owner name the output quantities that must survive. For a particle simulation, that may include selected power-spectrum bins and halo counts above specific mass thresholds. Set tolerances on those quantities and test held-out snapshots across output times and resolutions. Compare with an untouched reference and include rare populations or boundary cases that aggregate tests can miss. Archive the code, parameters and estimates so users can retest when the analysis changes.

Run the full path at expected concurrency, including encode, write, read, decode and analysis. Record bytes written, CPU-hours, metadata activity, and p95 time to produce the final scientific output. Check whether readers pay more than writers save. If the compressed copy is read repeatedly, include the repeated decode cost. Keep a lossless reference for calibration, and give restart data its own validation path.

## Procurement should count qualified bytes

A fleet-wide compression ratio makes capacity planning look simple. Use a measured ratio for each qualified data class and leave headroom for runs that stay lossless or require tighter tolerances. Preserve the version and error policy in the dataset metadata. Requalify when the solver, precision, downstream analysis or storage path changes. That makes the capacity estimate traceable to an actual scientific workload.
