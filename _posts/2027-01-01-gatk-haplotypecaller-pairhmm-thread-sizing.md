---
layout: post
title: 'GATK HaplotypeCaller: size PairHMM threads by accepted variant output'
seo_title: GATK HaplotypeCaller PairHMM Thread and CPU Sizing
description: Compare native PairHMM thread counts in GATK HaplotypeCaller with matched
  intervals, runtime, memory and normalized variant outputs.
summary: Treat native likelihood threads as only one stage of a complete genomics
  job.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gatk-haplotypecaller-pairhmm-thread-sizing/
tags:
- GATK
- Bioinformatics
- CPU
- AVX
- Benchmarking
content_type: How-to
domain: HPC application performance
application: GATK
app_family: scientific-computing
---

GATK HaplotypeCaller performs several stages around local assembly and genotype likelihood calculation. Increasing the native PairHMM thread count therefore does not turn every part of the program into scalable parallel work. Before requesting more cores for an alignment-to-variant workflow, compare useful accepted output under the real sample, interval and CPU architecture.

This procedure targets GATK 4.6.0.0 using the Broad Institute's [HaplotypeCaller reference](https://gatk.broadinstitute.org/hc/en-us/articles/27007962724507-HaplotypeCaller), which identifies the native PairHMM thread option, supported implementations and precision switch. The procedure has not been executed against a genomics dataset. Do not infer medical or clinical validity from the fixture.

## Protect the scientific and operational boundary

Use public benchmark data or a specifically approved nonconfidential sample. Retain the same reference FASTA, sequence dictionary and index, sorted indexed BAM, region list, read groups and configuration. If testing an institutional workload, store results in its approved restricted workspace; use no sample IDs or reads in public logs or reports.

Choose a representative interval with realistic coverage and complexity, rather than a tiny interval that mostly measures JVM startup. Confirm the intended output type: the following command uses ordinary VCF output, not gVCF reference-confidence mode. For gVCF production workflows, keep the output mode and downstream validation constant in a separate experiment. Establish program, JVM, CPU architecture and runtime library versions before the test.

## Change only the native thread count

Use a separate approved compute job with at least eight physical cores for each case. Keep Java heap limits constant and allow additional scheduler memory for native libraries and JVM overhead. The flags below assume paths in environment variables reference prevalidated inputs of one sample and the interval string or file accepted by the launcher. All variants write distinct outputs in an empty scratch directory.

```bash
set -e
gatk --version
for t in 1 2 4 8; do
  /usr/bin/time -v -o "pairhmm-$t.time" \
    gatk --java-options "-Xmx4g" HaplotypeCaller \
      -R "$REF" -I "$BAM" -L "$INTERVAL" \
      --native-pair-hmm-threads "$t" \
      -O "pairhmm-$t.vcf.gz" > "pairhmm-$t.log" 2>&1
done
```

The heap is a proposed staging limit for a suitable small interval, not a complete memory recommendation. Increase it only with evidence from the representative workload and reservation. Using a fixed higher CPU allocation across candidate runs isolates thread utilization; a follow-up trial with appropriately sized reservations measures real cost per accepted sample.

## Verify implementation and output

Retain native library messages showing which PairHMM implementation initialized. Compare elapsed time, peak process memory, CPU time, stage-level information where available and complete sample results. If the selected native implementation does not support the requested parallel path, a thread option alone cannot make it active. Do not change native precision, algorithm, interval or output format simultaneously with thread count.

Validate success status, output and index readability, headers and sample coverage. Compare normalized records at the same reference positions, with allele and genotype concordance and an agreed confidence tolerance. Byte identity may be affected by metadata or ordering; count-only agreement may conceal biologically relevant differences. Investigate every meaningful discrepant call against a trusted baseline. Do not use this test in place of a clinical validation protocol.

## Translate to scheduling

If total wall time stops decreasing with added PairHMM threads, look at CPU stage coverage and memory pressure before increasing the allocation. Compare completed independent samples per node-hour against a larger single-sample thread count. If later evaluating interval partitioning, apply the validated edge handling and gather workflow for that exact pipeline; the single-interval test does not establish scatter/gather correctness.

Retain the original validated launcher, reference manifest and output mode for rollback. See [thread oversubscription acceptance](/writing/openmp-thread-placement-oversubscription-acceptance/) and [memory-pressure triage](/writing/linux-cgroup-memory-pressure-triage/) for infrastructure checks. Promote a modified job profile only after both numerical and operational acceptance gates pass.
