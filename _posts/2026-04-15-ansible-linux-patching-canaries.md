---
title: "Ansible patching: verify the running service after the package transaction"
category: "Enterprise IT"
tags: ["Ansible", "Linux", "Patching"]
summary: "Use small batches, explicit stop conditions, and application checks to avoid reporting installation as remediation."
date: "2026-04-15"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Ansible Linux Patching: Canary Batches and Service Checks"
description: "Use Ansible canary batches, stop conditions and running-service checks to verify Linux patching beyond a successful package transaction."
---

A package manager can report a successful update while the vulnerable process keeps running. A required restart can also leave the application unhealthy. Include running-service checks and reboot requirements in the patch plan before rolling it across the inventory.

## Define the change boundary

Identify the affected inventory, application owners, package source, reboot requirements, and rollback route. Separate hosts with different availability roles. A database replica, login node, and stateless worker should not share an unexamined reboot policy.

Start with read-only inventory of installed packages, running kernels, and service health. Use vendor advisories for applicability rather than assuming that an upstream version string maps directly to a distribution's security state.

## Control the batch size

Ansible documents `serial` for batched execution in its [strategy guide](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_strategies.html). A skeleton for a reviewed playbook is:

{% include terminal-figure.html key="ansible-linux-patching-canaries" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```yaml
- name: Validate a small Linux maintenance batch
  hosts: maintenance_canary
  serial: 1
  any_errors_fatal: true
  tasks:
    - name: Record the running kernel
      ansible.builtin.command: uname -r
      changed_when: false
```

</details>

This example only records a kernel version; it deliberately does not install packages or reboot. Add application-specific prechecks, the approved update operation, restart handling, and postchecks through the normal change process.

## Treat check mode as a planning aid

Ansible's [check-mode documentation](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html) describes module-dependent simulation. A clean check-mode run does not demonstrate a successful reboot, kernel-module compatibility, or a healthy application afterward.

Run the full workflow on a representative canary. Include external client checks, not only service-manager status. A process can be active while its database connection or authentication path is broken.

## Verify the running state

After maintenance, record the installed package version and the process or kernel actually in use. Confirm mounts, dependent services, application transactions, and monitoring. For hosts with specialized NIC, storage, or GPU modules, include compatibility checks appropriate to the deployed stack.

If the canary fails, stop the rollout. Do not mark a host recovered merely because a second package command returned success. Use the established rollback or repair path and repeat the original service checks.

### Try it on your own system

A process that loaded a shared library before the update keeps the old copy mapped after the package manager replaces the file. The kernel marks that mapping `(deleted)`. Run this as root to see every process; without root it shows only your own.

```bash
grep -l '\.so.* (deleted)$' /proc/[0-9]*/maps 2>/dev/null | cut -d/ -f3 | xargs -r ps -o pid,comm -p
```

Run on a test box against a Python process that had loaded a copy of `libz.so.1` from `/tmp` before the copy was removed, it printed:

```console
  PID COMMAND
 5511 python3
```

No output means no running process is holding a replaced library. Any PID listed is still running the pre-update code until it restarts.

## Account for incomplete hosts

Report unreachable hosts, skipped tasks, deferred reboots, and accepted exceptions separately. An inventory of 200 targets with 190 successful transactions is not a fully patched fleet. Preserve the original target list so disappearing machines cannot improve the success percentage.

**Seven of eight.** The SEC's findings against Knight Capital ([press release](https://www.sec.gov/news/press-release/2013-222), [order text](https://contracts.justia.com/companies/kcg-holdings-inc-18985/contract/555902)) describe a rollout that reached most of its targets. Starting July 27, 2012 a technician copied new order-router code to the firm's eight SMARS servers and missed the eighth. No second technician reviewed the deployment, and no written procedure required one. On August 1 a flag that the new code had repurposed reached the eighth server, which still ran old, defective code that the flag used to activate. In 45 minutes the router sent more than 4 million orders while trying to fill 212 customer orders, and Knight lost more than $460 million.

For each target, record the change, the running-service check and any work still outstanding. Repeat the same acceptance checks after the next image rebuild so the patched state survives replacement as well as reboot.
