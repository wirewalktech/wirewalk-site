---
layout: post
title: 'BLASTP: compare query and database threading on a fixed protein search'
seo_title: BLAST+ BLASTP Threading Mode and HPC Search Benchmark
description: Evaluate BLAST+ 2.15+ threading choice against fixed protein queries
  and database, preserving results, output semantics and CPU costs.
summary: Time fixed BLASTP searches using automatic and forced diagnostic threading
  policies, with semantic result comparisons.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/blastp-threading-mode-query-database-hpc/
tags:
- BLAST+
- Bioinformatics
- CPU
- Storage
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NCBI BLAST+
app_family: scientific-computing
---

A bioinformatics allocation may spend resources in the wrong granularity if a sequence search starts dozens of processes or threads without considering database reuse, query batches and filesystem access. BLAST+ offers different internal threading modes, and the selected mode affects which work threads perform. Do not turn this mechanism into a universal thread-count prescription.

The NCBI [Threading By Query guide](https://www.ncbi.nlm.nih.gov/books/NBK571452/) and [BLAST+ release notes](https://ncbi.nlm.nih.gov/sites/books/NBK131777/?report=reader) document automatic threading selection introduced in BLAST+ 2.15.0. The manual describes eligible programs and the roles of query size, database size and chosen search task. Use the exact installed help before forcing a diagnostic mode; leave the automatic mode as the production starting point. No native BLAST search has been run for this article.

## Pin the search and database

Select a public or approved research protein FASTA file with unique query identifiers and a local, versioned protein database. Record the database release, constituent file manifest, query checksum, program version, task, scoring matrix, filters, e-value threshold, and all hit limits. The same database content must be available to every run; a similarly named database on another path is not proof of equivalence.

Use scratch outputs separate from the input database and reserve the correct CPU resources. If a database is staged on a parallel filesystem, node-local scratch or cache, label that explicitly. Do not fetch a large remote database repeatedly or flush shared page caches to manufacture a timing condition.

## Compare internal mode at fixed CPU count

The command matrix is for a BLASTP release exposing the documented `-mt_mode` option. A value of 0 delegates selection to BLAST, 1 requests query grouping and 2 requests database-oriented threading. Forced variants are diagnostic tests on a supported search, not suggested replacement defaults. These commands assume `QUERY` and `DB` point to the prepared read-only query file and local database prefix.

```bash
set -e
blastp -version
blastp -help | grep -A 5 -- 'mt_mode'
for mode in 0 1 2; do
  /usr/bin/time -v -o "mode-$mode.time" \
    blastp -task blastp -query "$QUERY" -db "$DB" \
      -num_threads 8 -mt_mode "$mode" \
      -outfmt '6 qseqid sseqid qstart qend sstart send evalue bitscore' \
      -out "mode-$mode.tsv"
done
```

Use eight allocated physical cores, a distinct output directory for each repetition, and the same application and database version. Retain stdout/stderr and exit status for every trial. The tabular fields expose query and subject IDs, aligned coordinates and scores, enabling comparison beyond the number of rows.

## Validate scientific equivalence

Compare complete row multisets from the fixed format, not a sort-free byte hash: parallel ordering can differ even when the hit set is equivalent. For example, in a private staging directory, `LC_ALL=C sort mode-0.tsv > mode-0.sorted.tsv` and repeat for each candidate; then use `cmp` on the sorted files. Check all output IDs and expected coverage, including queries with no hits, under the chosen output contract. If equivalent-score ties occur at an output limit, investigate the chosen hit-limit semantics before claiming a discrepancy is harmless. Preserve the full records that support the decision.

Repeat with matched query files and comparable database access states, alternating run order. Record wall time and peak RSS, input bytes and accepted queries per allocated core-hour. A process with many threads and more memory may be quicker per search but reduce throughput in a shared node. After the fixed-thread policy trial, compare one eight-thread search with independent smaller searches over disjoint query groups only when database and query semantics remain unchanged.

## Decide which job profile to retain

If the automatic mode is already competitive, retain it. If a forced mode appears consistently better on a representative input class, document the relevant BLAST version, task, database and query-size envelope, and retest after updates. Do not publish isolated throughput as a forecast for other databases. Use [blocked-pair benchmark methods](/writing/test-hpc-benchmarks-with-blocked-pairs/) to control temporal variation, and [node-local scratch staging](/writing/slurm-node-local-scratch-staging-result-publication/) for a separate data-path test.
