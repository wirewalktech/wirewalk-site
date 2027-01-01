---
layout: post
title: "Accept offline model snapshots by content, not a warm cache"
seo_title: "Hugging Face Hub Offline Model Snapshot Acceptance and SHA-256 Manifests"
description: "Qualify a pinned Hugging Face model snapshot for disconnected GPU inference using a complete file manifest, corruption tests and revision-isolated rollout."
summary: "Make model artifacts a reproducible release dependency instead of relying on whatever a worker happens to have cached."
date: "2027-01-01T18:32:45-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/offline-model-snapshot-release-contract/
tags: [AI Infrastructure, Hugging Face, Inference, Deployment, Model Artifacts, Storage]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, software-environments, provisioning, reliability, storage]
---

A model identifier is not a deployable artifact. A GPU worker can see a populated cache and still lack the vocabulary files, sharded weight index, adapter, or configuration expected by the server. Conversely, a worker that resolves a moving branch on startup may successfully load a different model from its peer. In disconnected deployments the failure can appear only after a costly GPU allocation or an outage has already begun.

This procedure separates acquisition from loading and targets the documented interfaces of **huggingface_hub 2.1.1**. The [versioned download reference](https://huggingface.co/docs/huggingface_hub/v2.1.1/package_reference/file_download) accepts a Git revision in the snapshot download API, including a commit identifier, and permits offline-local access. The [versioned environment reference](https://huggingface.co/docs/huggingface_hub/v2.1.1/package_reference/environment_variables) defines the Hub's offline mode. The [2.1.1 release record](https://pypi.org/project/huggingface-hub/2.1.1/) supplies a non-yanked reference version for this procedure, not a recommendation to downgrade a newer supported stack. These are Hub-library behaviors, not a guarantee that every inference framework works with a particular model or that an arbitrary dependency cannot reach the network.

## Define the release boundary

Select an approved model and exact full commit identifier separately from the server image. Record the repository, commit, model and tokenizer configuration, framework version, image digest, adapter identity and code or custom-kernel dependencies where applicable. Confirm licensing and redistribution permissions before sealing or replicating gated weights. Do not embed a Hub token in a model directory, image, logs or public manifest. Treat loading a model as code execution when the loader allows remote custom code; require reviewed code and a separately approved policy rather than enabling it to repair a missing-file failure.

The following proposed acquisition step is for a controlled network-enabled artifact preparation environment with an approved repository and revision supplied through variables. Use a reviewed repository that uses SHA-1 Git commit IDs (40 hex digits); other repository identity formats are outside this probe. Verify `huggingface_hub`'s installed version and its compatibility with the intended serving stack before using this pinned release. Do not install it on a running worker or alter the site's shared cache.

```bash
python -c 'import huggingface_hub; print(huggingface_hub.__version__)'
# STAGING is a new, empty, private acquisition directory.
python - <<'PY'
import os
import re
from huggingface_hub import snapshot_download
from pathlib import Path
import huggingface_hub
assert huggingface_hub.__version__ == "2.1.1"
commit = os.environ["MODEL_COMMIT"]
assert re.fullmatch(r"[0-9a-f]{40}", commit)  # SHA-1 Git repository scope
staging = Path(os.environ["STAGING"])
assert staging.is_dir() and not staging.is_symlink() and not any(staging.iterdir())
path = snapshot_download(repo_id=os.environ["MODEL_REPO"],
                         revision=commit,
                         local_dir=staging)
print(path)
PY
```

A commit pin is not proof that the staged files match the original publisher; authenticate the source and acquisition process. This mode stores download metadata under the target directory; do not publish that cache metadata as if it were model content. Copy the explicitly approved model files into a separate sealed generation tree, dereference only trusted acquisition links, and reject links and special files in the finished tree. Do not reuse a directory containing a different revision. If filtering downloads, derive the complete allowlist from the reviewed model configuration and loader requirements; a glob for weights alone is usually insufficient. Compare the staged file list with the approved upstream tree and any separately pinned dependencies.

Generate a manifest outside the tree containing each relative pathname, byte length and streamed SHA-256 content digest. Protect the manifest's integrity through the same signed or access-controlled release process as the version identifier. Hashing a corrupt acquisition and comparing it with itself proves no publisher authenticity. Record how the original was obtained and authenticated, as well as the manifest's own digest. Huge weights make verification a storage-intensive operation: estimate the bytes to read and stage capacity separately from resident GPU memory. Verify a complete generation once at admission and then mount it read-only for the serving user; avoid rehashing multi-terabyte shared copies on every process launch unless required by policy.

## A bounded manifest oracle

The following original standard-library Python fixture was actually run under Python 3.12.16. It tests an immutable, locally staged tree and explicit link rejection using tiny, generated files. It is not a Hub request, model load, accelerator test, or throughput measurement. A verifier must read a quiescent tree, not an attacker-writable tree susceptible to races; this fixture is not a hardened cross-platform artifact signer.

```python
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

def inventory(root):
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("symlink: " + p.relative_to(root).as_posix())
        if p.is_file():
            with p.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            out[p.relative_to(root).as_posix()] = (p.stat().st_size, digest)
        elif not p.is_dir():
            raise ValueError("special file")
    return out

with TemporaryDirectory() as tmp:
    root = Path(tmp) / "sealed"
    root.mkdir()
    config = root / "config.json"
    weights = root / "weights.bin"
    config.write_bytes(b'{"layers":2}')
    weights.write_bytes(b"1234")
    expected = inventory(root)
    assert inventory(root) == expected
    print("sealed generation: PASS")
    weights.write_bytes(b"1235")
    assert inventory(root) != expected
    print("same-size corruption: REJECT")
    weights.unlink()
    assert inventory(root) != expected
    print("missing file: REJECT")
    weights.write_bytes(b"1234")
    (root / "extra").symlink_to(config)
    try:
        inventory(root)
    except ValueError:
        print("unexpected link: REJECT")
    else:
        raise AssertionError("symlink accepted")
```

```text
sealed generation: PASS
same-size corruption: REJECT
missing file: REJECT
unexpected link: REJECT
```

In production design, compare the complete sealed-tree inventory against the trusted release manifest, including extra files, not just entries the receiving worker already sees. Files used by the serving process must be the validated generation, not a nearby shared mutable cache path. Hashing the directory itself is not the same as recording the repository revision.

## Offline acceptance is a fresh-worker experiment

Use an isolated staging worker with an empty *disposable* cache, no production credentials, a dedicated accelerator allocation and an egress-denied test environment. Supply an explicit local snapshot path to the actual model and tokenizer loader supported by the pinned serving framework; configure local-only loader flags if that framework exposes them. Set `HF_HUB_OFFLINE=1` before process startup. In this release the flag disables Hub HTTP activity; it is not an operating-system firewall and does not block unrelated framework or custom-code network calls. Do not run a production firewall test. Inspect the framework's own startup contract and staging egress counters.

First load the sealed generation with networking blocked. Verify the exact mount, model and tokenizer paths, image digest, served version identity and known-answer input or tokenization contract. Record load completion, actual memory residency and time to readiness. If a source artifact is shared over a network filesystem, repeat under the agreed cold-start conditions; the time to stage files is distinct from the time to instantiate the model.

Then test independently constructed corrupt and incomplete copies and a manifest from another revision. All three must fail before accepting traffic; do not perform these edits to the known-good generation. Check whether loader defaults silently consult a different cache, fallback model, tokenizer path or remote code. Test the previous generation similarly, because a rollback that fetches an unavailable dependency is not a rollback.

Keep the previous validated immutable release until the change is accepted. Roll back by restoring the prior signed release mapping and its compatible image, then use the normal staging or service rollout process. A missing manifest, incomplete snapshot, incorrect revision or incompatible framework is a failed admission; investigate rather than turning offline mode off. Never clear a shared cache or overwrite currently mounted weights as a repair.

Related Wirewalk methods: [Transformers chat-token contracts](/writing/transformers-chat-token-contract-acceptance/), [Triton model-version rollout acceptance](/writing/triton-model-version-rollout-acceptance/) and [vLLM prefix-cache residency](/writing/vllm-prefix-cache-residency-acceptance/). These test different layers: tokenization, service version selection, and inference state rather than the bytes of the initial artifact.
