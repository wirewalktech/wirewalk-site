---
layout: post
title: "Qualify Linux kernel module signatures before rolling an accelerator node image"
seo_title: Linux Kernel Module Signing and GPU Driver Image Acceptance
description: Verify Linux 6.12 module signing, running kernel identity, module compatibility and approved key policy before admitting GPU or RDMA compute nodes.
summary: A cold-boot release gate distinguishes metadata, trust, ABI compatibility and actual driver functionality.
date: "2027-01-01T15:28:37-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-kernel-module-signature-image-admission/
tags: [Linux, Kernel, Provisioning, GPU Drivers, RDMA, Secure Boot]
content_type: Technical guide
domain: HPC host provisioning
reference_topics: [provisioning, os-kernel, security, accelerators, reliability]
---

A new compute-node image can pass package installation, boot into a login prompt and then fail the first GPU workload because a required kernel module is not loadable under its signature policy. Even a valid signature is not proof that the module is compatible with the booted kernel, the device firmware or the associated userspace library. Accepting the entire image batch based on one successful service start leaves these failure domains unresolved.

This is a Linux 6.12 documentation-based acceptance procedure using the kernel's [module signing facility](https://docs.kernel.org/6.12/admin-guide/module-signing.html), [taint flag documentation](https://docs.kernel.org/6.12/admin-guide/tainted-kernels.html), and the [kmod modinfo manual](https://man7.org/linux/man-pages/man8/modinfo.8.html). No target GPU, module loading, signature validation hardware or production image was exercised. The fixture executes only a readiness decision model.

## Distinguish four separate release properties

The image bill of materials should define the exact kernel release and configuration, accelerator and network driver packages, associated userspace runtimes, firmware, boot security policy and expected module names. Record whether the platform uses in-tree drivers, vendor supported out-of-tree drivers, DKMS-built modules or modules compiled into the kernel. A built-in driver has a different inspection path than a loadable file.

For loadable modules, distinguish:

- **Artifact identity:** a checksum of the delivered file plus the package/build identity. Changing compression or packaging may change the outer file hash; retain the actual distributed bytes.
- **Signature metadata:** an inspection tool may display the signer or algorithm attached to a module. Merely seeing signature information does not show it validates.
- **Trust and ABI:** the running kernel, not a string from the file, decides whether the signer is trusted and the module can be accepted. The binary must also meet the kernel's compatibility checks.
- **Function:** after a supported load, the actual device binds to the expected driver and successfully completes a workload.

The signature facility can be restrictive or permissive. In restrictive configurations unsigned or untrusted modules are refused; permissive configurations may allow them and mark taint flags. Distribution Secure Boot integration and key placement can add further policy. Confirm the actual documented distribution configuration rather than inferring enforcement from a firmware setting alone.

The kernel documentation warns that the signature covers the complete module payload: stripping after signing can invalidate it. Keep release packaging in the supported build pipeline. Never solve a failed signature check by disabling the policy or force-loading a module.

## Inspect the candidate before cold boot

The following read-only procedure uses the local kmod version. Run against an authorized image staging host with the installed candidate kernel module tree. Substitute the target release and required loadable module list from the approved image manifest; do not guess module names from unrelated devices.

```bash
modinfo -V
candidate_release='<approved-installed-kernel-release>'
module='<required-loadable-module>'
for field in filename vermagic signer sig_key sig_hashalgo depends; do
  printf '%s=' "$field"
  modinfo -k "$candidate_release" -F "$field" "$module" || break
done
```

If inspecting a mounted image rather than the staging host's module tree, use the documented kmod base-directory option and the actual candidate root. Confirm that the release tree is correct. If the driver is built into the kernel, record that condition and review its image configuration separately. Empty metadata, unsupported fields and module-not-found errors require a clear outcome, not a fabricated signature result.

Compare the candidate file identity against the signed or otherwise authenticated release manifest obtained through the organization's existing trust channel. The vermagic string is a useful compatibility screen but its equality is not a complete proof of loadability. With symbol versioning or multiple custom kernel configurations, the build policy must also preserve the expected ABI and module version information. Do not publish certificate details or internal module-store paths.

## Cold boot one drained and authorized canary

Keep the previous approved kernel/image ready as rollback. Only the normal platform provisioning process should boot the canary; this guide does not modify boot entries, enroll keys, sign modules, unload a running driver or change kernel parameters. Confirm ordinary build prerequisites first. After boot, collect the identity in the approved maintenance window.

```bash
uname -r
cat /proc/sys/kernel/tainted
[ ! -r /proc/config.gz ] || \
  zcat /proc/config.gz | grep -E '^CONFIG_(MODULE_SIG|MODULE_SIG_FORCE|MODVERSIONS)='
if [ -r "/boot/config-$(uname -r)" ]; then
  grep -E '^CONFIG_(MODULE_SIG|MODULE_SIG_FORCE|MODVERSIONS)=' \
    "/boot/config-$(uname -r)"
fi
cat /proc/cmdline
```

The full command line can contain operational identifiers or configuration secrets; keep it private and redact before sharing. Compare the actual configuration and security policy with the declared release. Built-in config and /boot file availability vary. Confirm expected drivers through the vendor-supported device inventory and corresponding logs, then execute a known-answer local GPU computation and a small RDMA or fabric workload where relevant. Preserve the job and device errors alongside the reference output. A GPU listed by an inventory utility is not proof of a valid compute or distributed application result.

## Interpret taint without overreacting to expected drivers

Linux 6.12 documents bit 12 (4096) as externally built module presence and bit 13 (8192) as unsigned module loading; bit 0 identifies proprietary module presence. Taint persists after unloading a module. The absence of these bits alone is not proof of a trusted module or a complete readiness test.

The following pure Python example was executed locally with synthetic masks and policy booleans. It is an acceptance decision helper, not a cryptographic verification tool.

```python
def gate(mask, trust_and_abi_observed, workload_valid):
    if mask & (1 << 13):
        return "HOLD: unsigned-module taint"
    if not trust_and_abi_observed:
        return "HOLD: no trust/ABI evidence"
    if not workload_valid:
        return "HOLD: no valid workload"
    return "REVIEW: approved taint policy and release"

for case in [(4096, True, True), (12288, True, True),
             (0, False, True), (0, True, False)]:
    print(case, gate(*case))
```

The local decision fixture returned:

~~~text
(4096, True, True) REVIEW: approved taint policy and release
(12288, True, True) HOLD: unsigned-module taint
(0, False, True) HOLD: no trust/ABI evidence
(0, True, False) HOLD: no valid workload
~~~

The first state still requires review of all taint reasons and the declared policy for the specific vendor driver. A warning, machine-check or other previously tainted condition must be investigated separately. The booleans describe required independent observations, not data a module information utility provides.

Before multiplying this image across a fleet, require a successful fresh boot, expected kernel and module set, unchanged policy, valid computational output and known rollback. If the canary fails, retain the diagnostic evidence and restore the previous approved image only through the maintenance workflow. An image that works merely after a manual security-policy exception is not the same release.

Related: [BCM image drift release validation](/writing/bcm-image-drift-release-validation/) and [Redfish firmware rollout admission gates](/writing/redfish-firmware-rollout-slurm-admission-gates/).
