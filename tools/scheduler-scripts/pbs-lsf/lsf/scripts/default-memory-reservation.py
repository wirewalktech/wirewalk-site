#!/usr/bin/env python3
# default-memory-reservation.py - Add a default memory reservation to LSF jobs
#
# Users who only think in cores submit jobs that reserve no memory, and LSF
# then packs them onto hosts as if they used none. This esub gives each such
# job a per-slot share of host memory.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import re
import sys

# ---------------------------------------------------------------- CONFIG
# Memory to reserve per slot, in the unit rusage[mem=] uses on your cluster
# (MB unless LSF_UNIT_FOR_LIMITS says otherwise).
MB_PER_SLOT = 3800
# True if your lsb.params makes rusage[mem] a per-task amount; the value is
# then not multiplied by the slot count.
PER_SLOT_RESERVATION = False
# ------------------------------------------------------------ END CONFIG


def read_parms():
    """Parse $LSB_SUB_PARM_FILE (option_name=value lines) into a dict."""
    parms = {}
    path = os.environ.get("LSB_SUB_PARM_FILE", "")
    if path and os.path.isfile(path):
        with open(path) as fh:
            for line in fh:
                if "=" not in line:
                    continue
                key, val = line.rstrip("\n").split("=", 1)
                if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                    val = val[1:-1]
                parms[key] = val
    return parms


def modify(name, value):
    """Change one bsub option for this job."""
    value = str(value)
    bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
    with open(os.environ["LSB_SUB_MODIFY_FILE"], "a") as fh:
        fh.write(('%s=%s\n' if bare else '%s="%s"\n') % (name, value))


def is_bmod(parms):
    """bmod and brestart pass only the options being changed."""
    return parms.get("LSB_SUB_MODIFY") == "Y" or parms.get("LSB_SUB_RESTART") == "Y"


def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    resreq = parms.get("LSB_SUB_RES_REQ", "")
    if re.search(r"rusage\[([^\]]*[^a-z_])?mem\s*=", resreq):
        return
    if "||" in resreq or "{" in resreq:
        return  # alternative or compound strings: leave to the user
    slots = parms.get("LSB_SUB_NUM_PROCESSORS", "1")
    slots = int(slots) if slots.isdigit() else 1
    mem = MB_PER_SLOT if PER_SLOT_RESERVATION else MB_PER_SLOT * slots
    if "rusage[" in resreq:
        new = resreq.replace("rusage[", "rusage[mem=%d:" % mem, 1)
    else:
        new = (resreq + " " if resreq else "") + "rusage[mem=%d]" % mem
    modify("LSB_SUB_RES_REQ", new)


if __name__ == "__main__":
    main()
