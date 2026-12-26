---
title: "PowerScale multiprotocol access: prove who the same user becomes"
category: "Storage security"
tags: ["PowerScale", "Isilon", "Active Directory", "NFS", "SMB"]
summary: "An SMB login and an NFS identity can reach the same files through different mappings. Test both paths."
date: "2024-11-27"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "PowerScale NFS and SMB: Identity Mapping and ACL Tests"
description: "Trace PowerScale identity mapping across NFS and SMB. Test allowed and denied access before changing ACLs or migrating multiprotocol data."
---

The same file can be properly restricted from Windows and unexpectedly accessible from Linux. Its contents have not changed; the server is interpreting a different identity and authorization path. Test both paths on a PowerScale system that serves SMB and NFS.

## Map identity before editing permissions

OneFS supports directory services, access zones, and identity mapping across protocol identities. Dell describes combining identities into an access token and configuring mappings within individual zones. See [identity management](https://www.dell.com/support/manuals/en-us/isilon-onefs/ifs-pub-9900-administration-guide-gui/identity-management-overview?guid=guid-b028d620-cb7c-432d-b03f-983aa36db9ca&lang=en-us) and [user mapping](https://www.dell.com/support/manuals/en-us/isilon-onefs/ifs_pub_9700_administration_guide_gui/user-mapping?guid=guid-0498c400-ff06-4eb6-bd27-854c7b6e9021&lang=en-us).

For one affected file, record the client protocol, zone, authentication provider, user SID or UID, groups, and effective file permissions. Do not start with a recursive permission change. That destroys evidence and can widen access across a much larger tree.

**What an unmapped token looks like.** Dell's [multiprotocol security paper](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13115-wp-emc-isilon-onefs-multiprotocol-security-untangled.pdf) walks through a cluster that uses Active Directory for SMB and LDAP for NFS with no user mapping. Over SMB the user gets a real SID and a UID that OneFS generated because the LDAP lookup found nothing. Over NFS the same person gets a real UID and a generated SID. Generated IDs come from a default range of 1,000,000 to 2,000,000, so a UID in that range in a token or a numeric listing is a clue that a lookup failed. `isi auth mapping token` prints the token OneFS builds for a user; check its arguments for the installed release.

<figure class="lab-figure"><img src="/assets/diagrams/powerscale-multiprotocol-identity-acls.svg" alt="Two lanes show the same person receiving a token with a real SID and generated UID over SMB, and a real UID and generated SID over NFS, both checked against the same file." width="960" height="440" loading="lazy" decoding="async"><figcaption><strong>One person, two tokens.</strong> Follow each lane left to right; the highlighted identities are the ones OneFS generated because a lookup failed.</figcaption></figure>

## Construct a small access matrix

Use a test share and export containing synthetic data. Choose an owner, a same-team reader, and an unrelated user. Exercise each from both client types.

| Operation | Owner | Reader | Unrelated user |
|---|---|---|---|
| Read existing file | Allow | Allow | Deny |
| Create new file | Allow | Deny | Deny |
| Rename or delete | Allow | Deny | Deny |
| Change permissions | Explicit policy | Deny | Deny |

This is an example policy, not a default OneFS behavior. Adapt it to the application. Test the directory as well as the file, because creation, rename, and deletion involve directory authorization.

## Inspect the client view

On a Linux client with the relevant utilities installed, these are read-only starting points:

{% include terminal-figure.html key="powerscale-multiprotocol-identity-acls" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
id
findmnt -t nfs,nfs4
ls -ln /mnt/security-lab
getfacl /mnt/security-lab/example.txt
```

</details>

`getfacl` is a client-side view; it does not necessarily expose every server-side Windows ACL semantic. Pair it with OneFS effective-identity and ACL inspection for the installed release. On Windows, inspect the actual connected identity and both share and file permissions.

Repeat the access test after a group membership change using a new authenticated session. An existing session or cached token can preserve old access and make the timing look inconsistent.

## What a migration must preserve

Before moving a directory tree, capture ownership, inherited ACL behavior, identity mappings, and application service identities. A byte-identical copy can still be an authorization failure if SID-to-UID mapping changes at the destination.

Accept the migration only when the expected allowed and denied operations agree on both protocols. Keep the test users and synthetic dataset for later directory or OneFS upgrades. The same tests can catch a mapping change during the next upgrade, when an old permissions screenshot would tell you very little.

Related: [NFS authentication boundaries](/writing/nfs-auth-sys-kerberos-boundaries/).
