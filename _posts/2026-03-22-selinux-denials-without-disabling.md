---
title: "SELinux denials: repair the application boundary before generating policy"
category: "Enterprise IT"
tags: ["SELinux", "RHEL", "Linux hardening"]
summary: "Labels, supported booleans, and application behavior should be understood before a new allow rule is introduced."
date: "2026-03-22"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "SELinux Denial Troubleshooting: Labels, Booleans and Policy"
description: "Investigate SELinux denials through labels, supported booleans and application behavior, then validate a narrow fix before adding allow rules."
---

When an application fails under SELinux, capture the denial before changing enforcement. A mislabeled directory, a supported service setting and an operation the service should never perform need different fixes.

**What enforcing mode was worth in February 2019.** CVE-2019-5736 let a process inside a container overwrite the host's `runc` binary through `/proc/self/exe` and from there gain full access to the host. Red Hat's Dan Walsh [published the AVC it produced](https://www.redhat.com/en/blog/latest-container-exploit-runc-can-be-blocked-selinux) on hosts in enforcing mode: container processes run as `container_t`, the policy lets that type write only to files labeled `container_file_t`, and `runc` is labeled `container_runtime_exec_t`, so the write was denied. The same post says plainly that root containers were vulnerable with SELinux disabled. A denial that breaks an application and a denial that stops an exploit come from the same mechanism, which is why the first step is to read it.

## Capture the actual denial

On a RHEL-family host with SELinux and audit tools installed, begin with read-only inspection:

{% include terminal-figure.html key="selinux-denials-without-disabling" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the original commands</summary>

```bash
getenforce
sestatus
sudo ausearch -m AVC,USER_AVC -ts recent
ls -Zd /srv /srv/example-app
```

</details>

The paths are examples. Use the real application path, and preserve timestamps so the denial can be connected to the failed transaction. Absence of an AVC does not prove SELinux is unrelated; inspect the logging state and relevant troubleshooting guidance.

Use the distribution's supported policy and tools. The [SELinux project](https://github.com/SELinuxProject/selinux) maintains the userspace tools, while the [kernel documentation](https://docs.kernel.org/admin-guide/LSM/SELinux.html) points to the subsystem and policy resources.

## Identify the boundary being crossed

Read the source context, target context, object class, and denied permission. Connect those to the application operation. Is a web process trying to read its content, write an upload directory, contact a database, or access something unrelated?

Check file labeling against the intended path policy. For an approved path, a nonmodifying preview can help:

```bash
sudo restorecon -nRv /srv/example-app
```

The `-n` preview reports prospective relabeling rather than applying it. A correct custom path may need a persistent file-context definition before any relabel operation; repeatedly applying a temporary label is not a durable deployment method.

### Try it on your own system

Before previewing a relabel, ask the system policy's file-context configuration what label it expects for the path and whether the disk agrees. Replace the path with your application's.

```bash
matchpathcon -V /srv/example-app
```

It reports either that the path is verified or the context it has next to the context it should have. A mismatch points at labeling, not at a missing allow rule.

## Prefer a narrow explanation

If the distribution provides a documented boolean for the intended behavior, review its scope before enabling it. If the service was configured to write into a read-only content path, correcting the application layout may be the better fix.

Do not feed a large collection of historical denials into an automatic policy generator and install the result without review. That can authorize unrelated activity and preserve a misconfiguration as policy.

## Validate the change in a pilot

Apply the approved label, configuration, or minimal policy change to a lab or pilot system. Run the previously failing transaction in enforcing mode. Then run an operation that should remain denied. Successful application behavior alone does not prove the boundary stayed narrow.

Reboot or redeploy the pilot where appropriate to confirm the fix survives normal lifecycle operations. A label repair that disappears at the next image rollout is incomplete.

## Retain the reason

Keep the denial, diagnosis, exact change, positive test, and negative test. Document any exception with its owner and review date. The record should explain why the exception or label change was necessary, so it can be reviewed when the service or image changes.
