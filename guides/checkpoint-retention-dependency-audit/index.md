---
layout: resource
title: "HPC checkpoint retention dependency audit"
seo_title: "HPC Checkpoint Retention: Audit Shared Restore Dependencies Before Retirement"
description: "Trace retained checkpoint roots through shared data and metadata dependencies, expose missing evidence and retirement conflicts, and calculate declared protected bytes offline."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable checkpoint acceptance tool
permalink: /guides/checkpoint-retention-dependency-audit/
---

A storage retirement plan that keeps the two newest checkpoint directories can still remove the base generation, manifest, or shared data needed by both. Conversely, counting each retained generation's logical size independently may double-count the same shared object. Before changing retention, separate the recovery points required by the workflow from the physical or logical dependency objects needed to restore them. This guide supplies an offline graph audit for an explicitly declared inventory, not a storage-system garbage collector.

Download the [Python dependency auditor](/assets/lab-tools/checkpoint-retention-dependency-audit.py), [synthetic JSON fixture](/assets/lab-tools/checkpoint-retention-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). The tool uses Python 3 standard library only. It reads a bounded local JSON file, checks a directed acyclic dependency graph, and prints results. It does not list storage, open checkpoint objects, issue delete commands, access a network, or modify a scheduler or retention policy.

## Define the recovery contract before inspecting capacity

Choose the recovery points explicitly: the last successfully accepted training or solver state, its predecessor where rollback is required, and additional project-specific points required by policy. Define what a complete restore means: numerical state, optimizer or integrator state, input identity, versioned configuration, relevant metadata, and the reader environment. If dependencies outside the checkpoint repository are needed, inventory them too or treat the inventory as incomplete. Include every other recovery point, workload or owner that still depends on the resource before considering retirement. The graph is only as sound as the approved inventory.

