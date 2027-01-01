---
layout: post
title: "Validate machine identity before admitting cloned HPC nodes"
seo_title: HPC machine-id validation for cloned systemd nodes
description: A systemd 257 release gate for per-node machine identity, diskless boot semantics, clone isolation, and scheduler admission.
summary: Validate the identity of a provisioned compute node separately from its hostname and its hardware before letting cloned images join a cluster.
date: "2027-01-01T17:40:10-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-machine-id-clone-admission/
tags: [systemd, Provisioning, Linux, identity, HPC]
content_type: Technical guide
domain: HPC host provisioning
reference_topics: [provisioning, os-kernel, security, reliability]
---

A compute image can boot correctly on every node while silently cloning a system identifier that should have been generated independently. Changing the hostname, address or scheduler node name is not evidence that this identity was corrected. For an HPC operator, a release gate should cover the identity lifecycle of the node alongside package, kernel and hardware inventory. This matters most where an image is assembled once, distributed to multiple physical nodes, and repeatedly replaced.

This procedure targets the upstream systemd 257 documentation and includes a small local execution with Debian's systemd 257.13 build. The fixture used temporary directories only; it did not boot nodes, change the host identity, enroll a node or measure cluster performance. The boot and scheduler procedures below are proposed acceptance tests for an authorized test partition.

## Separate the identifiers before choosing a persistence policy

