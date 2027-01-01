#!/usr/bin/env python3
# require-license-rusage.py - Add missing license reservations to LSF jobs
#
# A job that starts without a license seat either fails at once or sits on its
# hosts waiting. If the job reserves the license as a resource, LSF starts it
# only when a seat is free.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import re
import sys

# ---------------------------------------------------------------- CONFIG
# Map of command name to [license resource, seats per job].
LICENSE_MAP = {'fluent': ['lic_fluent', 1], 'abaqus': ['lic_abaqus', 5]}
# Add the reservation automatically instead of rejecting.
AUTO_ADD = True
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


def reject(msg):
    """Reject the job. An aborting esub must not write to the modify files."""
    sys.stderr.write(msg + "\n")
    sys.exit(int(os.environ.get("LSB_SUB_ABORT_VALUE", "97")))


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
    words = parms.get("LSB_SUB_COMMAND_LINE", "").split()
    if not words:
        return
    command = os.path.basename(words[0])
    if command not in LICENSE_MAP:
        return
    resource, seats = LICENSE_MAP[command]
    resreq = parms.get("LSB_SUB_RES_REQ", "")
    if re.search(r"rusage\[[^\]]*\b%s\s*=" % re.escape(resource), resreq):
        return
    if not AUTO_ADD:
        reject('Jobs running %s must reserve a license: add -R "rusage[%s=%d]"'
               % (command, resource, seats))
    if "||" in resreq or "{" in resreq:
        reject('Cannot add the %s license to an alternative or compound -R '
               'string; add rusage[%s=%d] yourself.' % (command, resource, seats))
    if "rusage[" in resreq:
        new = resreq.replace("rusage[", "rusage[%s=%d:" % (resource, seats), 1)
    else:
        new = (resreq + " " if resreq else "") + "rusage[%s=%d]" % (resource, seats)
    modify("LSB_SUB_RES_REQ", new)


if __name__ == "__main__":
    main()