The [LLNL SCR 3.1.0 dataset management guide](https://scr.readthedocs.io/en/latest/users/manage.html) describes its persisted dataset index and how its restart logic avoids checkpoints marked incomplete or failed. That is evidence status from a specific checkpoint system, not a claim that all checkpoint formats use a dependency graph. [PyTorch 2.8 Distributed Checkpoint documentation](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html) describes parallel save/load, multiple files and metadata-driven load-time resharding. Use the actual format's supported reader and metadata inspection, not a guessed filename convention. Neither source defines this audit schema. The schema is a Wirewalk planning abstraction suitable only when the operator can identify the dependencies that the real loader requires.

Create a read-only, dated manifest from authorized storage inventory, checksum/format validation and application recovery evidence. Avoid active writes, concurrent generation transitions and private identifiers; use opaque synthetic IDs when sharing samples. Do not mark an object verified merely because its name exists or a writer returned success. Preserve the evidence that justified each label in a separate private register. A report of an absent object is not the same as an unobserved object: record absent only with supporting readback and use unverified for uncertain evidence. Record each distinct dependency object once; a replicated object may require a richer failure-domain model, which this tool does not supply.

## Model and bounds

| Field | Meaning |
| --- | --- |
| objects[].id | Unique identifier, 1–48 ASCII letters/digits, underscore or hyphen |
| objects[].bytes | Nonnegative declared byte count for this object, not an observed physical free-space delta |
| objects[].state | verified, unverified or absent, as declared by the inventory owner |
| objects[].requires | Complete list of direct necessary dependency IDs |
| keep | Nonempty list of protected recovery point IDs |
| proposed_retire | Explicit list of objects proposed for retirement review |

Each dependency is required, not an alternative copy. Model alternative replicas/fallback routes separately and validate their semantics before using this AND-only model. Represent a missing object explicitly with state absent; unknown dependency identifiers, duplicate IDs, malformed values and cycles cause an invalid-inventory failure. The entire graph must be acyclic and closed even outside the retained roots. Limits: 2 MiB UTF-8 JSON, 4,096 objects, 65,536 edges, 128 roots, individual size up to 10^18 bytes. The algorithm uses a topological cycle check and independent iterative transitive traversal from each retained root, then unions the sets; shared dependencies count once. Complexity is bounded by roughly the root count times graph size, rather than expanding all dependency paths.

The synthetic fixture has this dependency structure. Arrows mean "requires":

- point-A → delta-A → base; point-A → metadata.
- point-B → delta-B → base; point-B → metadata.
- old-manifest → old-run, neither required by the two declared protected points.

Run both downloads in a private scratch directory. The following transcript is actual local execution on January 1, 2027 against the synthetic inventory; numbers are input-derived bytes, not measured storage savings:

```console
$ python3 checkpoint-retention-dependency-audit.py checkpoint-retention-fixture.json
{
  "dependency_count": 7,
  "object_count": 8,
  "protected_declared_bytes": 1380,
  "protected_objects": [
    "base",
    "delta-A",
    "delta-B",
    "metadata",
    "point-A",
    "point-B"
  ],
  "retire_conflicts": [],
  "retire_outside_not_declared_absent_bytes": 430,
  "retire_outside_protected_closure": [
    "old-manifest",
    "old-run"
  ],
  "roots": {
    "point-A": {
      "absent": [],
      "declared_ready": true,
      "proposed_retire_conflicts": [],
      "required_objects": [
        "base",
        "delta-A",
        "metadata",
        "point-A"
      ],
      "unverified": []
    },
    "point-B": {
      "absent": [],
      "declared_ready": true,
      "proposed_retire_conflicts": [],
      "required_objects": [
        "base",
        "delta-B",
        "metadata",
        "point-B"
      ],
      "unverified": []
    }
  },
  "status": "eligible-for-review"
}
```

The union of the six protected objects is 1,380 declared bytes. Summing the two independent closures would count base and metadata twice. The proposed 430 declared bytes are outside those protected closures and not marked absent (this field includes unverified objects if present in the proposal), not evidence the filesystem will free 430 bytes: sparse files, reflinks, deduplication, snapshots, open references and redundancy may change the real allocation. An object outside the protected closure can still be required by a root that the operator failed to list. Eligibility is permission to review an inventory, not permission to delete anything.

## Deliberate failure and decision gates

Copy the JSON fixture to a scratch file and add base to proposed_retire. Re-run the exact command against that copy; exit 1, status hold, and base appears among the conflicts for both retained points. Changing base to absent or one delta to unverified also produces a hold even without a proposed retirement. A zero-byte metadata file may be essential, so correctness is based on dependency identity, not byte count. A missing reference or dependency cycle produces exit 2, not an empty protected set.

| Exit | Meaning | Decision |
| --- | --- | --- |
| 0 | All declared protected dependencies verified and disjoint from the declared proposal | Reconcile the inventory against policy and actual reader behavior; no authorization to delete |
| 1 | Missing/unverified evidence or proposed retirement intersects a retained closure | Hold the proposed change; investigate or revise evidence and proposal |
| 2 | Invalid input or unreadable inventory | Block review until the dependency model is corrected |

Eight independent local unit-test cases passed, including 400 deterministic randomly generated DAGs compared against an independent Boolean transitive-closure reference. This establishes the bounded algorithm against modeled data; it does not establish loader behavior, snapshot retention, physical storage capacity, restart integrity or recovery time on a cluster.

## Acceptance before any storage policy change

1. Stabilize the catalog at a documented generation boundary. Compare the expected checkpoint inventory to the storage/format owner’s read-only listing and metadata. Do not parse untrusted arbitrary Python checkpoint objects; use the authorized format-specific inspection procedure. Keep permissions and owner identifiers in private evidence.
2. Declare every approved recovery root and its required data, metadata and environment prerequisites. Use the same object identity for shared dependencies, including between independent jobs where known. If the system's references are implicit, undocumented or inaccessible, stop: this generic graph cannot prove closure.
3. Run the offline audit. Investigate every hold, malformed object and excluded proposed dependency. Do not infer legal retention or multi-tenant safety from this output.
4. Rehearse application restore using disposable copies in an approved isolated test environment. Compare restored scientific invariants, accepted timestep or training position, RNG/optimizer state when relevant, software and data identity, and next-step behavior. Verify that checkpoint reads come from the intended tier, not an accidental cache or undeclared external copy. Record measured recovery latency, failed cases and source identities only when actually tested.
5. Have the storage owner separately examine native space/liveness/reclamation semantics and concurrent readers. Retention actions require their own authorized, format-specific review, recoverable snapshot/copy plan and rollback decision. Retain the last accepted recoverable generations while rehearsing. The script cannot apply or roll back a change. If any model assumption changes, discard the report and regenerate it from fresh evidence.

Use [checkpoint capacity envelope](/guides/checkpoint-capacity-envelope/) for sizing the remaining recovery capacity, [checkpoint discovery reconciliation](/writing/hpc-checkpoint-inotify-reconciliation-qualification/) for missed publication notifications, [distributed checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/) for actual recovery criteria, and the [HPC engineering field library](/guides/engineering-field-library/) for related tools. The [Reference Library](/library/) groups storage and reliability acceptance methods.
