#!/usr/bin/env python3
# pending-reasons-summary.py - Summarize why PBS jobs are waiting
#
# With thousands of queued jobs, reading comments one job at a time does not
# show the pattern. This tool collapses the scheduler's comments into a ranked
# list of reasons with job and core counts.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import json
import re
import subprocess
import sys

# ---------------------------------------------------------------- CONFIG
# Path to qstat.
QSTAT = '/opt/pbs/bin/qstat'
# Number of reasons to print.
TOP = 15
# ------------------------------------------------------------ END CONFIG


def load(argv):
    if len(argv) > 1:
        with open(argv[1]) as fh:
            return json.load(fh)
    out = subprocess.run([QSTAT, "-f", "-F", "json"], stdout=subprocess.PIPE,
                         universal_newlines=True, timeout=300).stdout
    return json.loads(out)


def main(argv):
    try:
        data = load(argv)
    except Exception as exc:
        sys.stderr.write("cannot read job data: %s\n" % exc)
        return 1
    reasons = {}
    for jid, job in data.get("Jobs", {}).items():
        if job.get("job_state") != "Q":
            continue
        comment = re.sub(r"\d+", "N", str(job.get("comment", "(no comment yet)")))
        ncpus = int(job.get("Resource_List", {}).get("ncpus", 0) or 0)
        entry = reasons.setdefault(comment, [0, 0, jid])
        entry[0] += 1
        entry[1] += ncpus
    if not reasons:
        print("no queued jobs")
        return 0
    print("%6s %8s  %-18s %s" % ("jobs", "cores", "example", "reason"))
    ranked = sorted(reasons.items(), key=lambda kv: -kv[1][0])[:TOP]
    for comment, (count, cores, example) in ranked:
        print("%6d %8d  %-18s %s" % (count, cores, example, comment))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
