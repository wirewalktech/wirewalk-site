---
title: "Recovery after an administrator account is compromised"
category: "Recovery"
tags: ["Backup", "Identity", "Recovery"]
summary: "A recovery copy is only useful if the people and systems needed to restore it survive the same incident."
date: "2024-09-16"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Administrator Account Compromise: Backup Recovery Planning"
description: "Plan recovery after an administrator account is compromised. Test backup access, identity dependencies and the time needed to restore a usable service."
---

A successful backup offers little comfort if one stolen administrator account can remove every recovery point. Check what that account can actually do: disable protection, shorten retention, delete copies or retrieve the credentials for another backup system.

The exercise below uses one critical service and disposable test data. It is a proposed recovery review, not a customer incident report. Trace everything needed to bring that service back, including identities and keys.

## Draw the recovery dependency chain

An example service needs directory authentication, DNS, a virtualization platform, a storage share, database keys, and an application configuration repository. If the backup console authenticates only against the compromised directory, restoring the data does not solve the access problem. If the key server runs only on the failed storage, the recovery order is circular.

<figure class="lab-figure"><img src="/assets/diagrams/recovery-after-admin-compromise.svg" alt="Two dependency chains: a backup console that logs in through the compromised directory, and an encrypted backup whose key server runs on the failed storage it would restore." width="960" height="440" loading="lazy" decoding="async"><figcaption><strong>Intact data, blocked recovery.</strong> Follow the arrows as depends-on; the highlighted arrow in each row is the dependency that stops the restore.</figcaption></figure>

Make a worksheet with a row for each dependency:

| Dependency | Normal authority | Recovery authority | Independent copy |
|---|---|---|---|
| Backup catalog | Backup service account | Recovery operator | Export outside production |
| Encryption keys | KMS administrators | Documented recovery custodians | Supported KMS recovery material |
| Storage configuration | Storage administrators | Restricted emergency account | Protected configuration export |
| Application secrets | Application identity | Approved recovery workflow | Recoverable secret store |

The entries above are a design example. Replace them with named owners and tested procedures. Do not put credentials in the worksheet.

## Test the administrator boundary

Use a disposable dataset under a short, approved protection policy. Enumerate what the ordinary storage administrator, backup administrator, and recovery operator can each do. Test permission denial against that dataset rather than attempting destructive operations against production backups.

A useful negative test asks whether an everyday administrator can shorten retention or remove the final recovery point. A useful positive test asks whether the designated recovery operator can restore the protected copy without the normal production login path. Both are needed: a system that denies everyone is resistant to deletion but may also be impossible to recover.

**What one control panel could delete.** In June 2014 the code-hosting company Code Spaces was hit with a denial-of-service attack and an extortion demand by someone who had also gotten into its AWS control panel. According to the company's statement, as [reported by PCWorld](https://www.pcworld.com/article/439918/hacker-puts-full-redundancy-codehosting-firm-out-of-business.html), the intruder removed all EBS snapshots, S3 buckets and AMIs, plus some EBS and machine instances, in a span of 12 hours. Most of its data, backups, machine configurations and offsite backups were partly or completely deleted, and the company said it would cease trading. [InfoWorld's account](https://www.infoworld.com/article/2608076/murder-in-the-amazon-cloud.html) points at the cause this section tests for: the replicas and backups were apparently controllable from the same panel as production.

[CISA's ransomware guidance](https://www.cisa.gov/stopransomware/ransomware-guide) recommends protected backups and recovery testing. The dependency worksheet and role tests here are an engineering method for turning that objective into observable evidence.

## Measure service recovery

Record the start time, chosen recovery point, data restoration completion, application checks, and business acceptance. A mounted filesystem is an intermediate milestone. The application owner should read representative records, perform a controlled write, and confirm access boundaries.

Keep the recovered service isolated until the incident team accepts the source data and credentials. Restoring an old image can restore persistence or a vulnerable configuration along with the application.

## What to retain

Keep the dependency map, permission-test results, recovery-point identifier, elapsed time, and remaining manual steps. Repeat the exercise when identity, encryption, backup tooling, or storage topology changes. Those changes can invalidate recovery without causing a single backup job to fail.

Continue with [replication and failback](/writing/replication-failback-clean-recovery/) and [a restore benchmark](/writing/restore-benchmark-business-recovery/).
