---
layout: post
title: "Audit inference goodput by service class"
seo_title: "LLM Inference Goodput Benchmark: TTFT, TPOT and Service-Class SLOs"
description: "A capacity acceptance method for GPU inference clusters using a fixed offered-arrival trace, client-visible latency gates and a downloadable offline goodput auditor."
summary: "Compare inference configurations against the same offered load, including rejected, dropped and late requests, before declaring a capacity gain."
date: "2026-12-26T08:02:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/audit-inference-goodput-by-service-class/
tags: [AI Infrastructure, GPU, Inference, vLLM, Benchmarking, Scheduling]
content_type: Technical guide
domain: AI serving and accelerators
---

The benchmark that completes more requests is not necessarily the system that serves more users. A GPU inference cluster can improve its reported throughput by admitting fewer interactive requests or queueing them outside the server's measurement window. A single aggregate latency percentile or accepted-request rate can conceal a service class that has lost capacity.

This procedure complements [workflow-level inference benchmarks](/writing/benchmark-the-workflow-before-picking-an-inference-engine/) and [scheduler canary acceptance](/writing/make-inference-schedulers-prove-their-tail-gains/). It introduces a request-level accounting contract and a runnable offline checker. It does not benchmark an actual inference engine or prescribe limits for an unmeasured cluster.

## 1. Establish the offered cohort and observation horizon

Generate the arrival schedule **before** starting either candidate. Give each logical request an opaque ID, a service class, and a planned arrival timestamp relative to the test start. Freeze the workload manifest (model revision, prompt/output constraints, tokenizer, sampling parameters, numerical precision, cache state, quality rubric, replica count, accelerator placement, request rate and seeds). Ensure candidate runs have matched intended inputs and deadlines. The offered schedule is independent of the result export: otherwise a request never sent by the client can disappear from both the numerator and denominator.

Use a dedicated staging endpoint, test identity, isolated GPU allocation, fixed request budget and time limit. Do not run load tests on production queues without authorization. For capacity acceptance, choose an open-loop arrival schedule with a bounded outstanding-work limit; if the generator cannot keep its planned rate, retain client wait and unsent-request outcomes rather than silently reducing offered demand. Observe the generator's CPU/network usage to distinguish a load generator bottleneck from an engine bottleneck.

Define one common observation horizon, including the drain allowance, not each candidate's individual completion time. It must cover the last planned arrival plus that request's declared end-to-end deadline. A request unfinished at cutoff remains a failure even if it eventually completes. Separately report operational throughput during sustained load if useful; do not compare that with the whole-campaign rate here. Repeat independently launched campaigns at matched arrival rates and class mixes, plus separate burst, cold-cache and warm-cache scenarios. Do not pool the scenarios to hide a failing one.

## 2. Keep the client and engine clocks separate

