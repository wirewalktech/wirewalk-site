---
layout: resource
title: "HPC benchmark evidence integrity"
seo_title: "HPC Benchmark Evidence Integrity: Offline SHA-256 File Inventory"
description: "Create and verify a portable evidence inventory for HPC application and infrastructure benchmarks; detect changed or missing logs, inputs and result files."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable reproducibility tool
permalink: /guides/benchmark-evidence-integrity/
---

A benchmark claim is only as defensible as the records behind it. A solver input, job script, result table and raw log must remain associated with the reviewed run even after the files are copied to another machine. A SHA-256 inventory detects accidental content changes relative to a separately retained trusted record. It does not establish who ran a test, what hardware was used, or whether the scientific output is correct.

Download the [offline evidence integrity tool (Python)](/assets/lab-tools/benchmark-evidence-integrity.py), released under the [MIT license](/assets/lab-tools/LICENSE.txt). It uses Python 3.9+ standard-library APIs; review the [Python 3.12 hashlib documentation](https://docs.python.org/3.12/library/hashlib.html) for the digest interface. No network calls, commands on clusters, automatic collection or uploading are performed.

## Assemble the evidence set

Copy only approved, finished files into a dedicated local directory. Use a separate directory per immutable run identity; do not point the script at an active log or a whole cluster home directory. Review every file for confidential data, credentials, license information, internal hostnames and customer identifiers before any external sharing. Do not hash an entire shared filesystem, and avoid reading very large datasets outside an approved testing and storage budget.

| Record | What it should contain |
| --- | --- |
| Workload | Input dataset identity, job script, exact application configuration |
| Platform | Approved public or private hardware description, topology, versions and effective placement |
| Raw evidence | Timestamped logs, error and success records, independent correctness observations |
| Derived evidence | Calculations, aggregation code, outcome table, and how each row maps to raw runs |
| Review | Acceptance thresholds, assumptions, reviewer identity and release decision |

The existing [benchmark manifest template](/assets/lab-tools/benchmark-manifest.json) captures run identity and declarations; this utility checks the bytes of named evidence files. Use both, and keep the review decision separately.

## Run the local known-answer exercise

The small exercise below creates two synthetic files. Run it in a fresh working directory containing the downloaded Python file; it does not use actual benchmark data.

```bash
mkdir -p evidence/logs
printf abc > evidence/a.txt
: > evidence/logs/b.txt
python3 benchmark-evidence-integrity.py --root evidence seal a.txt logs/b.txt > inventory.json
python3 benchmark-evidence-integrity.py --root evidence check inventory.json
```

The isolated local execution produced `all_match: true`, `checked: 2`, and `match` for both files. The known SHA-256 digest for the three bytes in a.txt was also verified by the automated test. Now change just one byte, preserving the file length:

```bash
printf abd > evidence/a.txt
python3 benchmark-evidence-integrity.py --root evidence check inventory.json
```

The actual local output was:

```json
{
  "schema": "wirewalk-evidence-integrity-v1",
  "all_match": false,
  "checked": 2,
  "results": [
    {"path": "a.txt", "status": "changed"},
    {"path": "logs/b.txt", "status": "match"}
  ]
}
```

Exit status 0 means all listed files match (or an inventory was created); 1 means at least one file is changed, missing or unreadable/unsafe; 2 means input/schema error. The tool streams data in 1 MiB chunks, sorts explicitly named relative paths and refuses duplicate paths, directory entries, path traversal and symbolic links below the selected root. It checks file metadata before and after reading to catch ordinary concurrent changes. It is not a sandbox against malicious concurrent filesystem mutation and does not inspect unlisted files. Use a private, quiescent, trusted evidence directory.

Ten local deterministic unit tests passed on January 1, 2027: known SHA-256, deterministic ordering, matching, equal-length mutation, missing file, malformed paths, duplicate paths, symlinks, directory inputs, malformed digest and empty-inventory cases (some assertions share a test). No cluster workload or performance measurement was executed.

## Acceptance and handling a mismatch

1. Seal the exact approved evidence set at run completion. Keep the inventory in a different, access-controlled location with the run record and reviewer decision; never replace it simply because the evidence changed.
2. Verify after copying to the analysis or review workstation. Keep the original directory read-only during comparison and record the tool version and actual check result.
3. For a mismatch, quarantine the inconsistent copy and compare it against the retained original. Do not overwrite a valid original or grant acceptance based solely on a newly generated inventory.
4. If a correction is authorized (for example removal of private fields), preserve restricted originals when permitted, produce a new sanitized artifact revision and a **new** inventory, and document why the evidence changed.
5. For adversarial integrity or authenticity use an approved signed, independently timestamped record or controlled immutable evidence store. A digest alone is not a signature; an attacker replacing both the record and data could defeat this comparison.

A matching evidence set is only one release prerequisite. Apply the [strong-scaling allocation gate](/guides/strong-scaling-gate/) to accepted matched-run evidence and use the [acceptance release planner](/guides/acceptance-release-planner/) to retain correctness, safety and independent review gates. In regulated projects, your approved record-retention and access rules take precedence.

**Related resources:** [HPC evidence manifest](/writing/deliver-hpc-acceptance-evidence-manifest/) · [HPC applications](/applications/) · [GPU benchmarking](/guides/gpu-benchmarking/).