The [systemd 257 machine-id manual](https://www.freedesktop.org/software/systemd/man/257/machine-id.html) describes a local identifier represented by 32 lowercase hexadecimal digits, not all zero. It differs from a DNS name and is generally constant across boots. The machine ID itself is not a password or proof of a particular chassis; it is nevertheless confidential according to the manual. Avoid exposing it on dashboards, in support archives, or in an inventory API available to unrelated tenants.

A cluster already has several other identity layers. The asset inventory identifies the physical chassis. The provisioning inventory identifies the intended role, network addresses and hardware cohort. The scheduler names the slot and records resources. Host certificates or SSH keys authenticate a system to peers; a machine ID is not a substitute for these. Decide which layer survives a node replacement. A chassis swap may legitimately retain a scheduler slot while requiring a new credential and new system identity. A reboot of an unchanged persistent node normally should not create an unrelated identity.

For persistent compute nodes, document whether the ID is attached to the installed filesystem or to an explicitly managed per-node identity store restored at provisioning. For stateless nodes, determine whether an identity is stable across cold boots or intentionally ephemeral; both have operational consequences. For example, a logging pipeline that uses an application-specific value derived from machine identity needs a separate stable association with the intended node if its boot identity changes. Do not correlate jobs with raw machine IDs in externally visible records.

## The golden image and the node must pass different checks

A generic systemd image should not ship a populated universal ID. The upstream instructions distinguish an absent file, an empty file and the marker that indicates first boot. That distinction is important even if the resulting mounted root eventually looks identical. In particular an existing empty file allows an early temporary mount to cover it when the root is read-only; an empty file alone does not trigger first-boot unit semantics. Missing or explicitly uninitialized identity participates in the first-boot mechanism, subject to command-line overrides. Choose the intended semantics and verify which initialization units actually execute rather than assuming that empty means first boot.

The manual also describes fallback identity sources, including a D-Bus machine-ID file and virtualization-provided identifiers. Removing one file from a golden root is thus not a sufficient check that cloned nodes get distinct identities. If provisioning explicitly supplies an ID through the kernel command line, that takes precedence. A cloned machine ID found elsewhere in the image or in a boot recipe can defeat an otherwise correct image cleanup.

A strong gate therefore has two phases:

* The reviewed generic image contains the intended placeholder, no copied persistent ID, and no hard-coded per-node identity in a shared boot argument. Check the D-Bus path and its symlink target as applicable to the distribution.
* Each instantiated node reports format validity and uniqueness across the admission cohort, plus persistence behavior matching the documented policy. The acceptance system correlates this with management inventory and confirms the node has its own approved host credentials, correct name, address and role.

Do not repurpose a production node's machine-ID file as a troubleshooting scratch file. Changing it under a running service stack can introduce mixed old/new identities and invalidate comparisons with historical records. Do not copy a known-good node's generated file to a replacement.

## Small offline identity fixture

The [systemd 257 firstboot documentation](https://www.freedesktop.org/software/systemd/man/257/systemd-firstboot.html) allows initialization against a separate filesystem root and does not normally replace already initialized settings. Use it only against explicitly created, empty temporary roots in this exercise. Never pass the live root, a mounted production root or a mounted golden image intended for general distribution.

On a system with compatible systemd tools and Python 3, the following creates two disposable rooted directories and prints only predicates, never the generated IDs. No privileged access or host service restart is necessary for this particular fixture.

```bash
set -eu
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
mkdir -p "$d/a/etc" "$d/b/etc"
systemd-firstboot --root="$d/a" --setup-machine-id
systemd-firstboot --root="$d/b" --setup-machine-id
python3 - "$d" <<'PY'
import pathlib, re, sys
r = pathlib.Path(sys.argv[1])
a = (r / "a/etc/machine-id").read_text().strip()
b = (r / "b/etc/machine-id").read_text().strip()
print("two ASCII 32-char, nonzero IDs:",
      all(re.fullmatch("[0-9a-f]{32}", v) and int(v,16)
          for v in [a,b]))
print("distinct:", a != b)
PY
```

Observed predicates from the local execution with systemd 257.13-1~deb13u1:

```text
two ASCII 32-char, nonzero IDs: True
distinct: True
```

These predicates concern two isolated, newly initialized offline roots. They do not establish uniqueness at cluster scale, prove actual boot-time fallback order or validate any image-building product. An actual boot of a cloned root with a stale D-Bus identity or shared firmware metadata is a different experiment. A useful negative fixture is to copy the already generated **disposable** A identity to B, run only the private comparison again, and expect the distinct predicate to fail; never do this on a cluster.

## Staged cold-boot experiment

Prepare two or more isolated compute nodes per tested provisioning class: persistent disk, read-only network root, hybrid local-state overlay, virtual node or other class your cluster supports. Inventory the shipped version of systemd and its distribution patches; the exact implementation and integration may vary. Review the boot arguments and generic root, capture the image digest, and establish recovery access that does not depend on successful compute admission.

Keep the nodes out of general scheduling. Start from known-clean instances using the same image and their independently provisioned node identity. Have an authorized test collector compare identities through a controlled, restricted channel. Return only collision and validity counts, not the values themselves. If the collector needs persistent pseudonyms, use an established application-specific keyed identity mechanism, with the key and pseudonyms restricted to the intended domain. A normal unkeyed digest of the ID is not the published reporting format here.

Record for each test cohort and each boot whether the expected format is valid, whether the temporary or configured file is correctly available after early boot, whether first-boot-dependent actions ran exactly when required, and whether the identity is different between nodes. Confirm after a second cold boot that persistent or ephemeral semantics match policy. Repeat after replacing the root image while keeping the per-node state according to the documented recovery model. Check how the log collector attributes a controlled test job across reboot; compare with scheduler and inventory records using the approved stable node key.

Also verify access through the approved host credentials, not by inferring trust from machine-ID distinctness. Confirm that a quarantined node has correct device and storage visibility before scheduler admission.

## Operational decisions and rollback

Stop promotion if a clone collision is detected, a persistent ID disappears unexpectedly, an ephemeral policy changes the expected associations, a key is duplicated, or a first-boot action leaks into a routine reboot. Treat collision as evidence of a provisioning defect, not a reason to arbitrarily regenerate identities across the fleet. Preserve the failing image, its boot recipe and the restricted acceptance reports. Determine whether the defect lies in image building, per-node store restoration, virtualization metadata, or shared command-line configuration.

Select the last accepted image and provisioning configuration as a unit, and recover the test nodes without changing identities or credentials assigned to unrelated systems. Revoke and re-enroll any mistakenly cloned host credential using your existing security process; machine-ID remediation does not accomplish that. Admit only after a fresh full check, including absence of stale node registration and consistency of expected accelerators, network interfaces and workload state. Where identity transitions affect monitoring, preserve the private mapping needed to interpret historical events.

A scheduler health check that tests only node reachability cannot enforce these semantics. Add the collision, reimage and cold-start experiments to the release suite. Keep an exception record for intentionally ephemeral compute nodes, since a stable identity requirement applied indiscriminately to stateless systems produces false failures and encourages ad hoc overrides.

For adjacent concerns, see [image drift release validation](/writing/bcm-image-drift-release-validation/), [node-local state and the reimage that erases it](/writing/node-local-state-and-the-reimage-that-erases-it/) and [compute-image integrity gates](/writing/dm-verity-compute-image-integrity-gate/). Image integrity, node uniqueness and credential authenticity are different invariants; require all that apply.
