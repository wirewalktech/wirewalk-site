---
layout: post
title: "Rehearse GPU cluster operations before the racks arrive"
seo_title: "Rehearse GPU cluster operations before the racks arrive"
description: "Split cluster acceptance into early control-plane proof and on-hardware performance proof, with separate evidence and sign-off."
summary: "Split cluster acceptance into early control-plane proof and on-hardware performance proof, with separate evidence and sign-off."
date: "2026-12-06T17:35:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/rehearse-gpu-cluster-operations-before-delivery/
tags: ["GPU","Kubernetes","Operations"]
---

**Opinion.** Put a software acceptance milestone before hardware delivery. A team that waits for the racks to arrive before testing scheduling and node operations spends the most expensive part of commissioning discovering problems it could have found before delivery.

[NVIDIA’s Mokka walkthrough](https://developer.nvidia.com/blog/how-to-validate-an-ai-factory-software-stack-ahead-of-hardware-delivery/), covered in [Wirewalk Signal](/signal/2026-11-30/#hpc-ai-news-nvidia-documents-pre-delivery-gpu-cluster-testing-with-mokka), shows how Kubernetes components can discover and react to simulated GPUs on CPU hosts. NVIDIA describes simulated device and topology interfaces. Actual GPU execution and data movement require physical hardware.

<figure class="lab-figure"><img src="/assets/diagrams/rehearse-gpu-cluster-operations-before-delivery.svg" alt="Timeline split by the rack arrival date, with a control-plane milestone on simulated GPUs before it and an on-hardware milestone after it, each listing what it can prove." width="960" height="420" loading="lazy" decoding="async"><figcaption><strong>Two milestones, two kinds of evidence.</strong> Everything left of the dashed line can be signed off before delivery; the orange text is what has to wait for the physical run.</figcaption></figure>

## Make the first milestone a test of operator behavior

Use the intended device plugin, admission policies and observability rules in an isolated cluster. Check what happens when a node reports fewer devices than expected, a replacement node advertises the wrong topology, or a tenant asks for an allocation that spans an unsupported boundary. Keep a record of which jobs were admitted, which alerts fired, and which operator action was needed. Use the same tests in CI when changing placement or health policy.

For procurement, specify who owns the topology inventory, deployment manifests and remediation runbook before delivery. A rack arrival date is a weak proxy for whether operators can deploy a repeatable cluster.

## Repeat on real hardware with workload traffic

After delivery, run the same admission and recovery tests, then add real collectives, concurrent checkpoint traffic, node loss and sustained thermal load. Put explicit limits on job stalls, restore time and time to solution. A software result can close a scheduling or policy test. Only the physical run supplies evidence for fabric bandwidth and job-level recovery at the promised scale.

The [QFX5250 commissioning guide](/writing/commission-juniper-qfx5250-for-helios/) and [Helios bring-up guide](/writing/bring-up-amd-helios-with-slurm/) show how to turn that second milestone into evidence an operations team can review.
