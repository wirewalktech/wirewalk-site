---
title: "WEKA Snap-To-Object: prove recovery without the source cluster"
category: "Storage security"
tags: ["WEKA", "Object Storage", "Snapshots"]
summary: "A completed upload is a milestone. Recovery also needs the locator, compatible software, credentials, and usable application data."
date: "2024-12-21"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "WEKA Snap-To-Object: Independent Recovery Testing"
description: "Test WEKA Snap-To-Object recovery without the source cluster, including snapshot locators, credentials, software compatibility and application data."
---

If the source WEKA cluster is unavailable, can you still recover the data? A snapshot listed on that cluster does not answer the question. Snap-To-Object can support an independent recovery path, but that path needs its own test.

## Identify the recovery artifacts

WEKA documents Snap-To-Object as storing snapshot data and filesystem metadata in an object store, with a reference locator used for recovery. Its documentation specifies recovery to the same or a higher WEKA version and describes interactions with tiering. See [Snap-To-Object](https://docs.weka.io/weka-filesystems-and-object-stores/snap-to-obj).

Record the snapshot identity, successful upload state, locator, destination bucket, source release, and intended recovery release. Keep recovery credentials and encryption material in their approved secret-management systems, not in the inventory document.

<figure class="lab-figure"><img src="/assets/diagrams/weka-snap-to-object-recovery.svg" alt="A source WEKA cluster uploads a snapshot to an object store bucket and a separate recovery cluster recovers from it using a locator, bucket credentials, encryption keys and a manifest kept outside the source cluster." width="960" height="410" loading="lazy" decoding="async"><figcaption><strong>Recovery without the source cluster.</strong> The top row is the data path; the bottom row is what must already exist somewhere other than the failed cluster.</figcaption></figure>

The [snapshot documentation](https://docs.weka.io/weka-filesystems-and-object-stores/snapshots) distinguishes local history from external backup. Use that distinction in monitoring labels so operators do not mistake snapshot creation for off-cluster completion.

## Rehearse with an independent destination

Prepare a small filesystem containing several large files, many small files, nested directories, and representative permission settings. Generate a manifest of expected paths and checksums before taking the snapshot. Use synthetic data if the recovery environment has a different security boundary.

Upload through the supported workflow and confirm completion. Recover using the documented locator on a separate test cluster with an explicitly compatible release. The exercise should not need to query the original cluster for an undocumented missing value.

Check the recovered namespace, read files throughout the tree, and compare checksums and ownership. Then run an application-level test. Being able to list filenames does not prove the backing data is available or that a workload can use it.

## Include object-store failure modes

| Dependency | Test question |
|---|---|
| Bucket access | Does the recovery identity have exactly the required access? |
| Encryption | Can the recovery environment obtain the necessary keys? |
| Locator | Is it retained independently of the failed cluster? |
| Lifecycle | Could object expiration remove required data? |
| Network | Is recovery throughput adequate across the actual route? |

Do not add object-lock or lifecycle settings to an active WEKA bucket by analogy with a generic backup product. Confirm compatibility with the WEKA release and workflow, including cleanup and tiering behavior, before making retention changes.

## Measure usable recovery

Track when the filesystem becomes available and when representative reads finish. Data or metadata fetched on demand can make initial availability look much better than workload recovery. Measure the first full working-set access separately from a later warm-cache run.

Retain the completed-upload evidence, recovery release, manifest comparison, and application results. Those results show what can actually be recovered and how long it takes. Keep them beside the upload schedule so an operator can tell which recovery path has been exercised.

Continue with [WEKA and KMS recovery](/writing/weka-encryption-kms-recovery/).