The [vLLM 0.35.0 benchmarking guide](https://docs.vllm.ai/en/v0.35.0/benchmarking/cli/#understanding-the-latency-metrics) describes client-observed TTFT from submission to first streamed output and TPOT as post-first-token elapsed time divided by the number of remaining output tokens. It distinguishes TPOT from individual streamed-output gaps: chunk buffering and speculative decoding can deliver several tokens at once. Older or later engine versions may export different timing fields. The [OSDI 2024 DistServe paper](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) motivates measuring serving capacity under both first-token and per-token latency targets, rather than raw token rate.

For this acceptance screen, define three explicit times using one monotonic client clock. The collector must map the first **visible generated output**, not a handshake, empty chunk or role marker, and record successful final response completion.

| Interval | Screen definition | Interpretation |
| --- | --- | --- |
| Arrival to send | Actual first submission minus planned arrival | Client-side scheduling/admission delay; a diagnostic, not a separate gate here. |
| Arrival to first output | First visible generated output minus planned arrival | First-output gate; explicitly includes any delay before submission. |
| First output to completion | (Completion minus first output) / (generated output tokens − 1) | Average client-observed post-first-output time per remaining token, including final response overhead. |
| Arrival to completion | Final successful completion minus planned arrival | Whole-request deadline gate; includes launch, waiting, decoding and completion. |

For a valid one-token response, there is no subsequent-token interval; apply the first-output, total-deadline and quality gates and mark the decode test not applicable. Never accept an empty response using that exception. This method is a client acceptance contract, not an exact renaming of all vendor metrics. The average post-first-output time is **not** a bound on the longest inter-chunk gap. For interactive streaming, use the raw client timestamps and a separate per-request maximum-gap or gap-percentile test when long stalls matter. Capture both stream chunk and model-token counts; do not assume one chunk equals one token.

A staging vLLM deployment can use the [version-specific bench serve arguments](https://docs.vllm.ai/en/v0.35.0/cli/bench/serve/), which include `--save-result`, `--save-detailed` and `--goodput`; the last defines latency targets in milliseconds. The project also documents version- and backend-dependent server-side per-request metrics for queue timing. Verify the installed CLI's help and the actual output schema. Preserve the detailed output and errors with the run manifest. Sensitive prompts and completions must stay in approved restricted storage. The downloadable checker below expects a **normalized** pair of CSVs, not native vLLM JSON; there is no automatic conversion from a particular engine. The vLLM server and client were not run while preparing this article.

## 3. Preserve every offered request

Define a class-specific first-output limit, average post-first-output limit, end-to-end deadline and minimum accepted percentage. For each logical request, count it as accepted only when a valid whole response passes its predeclared quality test and all relevant timing gates. Every rejected, timed-out, unfinished or dropped request is nonaccepted; a partial response is not success. Retry attempts are not extra offered requests; account for a successful retry from the original planned arrival and the earliest submission. Do not accept a duplicated or partially delivered stream as successful unless the user-visible stream semantics and content pass the independent correctness contract.

Goodput here is accepted logical requests divided by the common observation seconds. The class acceptance fraction is accepted class requests divided by **all** offered requests in that class. Unlike a percentile calculated only over successful exports, both denominators retain requests that never finished. Report raw token throughput separately with its accounting policy; an engine may generate tokens that never become an accepted response.

Download the [Python 3 auditor](/assets/lab-tools/inference-offer-audit.py), the independent [offered trace](/assets/lab-tools/inference-offered-trace.csv) and the [result fixture](/assets/lab-tools/inference-results-fixture.csv). These files are deliberately constructed synthetic records. They were processed in the editorial workspace on December 26, 2026; no model or accelerator was used. The small numbers below demonstrate accounting behavior, not production load or recommended service limits.

```console
$ python3 inference-offer-audit.py inference-offered-trace.csv inference-results-fixture.csv --observe-ms 2400 --slo interactive=120,50,600,80 --slo batch=350,80,1500,66
observation_ms=2400 offered_per_config=8
balanced: accepted=6/8 goodput_rps=2.500 PASS
  batch: 2/3 target=66% PASS
  interactive: 4/5 target=80% PASS
  failed_gate_counts=quality:1,rejected:1
batch-optimized: accepted=6/8 goodput_rps=2.500 FAIL
  batch: 3/3 target=66% PASS
  interactive: 3/5 target=80% FAIL
  failed_gate_counts=first:2
qualified_rank=balanced
SCREEN PASS
```

Both configurations accepted six of eight offered requests over 2.4 seconds. The batch-optimized candidate accepted more batch requests but missed the minimum interactive fraction. One of those misses came from delaying submission, even though the interval from submission to first output would have passed the first-output limit. An aggregate ranking alone would give the two candidates equal credit. The fixture's class targets are for demonstrating behavior only.

## 4. Normalize and validate evidence before promotion

The trace CSV header is `request_id,class,arrival_ms`. The result CSV header is `configuration,request_id,status,send_ms,first_output_ms,done_ms,output_tokens,quality_pass`. Times are nonnegative integer milliseconds relative to a common monotonic start in each campaign. Each configuration must include exactly one row per trace ID. Match all class definitions with one `--slo CLASS=FIRST,DECODE,E2EL,PCT` argument per class. The maximum valid horizon is less than 10^15 ms; times should be recorded at a resolution sufficient for the service target. Smaller-than-millisecond workloads require an adapted data contract, not rounding up precision.

Use status `ok` only for a complete valid protocol response; all timings and positive generated-token count must be present. Quality is `true` or `false` based on separately evaluated content or task acceptance. A protocol-success response can still fail quality. Terminal `error`, `timeout` or `rejected` rows need first submission and finish times, and quality false. A request never sent is `dropped`, with all timing and token fields blank and quality false. An attempted request unfinished at cutoff has first submission, no finish, and quality false; optional partial output timing/count may be retained. Unsent requests cannot be promoted to success by omitting them. If timing cannot be established, hold the comparison rather than invent timestamps.

The checker rejects missing or duplicate requests, unexpected IDs, impossible time order, unobserved deadlines and incomplete successful measurements. Exit 0 means at least one candidate passes all class gates, 1 means none, and 2 means invalid input or unreadable files. Among qualified candidates, accepted count determines rank (the observation horizon is common); ties are ordered by name, not claimed as a measurable advantage. Gate-failure counts can overlap when one response misses more than one gate. They are not a count of distinct failed requests. The script does not prove a collector is accurate, the workload is representative, the quality evaluator is valid or a sample size supports statistical significance. Independently check raw trace completeness, token counts, cache condition and timestamp mapping.

## 5. Make it a capacity and rollback decision

Run the screen at increasing, predeclared offered rates using a fixed resource boundary and compare only matched campaigns. For a procurement decision, retain accepted work per allocated accelerator-hour, total IT energy, service class proportions, aggregate error and tail-latency distributions, and cost. The best single rate in a small campaign does not establish sustainable saturation capacity. Require class gates in every required repetition and use independent confidence analysis when ranking close candidates. Re-test after changes to the model, engine, scheduler, parallelism, placement or cache policy. Include the [power-envelope acceptance guide](/writing/compare-gpu-configurations-under-a-power-budget/) if the proposed capacity increase changes the rack power contract.

Keep the incumbent serving configuration and tested routing policy available. If a staging candidate fails a class gate, stop promotion, inspect client waits and server metrics together, and isolate scheduling, cache pressure, replica utilization or fabric transfer effects in the next controlled run. An authorized operator should restore the approved staging settings after the experiment. No production configuration change is required by the offline audit.

**Evidence boundary:** vLLM documentation and the DistServe conference publication establish metric definitions and motivation. The local checker and fixtures establish only the reproducibility of this accounting method. The selection and capacity decisions still depend on authorized accelerator-cluster measurement.

Related engineering method: [Qualify PyTorch attention backends with rectangular causal masks](/writing/pytorch-sdpa-rectangular-mask-backend-qualification/).
