#!/usr/bin/env python3
# check-allocation-balance.py - Reject LSF jobs that exceed the project's allocation
#
# Without a balance check a project can queue far more work than it has hours
# for and discover it only in the quarterly report. This esub compares each
# job's maximum cost with the remaining balance.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import json
import os
import sys

# ---------------------------------------------------------------- CONFIG
# JSON object mapping project to remaining core-hours, readable by all users.
LEDGER_FILE = '/shared/lsf/site/allocations.json'
# Accept jobs whose project is not in the ledger.
UNKNOWN_PROJECT_OK = False
# Accept jobs when the ledger cannot be read.
FAIL_OPEN = True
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


def is_bmod(parms):
    """bmod and brestart pass only the options being changed."""
    return parms.get("LSB_SUB_MODIFY") == "Y" or parms.get("LSB_SUB_RESTART") == "Y"


def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    project = parms.get("LSB_SUB_PROJECT_NAME", "")
    limit = parms.get("LSB_SUB_RLIMIT_RUN", "")
    if not project or not limit.isdigit():
        return  # other esubs require these; nothing to price
    try:
        with open(LEDGER_FILE) as fh:
            ledger = json.load(fh)
    except (IOError, OSError, ValueError):
        if FAIL_OPEN:
            return
        reject("Allocation data is unavailable; try again later.")
    if project not in ledger:
        if UNKNOWN_PROJECT_OK:
            return
        reject("Project '%s' has no allocation." % project)
    slots = parms.get("LSB_SUB_MAX_NUM_PROCESSORS") or \
        parms.get("LSB_SUB_NUM_PROCESSORS") or "1"
    slots = int(slots) if slots.isdigit() else 1
    cost = slots * int(limit) / 3600.0
    left = float(ledger[project])
    if cost > left:
        reject("This job could use %.0f core-hours but project '%s' has %.0f "
               "left. Request less time or fewer slots." % (cost, project, left))


if __name__ == "__main__":
    main()
