---
title: "NFS security: root squashing does not authenticate every user"
category: "Storage security"
tags: ["NFS", "Kerberos", "Linux"]
summary: "Client trust, user identity, integrity, and encryption are separate choices in an NFS design."
date: "2025-03-27"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "NFS Security: AUTH_SYS, Root Squashing and Kerberos"
description: "Compare NFS AUTH_SYS and Kerberos security boundaries. Inspect mounted security flavors and test user identity, integrity and encryption requirements."
---

Limiting an NFS export to a trusted subnet says which machines may connect. It does not settle how much authority those clients have to identify their users. Establish that trust relationship before trying to repair access with filesystem permissions.

## Distinguish the security flavors

The Linux NFS export manual documents `sec=sys` and Kerberos flavors. `krb5` provides Kerberos authentication, `krb5i` adds integrity, and `krb5p` adds privacy. It also documents root squashing, which maps client root requests to an anonymous identity rather than treating them as server root. See [exports(5)](https://man7.org/linux/man-pages/man5/exports.5.html).

Root squashing does not turn client-supplied AUTH_SYS user IDs into independently authenticated identities. That matters when a client is shared, unmanaged, or compromised. Evaluate the trustworthiness of the client host as part of the export's security boundary.

**What the server actually receives.** [RFC 5531](https://www.rfc-editor.org/rfc/rfc5531), the 2009 RPC specification, defines the AUTH_SYS credential as five fields the client fills in: a stamp, a machine name, a UID, a GID, and a list of at most 16 more GIDs. The verifier sent with it is AUTH_NONE, so nothing in the request proves any of those values. The RFC's own security section calls the flavor insecure for that reason and says services that let clients modify data should not use it. The 16-entry list is also a practical limit: extra groups do not fit in the request. The `--manage-gids` option of [rpc.mountd](https://manpages.debian.org/unstable/nfs-kernel-server/rpc.mountd.8.en.html) has the server look up the group list itself instead.

## Inspect what the client actually mounted

On a Linux NFS client:

{% include terminal-figure.html key="nfs-auth-sys-kerberos-boundaries" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
findmnt -t nfs,nfs4
nfsstat -m
id
klist
```

</details>

The last command requires Kerberos client tools and reports the current ticket context. Its absence does not diagnose the server. Compare negotiated mount options with server export settings and the application's actual execution identity.

Do not assume that an entry in a proposed mount configuration describes an already established mount. Inspect the running system.

### Try it on your own system

Count the groups the current user belongs to, primary group included:

```bash
id -G | wc -w
```

In the single-user container used to check this command, the answer was:

```
1
```

An AUTH_SYS credential has room for the primary GID plus 16 others, so 17 is the most that fits. If the count for a real user is higher and the export uses `sec=sys`, some of that user's group permissions depend on how the server builds the group list, not on what the client sent.

## Test identities, not just connectivity

Use a dedicated export with synthetic files. Test an authorized user, an unrelated user, and a client root process. Define which read, create, rename, and permission-changing operations should succeed before running the test.

If Kerberos is required, include a fresh session without a usable ticket and a session with the intended credentials. Long-running jobs need a documented credential-lifetime strategy. A successful interactive mount does not prove a batch job will continue working several hours later.

Evaluate directory permissions as well as file permissions. A user may be unable to alter file contents but still be allowed to rename or remove a directory entry.

## Treat migration as an interoperability test

VAST, PowerScale, WEKA, and Linux NFS servers do not expose identical configuration interfaces. Check the supported security flavors, release constraints, identity integration, and client requirements for each platform. Do not paste Linux `/etc/exports` syntax into an appliance runbook.

Kerberos introduces dependencies on time, name resolution, principals, and key distribution. Benchmark the application's real workload with the required security settings rather than disabling privacy to obtain a more attractive throughput number.

## Acceptance criteria

Keep the negotiated security flavor and test identity with the results for each allowed and denied operation. Include a long-running job so credential renewal is exercised too. Document residual client trust explicitly when AUTH_SYS remains necessary. Network segmentation and managed clients can reduce exposure, but they should not be described as cryptographic user authentication.

Related: [PowerScale multiprotocol identities](/writing/powerscale-multiprotocol-identity-acls/).
