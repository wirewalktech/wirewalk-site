---
title: "Incident containment: preserve the route you need to investigate and recover"
category: "Recovery"
tags: ["Incident response", "EDR", "Network isolation"]
summary: "Containment decisions should stop harmful activity while preserving evidence and an authorized recovery path."
date: "2026-06-26"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Incident Containment: Preserve Investigation and Recovery"
description: "Plan incident containment without cutting off the identities, management access and evidence needed to investigate and restore affected services."
---

Before isolating a compromised host, check what the isolation will cut off. It may remove the only management route, interrupt evidence collection or strand another service. Work through those choices in the containment playbook while the team has time to examine them.

## Establish authority and scope

Identify who can authorize host isolation, account revocation, storage protection changes, and service shutdown. Keep an incident communication route available outside the systems under investigation.

Record the known facts separately from hypotheses. A suspicious alert may justify precautionary isolation, but the incident record should not claim confirmed compromise solely because a detection fired.

[CISA's ransomware guide](https://www.cisa.gov/stopransomware/ransomware-guide) provides incident-response and recovery guidance. The worksheet below is an operational method for applying those objectives to a specific environment.

## Build a containment decision sheet

| Action | Intended effect | Dependency to preserve |
|---|---|---|
| EDR network isolation | Restrict host communication | Supported responder/management channel |
| Account revocation | Stop further identity use | Independent recovery authority |
| Firewall restriction | Limit affected traffic | DNS, logging, or recovery flows as justified |
| Suspend replication workflow | Avoid propagating harmful state | Existing protected recovery points |

These are possible actions, not automatic instructions. The incident lead selects them based on scope, platform behavior, and business impact.

## Rehearse the endpoint control

For an EDR product such as Microsoft Defender for Endpoint or another deployed platform, use its current vendor procedure on a lab endpoint. Establish which communication remains available during isolation and how authorized responders reverse it.

Do not assume all operating systems or agent versions behave identically. Observe the lab endpoint from a second host, verify the responder path, and time restoration. Record what happens if the agent is unhealthy or the endpoint is already offline.

## Preserve evidence deliberately

Capture relevant timestamps, alerts, host identity, and action records. Decide with the response team which volatile evidence must be collected before disruptive actions. Avoid publishing sensitive logs in a general collaboration channel.

Containment should not trigger uncontrolled cleanup. Deleting files or rebuilding immediately can remove evidence needed to establish scope and root cause. Preserve recovery options while the incident team makes that decision.

## Separate isolation from recovery acceptance

A host can be contained and still be unsafe to reconnect. Establish the criteria for rebuilding or restoring it, rotating exposed credentials, and accepting the recovered application. Confirm the selected recovery point and its dependencies rather than restoring the most recent backup automatically.

Use a tabletop scenario that includes loss of the normal directory and backup console. It reveals whether the procedure depends on the same authority that may be compromised.

**The domain controller a blackout saved.** Andy Greenberg's [Wired account of NotPetya](https://www.wired.com/story/notpetya-cyberattack-ukraine-russia-code-crashed-the-world/) describes this exact dependency at Maersk in June 2017. The company had backups of almost all of its individual servers but could not find one for its domain controllers. There were about 150 of them, set up to sync with one another, and they were wiped together. The one surviving copy was in an office in Ghana, where a power outage had taken the machine offline before the malware arrived. The office link was too thin to send several hundred gigabytes, so the drive was carried by hand through Nigeria to the recovery site in England. The rebuild started from a directory copy that survived only because it was unreachable.

## Record outcomes, not just button clicks

Keep the requested action, observed network effect, remaining access, evidence preserved, and restoration result. Test the allowed and denied connections after isolation, rather than relying on the console label.

Continue with [recovery after administrator compromise](/writing/recovery-after-admin-compromise/).
