---
layout: post
title: "Qualify vLLM chunked prefill with a token-budget sweep"
seo_title: "vLLM Chunked Prefill: Token Budget, TTFT and Inter-Token Latency"
description: "Design a vLLM V1 acceptance sweep that measures prompt processing and generation tails independently under a controlled mixed-length request trace."
summary: "A practical method for tuning the scheduler token budget without disguising prompt starvation behind better aggregate generation throughput."
date: "2027-01-01T16:39:08-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/vllm-chunked-prefill-token-budget-qualification/
tags: [AI Infrastructure, vLLM, Inference, GPUs, Scheduling, Benchmarking]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, accelerators, schedulers, benchmarking]
---

A long prompt and dozens of short decoding requests share the same accelerator, but they do not consume it in the same way. Prompt processing can exploit parallel computation across input tokens; decoding repeatedly adds new tokens while maintaining attention state. Enlarging a scheduler's token budget can help one workload class at the expense of the other. A procurement or deployment test should find the budget at which both classes meet their service contracts, not the configuration with the largest aggregate token counter.

This guide targets **vLLM 0.9.0, the V1 engine**, not an arbitrary later release or V0. The [versioned optimization guide](https://docs.vllm.ai/en/v0.9.0/configuration/optimization.html) describes the V1 chunked-prefill scheduling policy: decoding is prioritized, and other prompt work can be split into available token capacity. The same guide describes the direction of the usual time-to-first-token (TTFT) versus inter-token latency tradeoff as the budget changes. Neither direction is an unconditional performance guarantee. The fixture below was executed locally; no accelerator, vLLM server, or serving benchmark was run.

## Isolate the budget before testing the scheduler

Select a model whose tokenizer, model revision, precision, maximum context, and accelerator configuration are approved for the test. Pin the vLLM image or environment and confirm the active engine and chunked-prefill behavior in its startup records. A V0 fallback invalidates the intended comparison. Use a dedicated staging GPU allocation and synthetic prompts only; set a bounded request volume and a maximum run duration. Do not direct unfamiliar clients at a production endpoint.

Save the baseline server arguments and startup log. Inspect `vllm serve --help` in the installed 0.9.0 environment using its [engine arguments reference](https://docs.vllm.ai/en/v0.9.0/configuration/engine_args.html). Change only `--max-num-batched-tokens` between candidates. Keep `--max-num-seqs`, tensor-parallel configuration, GPU memory utilization, tokenizer, model length, and attention backend fixed. Check that every candidate passes startup validation; the server may impose geometry- and feature-dependent argument constraints.

For example, assuming the environment variable points to an approved model with sufficient context and staging hardware supports this configuration:

```bash
vllm serve "$MODEL" --host 127.0.0.1 --port 8000 \
  --max-model-len 8192 --max-num-seqs 32 \
  --max-num-batched-tokens 2048
```

Test 2048, 4096 and 8192 tokens as *candidate settings*, not recommended defaults. Restart the isolated server between candidates; do not launch additional copies on the same GPU. Record resolved model path and arguments and verify the server is accepting requests before warming up. If the option changes startup behavior or memory admission, treat that as a test result rather than silently adjusting other settings.

## Establish prompt classes and a reproducible driving load

Construct two populations with the actual pinned tokenizer: short prompts around 128–256 tokens with a moderate generation length; long prompts around 4096 tokens with the same requested generation length. Use non-repeated synthetic content when the goal is prefill cost, and record cache configuration and observed cache-hit behavior. Confirm measured token lengths include any request templates. Include a separate prefix-reuse experiment only after the uncached test is complete.

Generate a fixed list of request IDs, content or generator seeds, class labels, requested generation limits, and planned launch offsets. Keep the list and launch rate identical for each budget. Run both single-class sanity tests, then an interleaved trace under low, moderate and high offered load, with early stop rules for error or queue growth. Record actual launch and completion times; if the client serializes due to its own concurrency bound, the intended workload was not delivered.

The tagged [0.9.0 benchmark client](https://github.com/vllm-project/vllm/blob/v0.9.0/benchmarks/benchmark_serving.py) supports reproducible random workload probes. In a matching source checkout it can exercise the individual populations:

```bash
python benchmarks/benchmark_serving.py --backend vllm \
  --model "$MODEL" --dataset-name random \
  --random-input-len 128 --random-output-len 128 \
  --random-range-ratio 0 --num-prompts 100 --request-rate 2 \
  --seed 17 --ignore-eos --save-result --save-detailed
```

For the long single-class probe use the same parameters except `--random-input-len 4096`. Verify actual input/output token counts and whether the engine honors requested token limits. Preserve each run's result file under a separate directory. Those are separate probes, not proof of mixed-load performance. Use the fixed replay trace with a separately validated streaming client for the mixed case. Capture first-token time from the first emitted token event, excluding non-token metadata messages, and record successive token times where the client can observe them; transport chunks containing several tokens are not necessarily individual token timestamps.

## Predict token headroom without predicting latency

A budget like 2048 tokens is neither a GPU memory capacity value nor a number of requests. To learn the direction of the admission constraint, consider a deliberately simplified scheduler step with 400 decode tokens ready and a 4096-token new prompt. If each decode token consumes one unit and no other constraints intervene, prompt headroom is the residual.

The following executed Python fixture is a budget arithmetic check, not a simulation of vLLM or a statement that this particular step can occur with the preceding 32-sequence experiment. Other live sequences, memory availability, speculative decoding, and scheduling limits change real behavior.

```python
for budget in (2048, 4096, 8192):
    decode, prompt = 400, 4096
    admitted = min(prompt, max(0, budget - decode))
    remaining = prompt - admitted
    assert 0 <= admitted <= prompt
    assert decode + admitted <= budget
    print(f"budget={budget} prompt_now={admitted} remaining={remaining}")
```

```text
budget=2048 prompt_now=1648 remaining=2448
budget=4096 prompt_now=3696 remaining=400
budget=8192 prompt_now=4096 remaining=0
```

The larger budget can admit more prompt work under that model. Nothing here predicts elapsed milliseconds; measured kernels, KV-cache residency, device topology and work overlap are needed for that.

## Accept the configuration by class, not by average

For each combination of budget and offered load, retain successful and failed request counts, delivered input/output lengths, TTFT and end-to-end latency distributions by prompt class, and an inter-token latency distribution for streamed output. Include the number of requests with no first token and report right-censored or timed-out work separately. Read the [vLLM V1 metrics reference](https://docs.vllm.ai/en/v0.9.0/design/v1/metrics.html) for server-side instrumentation; collect queue and cache/preemption statistics available in the installed version. Compare compatible client distributions rather than averaging per-run percentiles.

Use a written contract agreed before the experiment. For example, require both classes to satisfy their chosen p95 TTFT and p95 inter-token latency limits, require the same completion rate and requested output-count policy, and reject persistent queue expansion during the steady interval. Sample completed outputs for valid response association, expected termination, and a fixed evaluation suite; performance tuning cannot trade away correctness.

If long-prompt TTFT improves but short-stream pauses worsen beyond the limit, the larger budget fails despite higher aggregate throughput. If smaller budgets show growing queues or frequent preemptions, inspect cache residency and admission before widening the budget further. Repeat the winning candidate and the incumbent in alternating order, with the same warmup and cooldown. Roll back by restoring the recorded incumbent argument, restarting only the staging service, and rerunning a smoke trace. Promote through the site's normal serving rollout controls only after the workload-specific result is reviewed.

Related Wirewalk methods: [inference goodput by service class](/writing/audit-inference-goodput-by-service-class/) for defining accepted progress, [histogram aggregation](/writing/inference-histogram-aggregation-acceptance/) for combining latency populations, and [scheduler tail gains](/writing/make-inference-schedulers-prove-their-tail-gains/) for the broader scheduler acceptance contract.

Related engineering method: [Qualify vLLM n-gram speculative decoding by workload and accepted progress](/writing/vllm-ngram-speculation-acceptance-by-workload/).
