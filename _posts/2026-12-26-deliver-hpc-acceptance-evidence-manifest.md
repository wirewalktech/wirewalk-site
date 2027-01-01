---
layout: post
title: "Deliver an HPC acceptance evidence manifest that survives a firmware change"
seo_title: "HPC Acceptance Evidence Manifest: Firmware, SBOM and Test Identity"
description: "Bind a cluster bill of materials, software identity, versioned acceptance criteria and verified test artifacts into a reproducible handover packet."
summary: "Keep evidence tied to the exact accepted node, image, firmware and workload rather than a folder of detached test logs."
date: "2026-12-26T12:05:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/deliver-hpc-acceptance-evidence-manifest/
tags: [HPC, GPU, Procurement, Redfish, SBOM, Acceptance]
content_type: Technical guide
domain: Cluster acceptance
---

A cluster can be delivered with thousands of benchmark files and still lack usable acceptance evidence. If a result names only a hostname and an image tag, it may not identify the configuration actually tested. A hostname can be reassigned after a replacement; a container tag can resolve to different bytes; a firmware patch can change behavior after the benchmark. Build the evidence packet around an explicit manifest, not the directory that happens to contain the logs.

This is a handover and change-control method that complements [image drift validation](/writing/bcm-image-drift-release-validation/) and [Redfish firmware rollout admission gates](/writing/redfish-firmware-rollout-slurm-admission-gates/). It does not instruct operators to change firmware or run tests on production clusters.

## Define stable identities and record observed state

Use an acceptance ID and a versioned criteria revision for every campaign. The equipment register includes nonpublic physical asset identifiers, topology location, accelerator and NIC identity, firmware and image versions, supported combinations, and mapping to logical scheduler node names. Redact asset identifiers, internal addresses and customer configuration in material leaving the organization. Do not rely on a mutable DNS name as the sole key.

DMTF's [Redfish DSP2046 version 2025.2](https://redfish.dmtf.org/schemas/v1/DSP2046_2025.2.pdf#page=908), section 6.130, defines SoftwareInventory entries for BIOS, BMC, firmware and other software; it documents firmware and software inventory resources under UpdateService. Discover links from a supported service rather than assuming identical implementation across BMCs. Collect with a dedicated approved read-only identity, verify TLS and capture failures or missing properties. Keep observation timestamps distinct from package release dates. Read-back inventory shows what is reported, not whether a component ran successfully.

For software, record kernel and driver pair, compiler and communications library, package versions and relevant configuration digests. Docker's [image pull reference](https://docs.docker.com/reference/cli/docker/image/pull/) explains pinning by image digest rather than a reusable tag. Capture the platform-specific artifact and architecture as well as a multi-platform index digest where applicable. Digest identity is not proof of trusted origin, driver compatibility or scientific correctness.

## Associate each result with one immutable configuration

The [blank evidence-register CSV](/assets/lab-tools/hpc-evidence-register.csv) is a starting schema. Populate one row per evidence artifact. Its acceptance ID, scope, captured time, run ID, criteria revision and review state should identify the campaign and disposition. A hash is for exact artifact identity; store source identity and reviewer role as separate fields.

The [SPDX 2.3.1 package information specification](https://spdx.github.io/spdx-spec/v2.3.1/package-information/#710-package-checksum-field) describes package checksum and verification-code fields, and [Annex K](https://spdx.github.io/spdx-spec/v2.3.1/how-to-use/#k2-verifying-spdx-packages) discusses how verification differs for a single byte blob versus a collection of files. Use a versioned supplier SBOM where available, export runtime inventory independently and reconcile the scope. The spreadsheet is not itself an SPDX document. Presence of an SBOM is not assurance that every dependency is correct or current.

For a local private, reviewed artifact bundle, GNU coreutils can create and verify a SHA-256 manifest. Execute from the directory holding the named files, ensure they are a fixed set of regular files and do not replace an approved prior manifest. These commands are a procedure to run after exporting real evidence; they have not run against any cluster:

```bash
sha256sum -- inventory.json test-results.csv criteria.json > SHA256SUMS
sha256sum --check SHA256SUMS
```

Hash raw immutable bytes, not a later spreadsheet view. A manifest and hashes can all be altered by someone who controls the same directory. For stronger provenance, sign the manifest through your authorized organizational signing process and retain the approved version and reviewer record in access-controlled storage. Never place customer identities, credentials, firmware binaries with restricted rights or internal logs into public documentation.

## Build a requalification matrix

| Change | Evidence to revisit |
| --- | --- |
| BIOS/BMC or accelerator firmware | Inventory, device enumeration, supported firmware/driver combination, failure and correctness gates |
| NIC firmware, driver or fabric policy | Port state and mapping; communication, transport and application tests |
| OS or base container | Package/digest inventory, driver ABI, launcher and container security/resource isolation |
| Scientific application or input | Expected observables, numerical tolerances and end-to-end workload results |
| Physical node replacement | Identity, topology placement, spare approval and tests for the replaced scope |

Treat a mapping as a reviewed minimum, not a promise that no other test is needed. A change can affect cross-component behavior; reviewing only the changed part is insufficient when dependencies are coupled. Keep prior observations, explicitly mark superseded evidence and prevent its silent reuse as current.

## Make exceptions reviewable

Use statuses such as not collected, not run, failed, accepted, and accepted with documented exception. A file's presence or a successful hash verification should never set the last two states by itself. The responsible reviewer establishes the decision against criteria, test coverage and results. Keep the owner, approved scope and expiration of any exception. Before promoting a new image, verify that the new manifest resolves to the objects under test; if validation fails, keep the prior release admitted while the candidate is investigated.

This method produces a re-reviewable artifact linking engineering facts to release decisions. It is an acceptance-record design, not a guarantee of SBOM coverage, system integrity or regulatory compliance. The provided CSV is a blank register for private use, not collected production evidence.

[More in the HPC engineering field library](/guides/engineering-field-library/#acceptance).

**Companion tool:** [Audit mandatory workload and hardware test-cell coverage](/guides/acceptance-scope-coverage/) against the frozen run roster before releasing capacity.
