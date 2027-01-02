---
layout: post
title: "Qualify Triton response-cache identity before measuring inference gains"
seo_title: "Triton Response Cache: Request Identity, Correctness and Hit Metrics"
description: "Test Triton response-cache eligibility, model-version identity, hidden dependencies, cached-result correctness and hit-versus-miss latency."
summary: "An independent cache-key model rejects hidden-state assumptions, and a bounded test model separates duplicate requests, version changes and valid response throughput."
date: "2027-01-01T23:31:36-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/triton-response-cache-request-identity-qualification/
tags: [Triton, Inference, Caching, Model Serving, Benchmarking, Reliability]
content_type: Technical guide
domain: AI infrastructure
reference_topics: [ai-inference, accelerators, software-environments, benchmarking, reliability]
---

Serving systems can improve latency by returning an already computed inference result for a duplicate request. The performance result is only useful if the cached result remains valid for the complete request contract. A model with hidden mutable state, dynamic access privileges or external data dependencies may produce a different correct result for the same input tensor. Reusing results in that case can silently invalidate an otherwise impressive latency number. Treat response caching as a semantic optimization, not just a deployment switch or an interchangeable name for prefix caching in an autoregressive language model.

The pinned sources are the [Triton Inference Server 2.58.0 response cache guide](https://docs.nvidia.com/deeplearning/triton-inference-server/archives/triton-inference-server-2580/user-guide/docs/user_guide/response_cache.html), [model configuration reference](https://docs.nvidia.com/deeplearning/triton-inference-server/archives/triton-inference-server-2580/user-guide/docs/user_guide/model_configuration.html), [metrics guide](https://docs.nvidia.com/deeplearning/triton-inference-server/archives/triton-inference-server-2580/user-guide/docs/user_guide/metrics.html) and the [Python backend r25.08 documentation](https://github.com/triton-inference-server/python_backend/blob/r25.08/README.md). This article uses an independent CPU request-identity model that was executed locally. The server-side CPU staging procedure is proposed and has not been run; no production traffic or GPU inference throughput has been measured.

## Establish whether complete request identity is stable

The archived cache documentation describes inference request identity in terms of model name, version and input tensors, including their names, shape, type and data. Triton looks up a 64-bit request hash; cache hits reuse the prior output rather than execute the model. The documentation acknowledges the theoretical possibility of a collision returning an incorrect result. That possibility matters for applications with exact correctness or isolation requirements. Do not claim a cryptographically strong identity check or mathematically guaranteed no collisions from this behavior, and do not rely on a response cache as a security boundary.

The documentation also limits eligibility: input and output tensors must reside in CPU memory for caching; the default and dynamic batcher paths are supported, while the sequence batcher and decoupled model responses are not supported in this archive. Only successful responses can be cached. An ensemble's composing models must support caching for the top-level ensemble to be eligible, although enabling intermediate model caches and ensemble caches are separate choices. An ensemble hit skips execution of its composing models. Verify the complete configuration rather than reading one cache setting.

The application's contract should specify more than the library's documented key. Hidden values such as a request parameter not encoded into an input tensor, a lookup table changed during serving, policy or authorization state, clock-dependent logic, randomized computation and side effects can defeat request equivalence. Do not assume any of these is included in the documented identity. If a caller requires fresh stochastic outputs, for example, a cache hit may be the exact opposite of the service contract. If access control or private context is not captured by the cache eligibility boundary, leave caching disabled rather than testing with real private inputs. Cache configuration is not authorization.

Model aliases and version rollouts deserve separate treatment. An explicit artifact version and unchanging dependencies are a stronger unit for qualification than a model name with an unspecified evolving deployment tag. A model version number is part of cache lookup identity, but it is not by itself proof of immutable weights or external artifacts. When changing deployment artifacts, use an immutable new version and clean cache epoch rather than replacing weights under an old identity and assuming cached results are fresh. Qualify which requests can see which version at the actual endpoint. This is a controlled serving procedure, not a claim that every cache implementation survives or flushes on a particular server lifecycle.

## Expose hidden-state differences using a local control

Save the following independent model as `cache_contract.py`. It uses an exact tuple of the represented model identity and input metadata, without implementing or simulating Triton's hash. A hidden scale is deliberately excluded from the tuple because that is the decision being tested.

```python
from dataclasses import dataclass
@dataclass(frozen=True)
class Request:
    model: str
    version: int
    name: str
    dims: tuple
    dtype: str
    payload: bytes
    hidden_scale: int

def declared_key(q):
    return q.model, q.version, q.name, q.dims, q.dtype, q.payload

def reference(q):
    return sum(q.payload) * q.hidden_scale

cache = {}
def memo(q):
    k = declared_key(q)
    hit = k in cache
    if not hit:
        cache[k] = reference(q)
    return hit, cache[k]

a = Request("unit", 1, "x", (2,), "UINT8", b"\x02\x03", 1)
b = Request("unit", 2, "x", (2,), "UINT8", b"\x02\x03", 1)
c = Request("unit", 1, "x", (2,), "UINT8", b"\x02\x03", 2)
for q in [a,a,b,c]:
    hit, actual = memo(q)
    expected = reference(q)
    print(f"v{q.version} scale={q.hidden_scale} hit={hit} output={actual} expected={expected} valid={actual == expected}")
assert memo(c)[1] != reference(c)
```

Executed locally January 1, 2027 (ET):

```console
$ python cache_contract.py
v1 scale=1 hit=False output=5 expected=5 valid=True
v1 scale=1 hit=True output=5 expected=5 valid=True
v2 scale=1 hit=False output=5 expected=5 valid=True
v1 scale=2 hit=True output=5 expected=10 valid=False
```

The duplicate request with the same version and hidden state returns the same correct value. A separately versioned request has a separate entry. For the final request, the represented key is identical to the first entry but the independently calculated reference has changed because hidden scale is different. The model demonstrates an invalid assumption, not an observed Triton bug. If that hidden scale is semantically necessary, a candidate design must incorporate it into a stable, validated input identity or reject caching for that model. Never keep it outside the key simply to obtain more hits.

## Use an isolated CPU-only known-answer model

Use a private staging host or test allocation with the vetted Triton 2.58.0 binary, matching Python backend and its included NumPy runtime. Record package/container digest, server/backend version, CPU allocation and available RAM. No external network access or real user requests are needed. Use a private test repository and listen only on loopback; reserve distinct unoccupied ports. Do not start or modify production endpoints, or change deployment policy for other users.

This repository deliberately has two immutable model versions with different known-answer outputs. Use the pinned Python backend's `TritonPythonModel`, `execute`, input lookup, output tensor and `InferenceResponse` interfaces. Model version one sums two INT32 values; model version two adds a constant of ten. Neither holds state, and the small test inputs and outputs remain CPU-resident. The config enables caching per model and exposes all versions. Save two backend files under one private repository:

```bash
repo=$(mktemp -d)
mkdir -p "$repo"/cache_gate/{1,2}
cat >"$repo/cache_gate/config.pbtxt" <<'PB'
name: "cache_gate"
backend: "python"
max_batch_size: 0
version_policy { all {} }
input [{ name: "X" data_type: TYPE_INT32 dims: [2] }]
output [{ name: "Y" data_type: TYPE_INT32 dims: [1] }]
instance_group [{ kind: KIND_CPU count: 1 }]
response_cache { enable: true }
PB
cat > "$repo/cache_gate/1/model.py" <<'PY'
import numpy as np
import triton_python_backend_utils as pb_utils
class TritonPythonModel:
    def execute(self, requests):
        out = []
        for request in requests:
            x = pb_utils.get_input_tensor_by_name(request, "X").as_numpy()
            y = np.array([int(x[0]) + int(x[1])], dtype=np.int32)
            out.append(pb_utils.InferenceResponse(
                output_tensors=[pb_utils.Tensor("Y", y)]))
        return out
PY
sed 's/int(x\[0\]) + int(x\[1\])/int(x[0]) + int(x[1]) + 10/' \
    "$repo/cache_gate/1/model.py" >"$repo/cache_gate/2/model.py"
grep -n 'y = ' "$repo/cache_gate/"{1,2}/model.py
```

In a private terminal with access to the test environment, check `tritonserver --version` and `tritonserver --help` for these pinned release options and launch with local response cache enabled. The local-cache size is a pilot budget, not a recommended production cache sizing rule.

```bash
tritonserver --model-repository="$repo" \
  --http-address=127.0.0.1 --http-port=18000 \
  --allow-grpc=false --metrics-address=127.0.0.1 --metrics-port=18002 \
  --cache-config=local,size=1048576
```

Run the client from another terminal in the same test namespace. Verify readiness first and save a metrics snapshot. The only mutations are inference requests to the newly created local test model; there is no production service submission. The client uses explicit version URLs. For every call validate model version and returned data rather than relying on HTTP success. Save as `cache_client.py`.

```python
import json
from urllib.request import Request, urlopen
BASE="http://127.0.0.1:18000"
with urlopen(BASE+"/v2/health/ready", timeout=5) as resp:
    assert resp.status == 200
def infer(version, values, expected):
    body={"inputs":[{"name":"X","shape":[2],"datatype":"INT32",
                     "data":values}],"outputs":[{"name":"Y"}]}
    req=Request(f"{BASE}/v2/models/cache_gate/versions/{version}/infer",
                data=json.dumps(body).encode(),
                headers={"Content-Type":"application/json"},
                method="POST")
    with urlopen(req,timeout=10) as response:
        result=json.load(response)
    assert result["model_version"] == str(version)
    output=result["outputs"][0]
    assert output["name"]=="Y" and output["datatype"]=="INT32"
    assert output["shape"]==[1] and output["data"]==[expected]
    print(version,values,expected)
for item in ((1,[2,3],5),(1,[2,3],5),(2,[2,3],15),
             (2,[2,3],15),(1,[7,2],9)):
    infer(*item)
```

```bash
curl -fsS http://127.0.0.1:18002/metrics > before.prom
python cache_client.py
curl -fsS http://127.0.0.1:18002/metrics > after.prom
grep -E '^nv_cache_num_(hits|misses)_per_model\{|^nv_inference_exec_count\{' \
     before.prom after.prom | grep 'cache_gate'
```

The expected numerical values are five, five, fifteen, fifteen and nine. For a fresh local cache with no other requests, if all are eligible and the small cache retains the entries, the planned outcome is three misses and two hits. Verify actual deltas from the snapshots by model/version labels as exported by the installed server, treating series that appear after the first request carefully; do not manufacture this result if the server differs. If the outputs are correct but hits are absent, check eligibility, server and model settings, actual memory type and version policy. If outputs are incorrect, stop immediately. To establish the cache-disabled baseline, shut down the test server, use `response_cache { enable: false }` in the private model config, omit the cache flag at startup, and repeat the complete client and readbacks. Never repurpose or modify a running production model repository.

## Compare compute work and valid responses separately

The pinned metrics guide identifies `nv_cache_num_hits_per_model`, `nv_cache_num_misses_per_model` and hit/miss durations. On cache hits backend compute input, compute and output metrics are not recorded for that response. On misses lookup plus insertion overhead is included in cache miss duration and backend execution still occurs. Report completed validated requests per second, client latency percentiles for hits and misses separately where the harness can classify them, and hit ratio as observed eligible hit counts divided by eligible hit-plus-miss counts for the same interval. Report backend execution count and GPU occupancy as separate quantities rather than using fewer executions as proof of model acceleration.

Benchmark a deliberately cold cache, a warm duplicate-heavy phase, and an independently constructed mostly unique phase with identical model/version identities. The documentation notes that cache overhead can worsen performance for cheap or mainly unique workloads. Evaluate the actual production duplicate pattern using authorized aggregate statistics, not replayed private requests. Record configured bytes, actual process memory and any cache initialization/pressure errors; cache capacity competes with request staging and worker RAM. A different backend or GPU-resident I/O path may no longer be eligible, so rerun the gate after such changes. For any test involving multiple users or authorization policy, use a synthetic isolation test designed separately and require explicit security review.

Require identical results for known-answer version and shape controls, valid output retrieval under the deployed request contract, a demonstrated eligible hit ratio and improved measured latency or useful throughput under the approved workload before recommending caching. If correctness or freshness is uncertain, revert to the disabled-cache deployment through the normal controlled rollout and rebuild a clean test cache before trying again. Release the private staging process, delete only the directory created for this test after the server exits, and archive non-sensitive version and metrics evidence. The correct answer returned at the correct time is the resource that matters, not the largest cache hit count.

## Related engineering guides

- [Triton model version rollout acceptance](/writing/triton-model-version-rollout-acceptance/)
- [Triton dynamic batching shape contract](/writing/triton-dynamic-batching-shape-contract/)
- [vLLM prefix-cache residency acceptance](/writing/vllm-prefix-cache-residency-acceptance/)
