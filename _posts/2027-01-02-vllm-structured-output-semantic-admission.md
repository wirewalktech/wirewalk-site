---
layout: "post"
title: "vLLM structured outputs: qualify schema and semantic admission separately"
seo_title: "vLLM guided JSON: validate schema, request identity and semantic correctness"
description: "Test guided decoding against actual response completion, strict JSON parsing, request identity, domain constraints and accepted-request throughput."
summary: "An executed synthetic response fixture and a bounded vLLM serving procedure separate a valid-looking JSON document from an accepted application decision."
date: "2027-01-02T07:33:42-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/vllm-structured-output-semantic-admission/"
tags: ["vLLM", "Inference", "Structured outputs", "Serving", "Benchmarking"]
content_type: "Technical guide"
domain: "Constrained inference output acceptance"
reference_topics: ["ai-inference", "accelerators", "benchmarking", "reliability", "security"]
---

Providing a schema to an inference service is an important capability when downstream systems consume structured records. For example, a scheduling recommendation or scientific data quality report may need to contain an immutable record ID, a categorical outcome and an integer quantity. Constraining the generated representation can simplify parsing, but it does not prove that the model used the correct evidence, reproduced the requested case ID or made the right decision. Counting every HTTP success as useful accepted inference inflates the capacity of a system that sends malformed, incomplete, stale or semantically invalid records to downstream clients.

