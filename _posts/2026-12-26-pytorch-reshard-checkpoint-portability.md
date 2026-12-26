---
layout: post
title: "Qualify PyTorch checkpoints across different GPU counts"
seo_title: "PyTorch Distributed Checkpoint Resharding: FSDP Restart Acceptance"
description: "Test checkpoint portability after changing trainer count with explicit state, data-order, numerical and next-optimizer-step gates."
summary: "A checkpoint that loads after GPU loss is not yet a scientifically valid training restart. Test model, optimizer and data progression together."
date: "2026-12-26T12:02:00-05:00"
category: "AI Infrastructure"
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/pytorch-reshard-checkpoint-portability/
tags: [PyTorch, FSDP, Checkpointing, GPU, Distributed Training, Reliability]
content_type: Technical guide
domain: Distributed AI training
---

A training run that can only resume on the number of GPUs with which it started is tied to a specific allocation shape. This becomes an availability constraint when a node is quarantined, a maintenance window changes the available partition, or a scheduler offers a smaller allocation. Conversely, a checkpoint that successfully loads on fewer GPUs may still resume incorrect optimization or data progression. Checkpoint portability is a separate acceptance gate from [checkpoint I/O and fresh allocation testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).

The [PyTorch 2.8 Distributed Checkpoint API](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html) supports loading appropriately sharded state into a destination layout; the documented state-dictionary helper is designed to represent model and optimizer state across supported parallelisms. The APIs are version-sensitive: the documentation warns that saved state dictionaries have no across-release backward-compatibility guarantee. The [DCP tutorial](https://docs.pytorch.org/tutorials/recipes/distributed_checkpoint_recipe.html) describes the process of creating destination state before loading so its target sharding is known. Use that mechanism only for combinations supported by the pinned PyTorch build and training stack.

## 1. Define the restart unit

A model file alone is insufficient for continuing training. Capture model parameters and persistent buffers; optimizer state and parameter-group mapping; learning-rate scheduler and scaler state when used; global completed step; data manifest/version; committed sample cursor or replay ledger; and random-number state policy. Store checkpoint format/API and parallelism configuration, precision, sharding arguments and library build identifiers. Decide how each application's stochastic components are handled if rank count changes. Per-rank random states cannot be assigned blindly to a different number of workers.

Select a small representative model with the same optimizer and sharding implementation as the target, initialized in a dedicated test allocation and trained on non-sensitive deterministic inputs. Do not test by overwriting an existing recovery point. Use fresh checkpoint generation paths and an immutable verified predecessor. The checkpoint must be complete and committed according to the storage system's protocol before it is eligible for restore.

## 2. Create the portability matrix

Keep model version, state schema, precision and optimizer configuration fixed at first. Vary only allocation shape between the producer and consuming run. A useful matrix is original allocation to original allocation as control; original to smaller; original to larger if operationally relevant; and an intentionally unavailable shape rejected before use. For each candidate, reconstruct the distributed model and optimizer at the destination size and use the installed DCP stateful wrapper or the documented model/optimizer state-dictionary helpers. The application must establish the correct rank-device assignment and process group before calling collective checkpoint functions.

This is not a universal migration command: a particular trainer may use FSDP wrappers, a custom optimizer, DTensor placement or a proprietary format not represented by its ordinary model state. Review the exact version's stateful API and matching application checkpoint implementation. Verify consistent keys and destination tensor shapes across ranks; do not substitute a full-state weight file and call it a portable optimizer checkpoint.

## 3. Validate the state and the next accepted step

Acceptance has several distinct checks.

| Gate | Required evidence |
| --- | --- |
| Format and topology | Checkpoint generation and completion marker; pinned reader/writer versions; old/new world size and exact sharding method. |
| Model | Required parameter and buffer names, logical shapes and dtypes, state values compared in an agreed logical representation on a manageable model. |
| Optimizer | Required moment/step state and parameter membership. Optimizer state is not interchangeable with model state. |
| Data progression | Verify the next global sample identities against the committed cursor/ledger; identify duplicates, skips and ordering assumptions. |
| Numerical continuation | One or more controlled post-restart optimizer steps compared with the uninterrupted and same-layout controls. Check for nonfinite values and application-specific tolerances. |

A reduced model permits a full logical-state comparison in staging without gathering a production-scale model onto one GPU. For huge production states, define scalable per-tensor checksums or integrity checks only when their representation is canonical and ordering is explicit; a digest of shard files will normally change if shard layout changes. Stop at model-specific invariants when exact byte equality is not required or supported.

Keeping global batch size fixed after the GPU count changes may require different microbatching or gradient accumulation. Define unambiguously which samples constitute an update and which scaling policy applies. Reduction order and partitioning may change numeric results even under the same nominal seed. Test a tolerance and scientific outcome, not unconditional bitwise equivalence. The uninterrupted-vs-same-size comparison establishes background variation before evaluating a new layout.

## 4. Set a recoverability promise with limits

Log restore duration separately from the time until the first **accepted** resumed update. Record model/optimizer verification, per-rank memory peaks, sample ledger checks and the supported allocation shapes. Reject a checkpoint generation that fits through the file reader but fails an application invariant. If the smaller allocation does not fit the restored model or fails numerical acceptance, return to the previously qualified shape and checkpoint; do not mutate the only recovery point.

A checkpoint accepted across world sizes is not thereby accepted across framework releases or model architecture changes. Treat those as new changes with separate controls. These are documentation-backed design and verification steps, not a tested FSDP deployment. A useful cluster specification combines checkpoint portability, [restart/storage measurement](/writing/distributed-ai-checkpoint-storage-restart-testing/) and [checkpoint-related scheduler behavior](/writing/slurm-checkpoint-signals-requeue-contract/) rather than promising that any partial allocation can resume any job.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).
