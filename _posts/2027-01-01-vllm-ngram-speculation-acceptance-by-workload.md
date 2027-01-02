---
layout: post
title: "Qualify vLLM n-gram speculative decoding by workload and accepted progress"
seo_title: "vLLM N-Gram Speculation: Acceptance Rate, Correctness and Service Goodput"
description: "Compare speculative and plain generation with pinned model state, separate repetitive and novel prompts, and reconcile draft counters with verified request outcomes."
summary: "Find service classes that benefit from n-gram proposals without treating acceptance rate as throughput or silently changing output quality."
date: "2027-01-01T19:31:30-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/vllm-ngram-speculation-acceptance-by-workload/
tags: [AI Infrastructure, vLLM, Inference, Speculative Decoding, GPUs, Benchmarking]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, accelerators, benchmarking, reliability, economics]
---

Speculative decoding can propose several candidate tokens and let the target model assess them together instead of always generating one candidate at a time. The useful gain depends on which predictions the target accepts, the proposal and verification work, and other requests competing for accelerator resources. A repetitive document-revision workload and a novel scientific reasoning workload may have little in common. Buying capacity using a single aggregate acceptance rate can obscure that distinction.

This qualification targets **vLLM 0.10.2, V1, with prompt n-gram speculation**, as documented in the [versioned speculative decoding guide](https://docs.vllm.ai/en/v0.10.2/features/spec_decode.html). That guide documents n-gram proposal configuration separately from model-based methods, cautions that reductions in inter-token latency are not universal, and notes a pipeline-parallel incompatibility. It also describes theoretical and algorithmic losslessness subject to numerical constraints. Those are documentation claims, not an independent validation of a particular model or installation. This article does not use a separate draft model, model weights that need a remote download, or pipeline parallelism. No vLLM server, GPU or serving benchmark ran locally; a counter aggregation fixture was executed on a CPU.

## Define comparable coverage before turning speculation on

Freeze the target model and tokenizer by approved local artifact revision, vLLM build and engine, device topology, dtype, quantization, context budget, tensor parallelism, KV-cache settings, maximum generation, seed policy and stop rules. Check the installed version and its startup logs. The candidate may be incompatible with specific configurations; reject startup errors rather than changing a second tuning input until they disappear. Use a dedicated private test allocation. Avoid a concurrent copy of the same service on the test device, and use synthetic prompts and exact preapproved model artifacts.

Build two explicit prompt cohorts with comparable token-length and output-limit distributions. In the repetitive cohort, include an application-relevant prefix and repeated structured text that admits plausible n-gram reuse. In the novel cohort, use independently constructed text without intentional repeated spans. The intended distinction is proposal opportunity, not topic difficulty or tokenizer length. Measure actual proposal and acceptance counters rather than assuming the repetitive input necessarily yields longer accepted drafts. Include both short and long output requests, because early termination and max-output boundaries can change observed proposal sizes. Use the same prompts and ordering for baseline and each candidate, with repeated seeds where applicable.

The following documented Python recipe exercises a local model in fresh test processes, and uses the offline API exactly for the minimal greedy correctness smoke. It is not a latency benchmark and it does not establish the online engine's queue behavior.

```python
import json, os
from pathlib import Path
import vllm
from vllm import LLM, SamplingParams

assert vllm.__version__.split("+")[0] == "0.10.2"
model = os.environ["MODEL"]
assert Path(model).is_dir()  # approved, complete local model/tokenizer
mode = os.environ["MODE"]
assert mode in {"plain", "ngram"}
with open("prompts.json") as f:
    prompts = json.load(f)
assert isinstance(prompts,list) and prompts
assert all(isinstance(x,str) and x for x in prompts)
cfg = {}
if mode == "ngram":
    cfg["speculative_config"] = {
        "method": "ngram", "num_speculative_tokens": 5,
        "prompt_lookup_max": 4,
    }
llm = LLM(model=model,tokenizer=model,tensor_parallel_size=1,**cfg)
out = llm.generate(prompts, SamplingParams(
    temperature=0.0,max_tokens=64))
record = [{"prompt": x.prompt, "input_ids": list(x.prompt_token_ids),
           "output_ids": list(x.outputs[0].token_ids),
           "finish": x.outputs[0].finish_reason}
          for x in out]
assert len(record) == len(prompts)
assert [x["prompt"] for x in record] == prompts
with open(mode+".json","x") as f:
    json.dump(record,f)
```

Save as `spec_smoke.py`, create a bounded nonempty `prompts.json` list of synthetic strings in a private directory, and launch sequentially, not concurrently:

```bash
MODE=plain python spec_smoke.py
MODE=ngram python spec_smoke.py
python - <<'PY'
import json
a,b=[json.load(open(x+".json")) for x in ("plain","ngram")]
assert a==b, "investigate changed token IDs or finish reasons"
print("greedy records match")
PY
```

The environment variable MODEL points to the approved directory. Confirm that startup resolved the intended V1 engine and that no unapproved external artifacts were downloaded. If your pinned model requires a different tokenizer directory or distributed geometry, record that explicitly and adjust both configurations identically. The sample assumes supported small-model single-GPU geometry. Do not ignore failures to boot with the intended method.

The equality check is deliberately a strict greedy smoke for fixed inputs. Differences may be due to numeric sensitivity or backend changes and should be investigated before promotion, even if the algorithm is theoretically lossless. For stochastic sampling, a fixed seed alone is not a general guarantee of token-for-token equality across alternate execution schedules. Add a predeclared representative distribution or task-level quality evaluation, using the target model and the same sampling policy, with enough repeated samples and appropriate uncertainty. Check stop sequences, generated token counts, malformed outputs and request association. Do not compare speculative greedy generation with incumbent stochastic generation and attribute differences to speed.

## Audit acceptance counts correctly

The [0.10.2 V1 speculative metrics source](https://docs.vllm.ai/en/v0.10.2/api/vllm/v1/spec_decode/metrics.html) defines counters for number of drafts, draft tokens and accepted draft tokens. Its logging code computes token acceptance as accepted divided by drafted tokens; mean acceptance length conventionally includes one additional token per draft. The latter is a metric convention, not an exact count of independently verified client-visible tokens. End-of-sequence, stopping and canceled work mean the request ledger is still needed.

First confirm names in the installed server's metrics response and the active engine. In private staging only, a local service could expose the relevant Prometheus lines as follows, without making new inference requests:

```bash
curl --fail --silent --show-error http://127.0.0.1:8000/metrics |
  grep '^vllm:spec_decode_num_.*_total'
```

For the standard counter exposition, collect `vllm:spec_decode_num_drafts_total`, `vllm:spec_decode_num_draft_tokens_total` and `vllm:spec_decode_num_accepted_tokens_total`. The source initializes counters without the suffix; Prometheus counter exposition supplies it. Inspect actual labels and counters and capture matching before/after snapshots or reset-aware rates. Aggregate only the independent, comparable engines and intervals; never add repeated scrapes of the same cumulative value. Do not report per-cohort ratios from a mixed trace if there is no independent attribution. Instead run isolated cohort tests plus a mixed-load test. Zero drafted tokens yields an undefined acceptance ratio, not zero quality; report missing denominators or disabled metrics separately.

The executed CPU fixture below uses fictional deltas for two nonempty cohorts, not observed server counters. It demonstrates how a combined ratio differs from averaging percentages and detects impossible acceptance counts.

```python
from fractions import Fraction
# Fictional independent counter deltas: drafts, proposed, accepted.
cohorts = {"repetitive": (50,250,200), "novel": (100,100,10)}
def audit(rows):
    for n,d,a in rows:
        if not (0 < n and 0 < d and 0 <= a <= d):
            raise ValueError("invalid counter deltas")
    n,d,a = (sum(row[i] for row in rows) for i in range(3))
    return Fraction(a,d), 1+Fraction(a,n)
for name,row in cohorts.items():
    a,l=audit([row])
    print(f"{name}: accepted/drafted={float(a):.3f}; length={float(l):.3f}")
a,l=audit(list(cohorts.values()))
print(f"combined: accepted/drafted={float(a):.3f}; length={float(l):.3f}")
assert a==Fraction(3,5) and l==Fraction(12,5)
assert a != sum(audit([x])[0] for x in cohorts.values())/2
try: audit([(20,2,3)])
except ValueError as e: print("invalid:",e)
else: raise AssertionError("invalid accepted counter")
```

Executed locally January 1, 2027 (ET):

```console
$ python spec_account.py
repetitive: accepted/drafted=0.800; length=5.000
novel: accepted/drafted=0.100; length=1.100
combined: accepted/drafted=0.600; length=2.400
invalid: invalid counter deltas
```

Counter acceptance is useful for diagnosing why a candidate changed its decode work, but does not measure latency or energy. A candidate can accept most drafted tokens while an unrelated prefill class or queue becomes slower. The relationship can also reverse: additional target passes and scheduling cost can offset lower per-step decode count.

## Make the purchase or rollout gate about accepted requests

After the correctness smoke, vary only the candidate proposal parameters in separate private server deployments; use the release's resolved spec configuration and supported capabilities. Hold offered request traces identical at low and near-target concurrency, record client observed first-token and streaming pauses, end-to-end latency, completion/error/timeout rates and accepted useful output tokens. Capture queue depth, memory headroom, preemptions and request mix, not just generation rate. Count timed-out or truncated requests separately. Include a cold and steady-state comparison and alternate incumbent/candidate order to control for warmup. Where transport delivers multiple tokens in one chunk, report chunk pauses rather than inventing individual token timestamps.

A practical gate asks whether each agreed service class meets the same correctness, completion and latency budget at equal offered work and whether the deployment delivers a material validated goodput improvement within its memory and operational envelope. If only a class with trustworthy proposal opportunity benefits, narrow admission to that class, using a separately tested routing implementation and its own latency costs. If no useful class benefits, leave speculation disabled. Preserve the plain generation configuration and rollback by restoring it in a replacement test deployment and re-running the greedy smoke and representative trace. Do not turn a documented feature or a high speculative acceptance ratio into an accelerator savings claim without measured completed-work evidence.

Related methods: [vLLM chunked-prefill budgets](/writing/vllm-chunked-prefill-token-budget-qualification/), [inference goodput by service class](/writing/audit-inference-goodput-by-service-class/) and [inference latency histogram aggregation](/writing/inference-histogram-aggregation-acceptance/). These are separate layers: prefill admission, client-visible valid progress, and speculative decode work.
