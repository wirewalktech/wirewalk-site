---
layout: post
title: "WRF precipitation buckets: reconcile counters across output shards"
seo_title: "WRF Precipitation Accumulation: Bucket Counters and Restart Validation"
description: "Validate WRF 4.4 precipitation bucket counters, component sums, time ownership and restart continuity before parallel regional-model postprocessing."
summary: "An executed NumPy fixture proves that differencing only precipitation remainders can turn an accumulating rainfall field into a negative interval total."
date: "2027-01-02T03:31:25-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/wrf-precipitation-bucket-counter-reconciliation/
tags: [WRF, Weather Modeling, Precipitation, Restart, NetCDF, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: WRF
app_family: open-scientific-applications
reference_topics: [applications, storage, benchmarking, reliability, parallel-programming]
---

A multimonth regional weather simulation can generate many output files, often split across restart jobs and passed to an independent postprocessing cluster. For precipitation diagnostics, that is not simply a collection of independent time snapshots. An interval rainfall total derived from an accumulated diagnostic requires the cumulative values at both endpoints. When accumulation buckets are enabled, it additionally needs the counter state at both endpoints. A remainder can decrease when a bucket fills even though total rainfall has increased. Clamping a negative difference to zero conceals this error and biases later statistics.

The [WRF-ARW 4.4 User's Guide, Chapter 5](https://www2.mmm.ucar.edu/wrf/users/docs/user_guide_v4/v4.4/users_guide_chap5.html), section on bucket_mm and bucket_J, documents optional bucketed accumulation for long integrations where adding small increments to a large single-precision total loses accuracy. It specifies a counter and remainder pair for convective and nonconvective rainfall, with the original cumulative field reconstructed from the corresponding counter multiplied by bucket_mm, plus the remainder. The distinction here is between scientific rainfall diagnostics and NetCDF file or job success. The procedure qualifies the documented RAINC and RAINNC total under an explicitly positive bucket_mm and fixed model configuration, not every precipitation diagnostic from every WRF physics suite.

## Define the cumulative state and interval contract

For bucket size B millimeters, let C(t) = RAINC(t) + B × I_RAINC(t), and N(t) = RAINNC(t) + B × I_RAINNC(t). Compute each component independently, then obtain total precipitation for that definition as T(t) = C(t) + N(t). The interval accumulation at time j is T(t_j) − T(t_(j−1)). When a mean rate is required, divide that difference by the actual elapsed physical time, converting units explicitly. Never divide each interval by an assumed cadence without checking timestamps. A missed record can cover two intended intervals and should be flagged instead of represented as a single short-duration rate.

Promote counter values and remainder arithmetic before reconstruction; large accumulated totals can lose precision again if the postprocessor converts them to a narrow floating-point representation. For a long single interval, one can equivalently compute the difference as B × (counter_j − counter_(j−1)) plus the remainder difference, separately for both components. Validate the integer counter range, the precision of the stored remainders and the range in which the product can be represented accurately. Masked or fill values must stay invalid, not become enormous amounts or zeros. A counter and remainder must describe the same cell and valid time.

The source simulation may have additional precipitation or hydrometeor diagnostics with different semantics. Check the installed WRF configuration and registry/output metadata before extending the sum, and do not double count a component already included in another accumulation. For runs where buckets are disabled, use the verified cumulative semantics for that configuration; do not invent counters from negative differences. A change of bucket size or an explicitly reset simulation constitutes a change of accumulation epoch. Do not bridge an epoch boundary without authoritative state and a documented conversion.

## Run a small two-component arithmetic fixture

Save as wrf_buckets_fixture.py. Two synthetic cells and four valid times represent known cumulative histories. Both convective and nonconvective components use a bucket size of 100 millimeters for integer arithmetic in the fixture, and the first cell deliberately crosses both bucket boundaries between times zero and one. The two output shards share exactly one endpoint record. The reconstruction independently verifies the interval totals against known pre-encoding histories; the remainder-only control and dropped-counter control prove that each failure is detectable.

The following is actual NumPy 2.3.5 output from a bounded local test. The numbers are synthetic, not a model forecast, measured rainfall, or a WRF performance result.

```python
import numpy as np

# Two synthetic cells, exact integer millimetres in this oracle.
# Separate convective and nonconvective cumulative totals.
C = np.array([[95, 8], [102, 10], [109, 20], [111, 21]])
N = np.array([[98, 230], [105, 244], [131, 248], [135, 251]])
bucket = 100

def encode(total):
    return total % bucket, total // bucket

def decode(rem, counter):
    return rem.astype(np.int64) + bucket*counter.astype(np.int64)

records = list(zip(*encode(C), *encode(N)))
# Shards share identical endpoint time index 1.
shards = [[(0, records[0]), (1, records[1])],
          [(1, records[1]), (2, records[2]), (3, records[3])]]
seen = {}
for shard in shards:
    for t, (cr, ci, nr, ni) in shard:
        fields = np.stack((cr, ci, nr, ni))
        if t in seen:
            np.testing.assert_array_equal(fields, seen[t])
        seen[t] = fields
assert sorted(seen) == list(range(4))
cr, ci, nr, ni = np.stack([seen[t] for t in sorted(seen)], axis=1)
total = decode(cr,ci)+decode(nr,ni)
increments = np.diff(total, axis=0)
np.testing.assert_array_equal(increments, np.diff(C+N,axis=0))
naive = np.diff(cr+nr, axis=0)
assert (naive < 0).any()
broken = decode(cr,ci)+decode(nr,np.zeros_like(ni))
assert not np.array_equal(np.diff(broken,axis=0),increments)
print("NumPy", np.__version__)
print("naive remainder-only increments:", naive.tolist())
print("reconciled increments (mm):", increments.tolist())
print("period total (mm):", increments.sum(axis=0).tolist())
print("lost counter changes reconstructed increments:",
      not np.array_equal(np.diff(broken,axis=0),increments))
print("overlap, chronology, component totals: PASS")
```

```console
$ python wrf_buckets_fixture.py
NumPy 2.3.5
naive remainder-only increments: [[-186, 16], [33, 14], [6, 4]]
reconciled increments (mm): [[14, 16], [33, 14], [6, 4]]
period total (mm): [53, 34]
lost counter changes reconstructed increments: True
overlap, chronology, component totals: PASS
```

The remainder-only first interval gives a false negative of 186 mm for the first cell. The true increment in the fixture is positive 14 mm. An arbitrary clipping rule would report zero instead and permanently lose that precipitation. The exact equality checks apply to this integer fixture; operational WRF output can use finite-precision fractional remainders, and the comparison tolerance should reflect their representation and the downstream scientific requirement. The fixture does not model physics, WRF bucket-update implementation or actual restart file behavior.

## Qualify the native output and restart boundary

Begin with a short authorized precipitation-producing WRF 4.4 case in isolated scratch storage. Preserve the namelist, code build, restart files, enabled schemes, output configuration, domain geometry and input conditions. For a specific short test, choose a positive bucket value that the known case can cross without changing a physics or output setting between the paired runs. If the baseline does not exercise a counter increment, retain that result as a dry/low-precipitation control and add a separately qualified crossing case. Do not use an intentionally small experimental bucket value as a production recommendation. Compare a continuous run and a staged restart with the same positive bucket value and output variables at identical valid times. First establish that the successive snapshots belong to the same simulation epoch and domain.

Inspect an actual approved output and its variable declarations before writing a parser. These illustrative read-only inspection commands require the NetCDF command-line utility and a file copied to the test workspace; they were not run here and produce no assumed output.

```bash
ncdump -h wrfout_d01_control
ncdump -v Times wrfout_d01_control
```

Confirm the file contains RAINC, RAINNC, I_RAINC and I_RAINNC with the expected identities, data types and dimensions when the configured bucketed path requires them. Also check units, missing-value conventions, valid times and grid dimensions. Preserve each component's fields individually long enough to detect a changed or missing counter. Inspect the exact restart boundary in preceding and following records. If the required fields are absent or their interpretation is unclear, pause analysis and qualify the model output configuration rather than assuming a remainder equals cumulative rain. Do not modify the original NetCDF or restart files to retrofit a diagnostic.

A good controlled native comparison verifies both component histories, merged total and interval differences at representative dry and wet cells, on rollover boundaries and on the shared restart timestamp if present. Compare spatial rainfall patterns and area-weighted accumulation with the accepted uninterrupted run; compare component-level discrepancies before aggregating domains or regions. For parallel I/O or repartitioning experiments, retain the same grid, output variable semantics, run epoch and real valid-time identities. A file's filename, file creation time or apparent worker completion order is not a substitute for internal model chronology.

## Assign each interval to exactly one work item

Partition in valid-time intervals, not by arbitrary filename. One useful ownership rule is that each worker owns differences whose right endpoints occur in its half-open range of chronological records. The first worker can calculate only differences for which the prior endpoint is known. Every later worker reads one preceding record as context, and emits no duplicate owned interval for that context row. If file shards already provide a repeated timestamp at a restart boundary, compare the required raw diagnostic pairs and the domain/epoch identity before deduplication. A conflicting record is a data reconciliation issue, not permission to select the worker that wrote last.

A two-dimensional tiled postprocessor can calculate corresponding cells independently, but all fields at each time must use the same spatial cell identity and masking rules. Do not average per-worker regional statistics with equal weights if worker regions contain different numbers of valid cells or different cell areas. Validate the desired geographic area weighting separately. Check interval coverage, elapsed seconds, component monotonicity and the telescoping identity that the sum of valid consecutive differences equals final minus initial cumulative total over the same uninterrupted period. Monotonicity alone is insufficient; a lost rollover counter can produce a plausible positive amount at a different cell or time.

Measure accepted cell-time intervals per second, actual bytes read, peak worker memory and metadata overhead on the same input snapshot after serial and multiple-shard configurations agree. Choose chunk geometry that respects the actual variable storage layout to limit redundant reads. Include data staging and final verification in elapsed cost. Never count duplicate restart records as completed scientific work.

## Acceptance and rollback

Approve a processing configuration only when the field and epoch manifest is complete, the native rollover control passes, component and interval values agree with the independently accepted reference and all time ownership checks pass. Reject unexplained negative or discontinuous cumulative changes and missing counters rather than clipping, filling or heuristically resetting totals. Quarantine derived products and revert to the accepted serial diagnostic pipeline with original model files intact. For the associated state-validation procedure use the [WRF restart continuity guide](/writing/wrf-restart-checkpoint-continuity-validation/); for a different spatial ownership problem see [WRF staggered wind tile qualification](/writing/wrf-staggered-wind-tile-ownership-qualification/). Those checks complement rather than replace precipitation-counter reconciliation.