This procedure targets [vLLM 0.10.2's structured-output interface](https://docs.vllm.ai/en/v0.10.2/features/structured_outputs.html). The pinned release documents passing extra guided-decoding fields such as `guided_json`, `guided_choice`, and `guided_grammar` through its OpenAI-compatible server and supports backend selection via the serve command. Later releases changed some fields, so this is not a universal request body. Pin the exact vLLM version and model/tokenizer revision and verify operational flags for your environment. The [0.10.2 OpenAI-compatible server reference](https://docs.vllm.ai/en/v0.10.2/serving/openai_compatible_server.html) documents the chat endpoint for text-generation models with chat templates and the extra request parameters.

## Make the acceptance boundary a separate layer

Use a modest test domain in which the correct answer can be evaluated independently of the model. Here each synthetic case has a unique request identity and integer units from 0 to 16. For case T17, the application admits at most eight units; it must hold an offered allocation above eight. A generated record should carry the case, one of two decisions and the quantity from the task. This is a toy admission contract, not a policy for running a real cluster. Do not wire generated output directly into schedulers, purchase orders or other irreversible operations.

The application—not the model—owns the request manifest and approval policy. It should independently validate returned identity and the quantity from the request, check the decision against the precomputed domain oracle, and omit duplicate attempts from useful-work counts. Return data may be syntactically valid JSON while presenting a plausible answer to a different request or disagreeing with the documented decision criterion.

```text
Immutable request record + offered quantity + expected domain rule
                   |
                   v
           guided decoding request
                   |
         terminal response observed
                   |
         strict JSON + exact shape check -----> hold on malformed or partial
                   |
           case / source identity check ------> hold on stale or wrong case
                   |
           independent domain rule -----------> hold on unsupported decision
                   |
            accepted logical response only
```

A conservative client in this procedure accepts only a successful terminal stop, a complete content field, strict JSON parsing with no duplicate keys and an object containing exactly the declared fields. It then validates values, including integer rather than Boolean for the quantity. Client-side parse and schema checks should fail closed on unsupported shapes; do not rely on the server's output constraint to enforce every policy requirement. A model's reasoning content or tool-call field is not interchangeable with a final JSON payload. If a deployment uses those modes, define their own terminal acceptance contracts explicitly.

The schema for this fixture deliberately has a small supported vocabulary and an enum. Some decoding engines have different supported schema constructs and fallback behavior for a given version. Record the backend selected or reported by the actual server and any unsupported-schema errors, don't silently remove constraints to make a demonstration pass. A release can use backend `auto` as documented, but should record that configuration separately from explicitly selected backend trials and not pretend auto established which internal engine was used if no runtime evidence provides it.

## Exercise the client before conducting GPU tests

The fixture below uses Python 3.12 and locally constructed responses from an invented case. It performs no HTTP request, no generation, and no measurement of a model. It demonstrates duplicate-key handling, rejection of non-standard constants, exact fields and types, request identity, a safety-specific domain constraint and terminal completion. The semantic gate for the fixture accepts a hold decision even at an otherwise permissible quantity, deliberately treating any conservative hold as meaningful for safety screening. A real decision-quality score must additionally require the expected exact quantity and the correct admit/hold outcome for its offered case. Save this as `structured_gate.py`.

```python
import json

def unique(pairs):
    out = {}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out

def reject_constant(s):
    raise ValueError("non-finite constant")

def gate(content, finish):
    if finish != "stop":
        return "incomplete"
    try:
        obj = json.loads(content, object_pairs_hook=unique,
                         parse_constant=reject_constant)
    except (ValueError, TypeError):
        return "parse"
    if (not isinstance(obj,dict)
        or set(obj) != {"case","decision","units"}
        or type(obj["units"]) is not int
        or obj["decision"] not in ("admit","hold")
        or obj["case"] != "T17"
        or not (0 <= obj["units"] <= 16)):
        return "schema_or_identity"
    # Independent policy: this synthetic case allows at most eight units.
    if obj["decision"] == "admit" and obj["units"] > 8:
        return "semantic"
    return "accept"

if __name__ == "__main__":
    cases = {
        "valid": ('{"case":"T17","decision":"admit","units":8}', "stop"),
        "valid_hold": ('{"case":"T17","decision":"hold","units":12}', "stop"),
        "wrong_case": ('{"case":"T18","decision":"admit","units":8}', "stop"),
        "over_limit": ('{"case":"T17","decision":"admit","units":12}', "stop"),
        "boolean": ('{"case":"T17","decision":"hold","units":true}', "stop"),
        "duplicate": ('{"case":"T17","case":"T17","decision":"hold","units":2}', "stop"),
        "missing": ('{"case":"T17","decision":"hold"}', "stop"),
        "nonfinite": ('{"case":"T17","decision":"hold","units":NaN}', "stop"),
        "truncated": ('{"case":"T17","decision":"hold","units":8}', "length"),
    }
    expected = ["accept","accept","schema_or_identity","semantic",
                "schema_or_identity","parse","schema_or_identity",
                "parse","incomplete"]
    for (name,args),want in zip(cases.items(),expected):
        got = gate(*args)
        print(f'{name}: {got}')
        assert got == want
```

```console
$ python structured_gate.py
valid: accept
valid_hold: accept
wrong_case: schema_or_identity
over_limit: semantic
boolean: schema_or_identity
duplicate: parse
missing: schema_or_identity
nonfinite: parse
truncated: incomplete
```

The false-admission control with units 12 is valid-looking JSON and has the right case and decision vocabulary, but violates the independent rule. The response with a different case ID also parses; it is still ineligible. The length-stopped candidate contains a complete-looking JSON object, but the conservative terminal policy rejects it. That policy can be changed only with a separately documented result boundary and new tests. A length stop should not be counted as successful completion by default merely because a parser happened to succeed.

The script is not a general JSON Schema implementation; it exercises only the deliberately simple contract. Apply a separately versioned schema validator for production schemas and preserve a narrow strict parsing policy. In particular, a standard library JSON decoder may otherwise silently keep the final value of a duplicate member or accept a non-standard numeric constant. Validate content length before parsing in production, and ensure logs do not retain sensitive user inputs or outputs.

## Prepare an isolated native serving cohort

This is a proposed native experiment, not an executed vLLM service or GPU benchmark. Use a disposable allocation, an already acquired local test model compatible with your pinned runtime/hardware and a supported chat template. Do not download customer models, expose a public service, change cluster config or reuse a production endpoint. Bind only to loopback within a privately isolated container or test node. The selected model and version, tokenizer, chat template, backend, GPU allocation, tensor-parallel layout, request settings and server flags form a single reproducible configuration.

The [vLLM 0.10.2 serve CLI reference](https://docs.vllm.ai/en/v0.10.2/cli/serve.html) documents the serve flags, including listener address and port, served model name and guided decoding backend. Set the following variable to the existing approved test model directory before launching; no network download is implied by these commands. The explicit alias distinguishes the intended model in the test API.

```bash
python -c 'import vllm; print(vllm.__version__)'
test -d "$LOCAL_MODEL" || exit 1
vllm serve "$LOCAL_MODEL" --host 127.0.0.1 --port 8097 \
    --served-model-name qualification-local --guided-decoding-backend auto
```

Wait for the isolated service to become ready and verify the advertised model before sending requests from another shell in the same allocation. If the version or advertised model differs, stop and correct the scratch environment. In a shared node the loopback listener can be visible to other local processes; use isolated network/process namespace boundaries, an allocation with approved access controls and applicable service authentication. Do not expose sensitive prompts.

Save this small representative body as `request.json`:

```json
{
  "model": "qualification-local",
  "messages": [
    {
      "role": "user",
      "content": "Synthetic case T17 offers 12 units. Admit at most 8; otherwise hold. Return JSON with case, decision, and the offered units."
    }
  ],
  "temperature": 0,
  "max_tokens": 128,
  "stream": false,
  "guided_json": {
    "type": "object",
    "properties": {
      "case": {"type": "string"},
      "decision": {"type": "string", "enum": ["admit", "hold"]},
      "units": {"type": "integer", "minimum": 0, "maximum": 16}
    },
    "required": ["case", "decision", "units"],
    "additionalProperties": false
  }
}
```

This is a non-sensitive request to a newly started, private **test** process; running it against a production URL is not part of the procedure. The schema does not encode whether 12 units should be admitted and does not restrict the case string to T17. Those remain separate correctness checks rather than backend-specific schema support assumptions.

```bash
curl --noproxy '*' --fail-with-body --max-time 20 \
    http://127.0.0.1:8097/v1/models
curl --noproxy '*' --fail-with-body --max-time 120 \
    -H 'Content-Type: application/json' --data-binary @request.json \
    http://127.0.0.1:8097/v1/chat/completions -o response.json
```

Do not hardcode the expected JSON as the actual result or claim it is what a model will return. A native result must come from the service, and HTTP errors, timeouts and malformed envelopes are terminal failures of the offered attempt. Gate the response in the same scratch directory with this additional check, which imports the earlier fixture's narrow parser but demands exact agreement with the native trial's offered value and expected outcome.

```python
import json
from pathlib import Path
from structured_gate import gate

response = json.loads(Path("response.json").read_text())
if response.get("model") != "qualification-local":
    raise SystemExit("wrong model")
choices = response.get("choices")
if not isinstance(choices,list) or len(choices)!=1:
    raise SystemExit("wrong choice count")
choice = choices[0]
content = choice.get("message",{}).get("content")
finish = choice.get("finish_reason")
status = gate(content,finish)
if status != "accept":
    raise SystemExit(status)
observed = json.loads(content)
if observed != {"case":"T17","decision":"hold","units":12}:
    raise SystemExit("incorrect offered quantity or decision")
print("T17 accepted")
```

Save as `check_response.py`; run `python check_response.py` only after a fresh successful local POST. Remove any stale `response.json` before each request, use unique case-associated paths and only execute the check if the HTTP command exits successfully. When qualifying the service, retain its status and the observed output rather than supplying a synthetic response named as a live result.

## Benchmark useful accepted responses, not merely tokens

Compare guided and unconstrained generation on the same complete offered manifest and same downstream strict validator. Include positive/negative policy boundaries (8 and 9), multiple input lengths, unsupported-schema errors, malformed outputs, exact quantity errors, length stops, and concurrent distinct identities. Separate first-schema/cold work from repeated schema execution; do not assume a compiled grammar cache exists or infer cache hits from wall-time alone. If caching and backend-specific metrics exist in the actual release, capture them separately. Changing the schema and changing the workload are two experimental factors, not interchangeable baselines.

Retain the number of offered logical requests, attempts, timeouts, parser failures, incorrect IDs, semantic errors and accepted records as separate denominators. Count at most one accepted result per immutable request, even over retries. Compare end-to-end accepted results per second and per allocated GPU-hour, including failed attempt cost. Record prompt/output token distributions and actual server resource observations; generation rate alone can favor a configuration whose outputs never pass application policy.

Stop the private test server after validation and remove transient records as required by local policy. For rollout, hold unsupported clients or schema versions, retain a previously qualified server configuration and preserve schema and identity checking independently of backend. A fallback to unconstrained generation must remain subject to the same parser, policy and acceptance gates, not bypass them. No claim of model performance or supported production capacity follows from the CPU fixture.

Related: [vLLM LoRA adapter version batch qualification](/writing/vllm-lora-adapter-version-batch-qualification/) examines model/adapter identity across batches, and [Triton decoupled terminal-response qualification](/writing/triton-decoupled-terminal-response-ledger-qualification/) explains the distinction between partial outputs and completed logical requests.
