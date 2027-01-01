#!/usr/bin/env python3
# core-hours-by-account.py - Report PBS core-hours by account from accounting logs
#
# The accounting directory has one file per day of semicolon and key=value
# records. This tool reads the E records from the files you name and prints
# usage totals by the field you choose.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import re
import sys

# ---------------------------------------------------------------- CONFIG
# Default grouping field: account, project, user, group or queue.
GROUP_BY = 'account'
# Label for records without the grouping field.
UNKNOWN = '(none)'
# ------------------------------------------------------------ END CONFIG


PAIR = re.compile(r'(\S+?)=("(?:[^"\\]|\\.)*"|\S*)')


def seconds(hms):
    parts = [int(p) for p in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def main(argv):
    args = argv[1:]
    group_by = GROUP_BY
    if len(args) >= 2 and args[0] == "--by":
        group_by, args = args[1], args[2:]
    if not args:
        sys.stderr.write("usage: %s [--by account|project|user|group|queue] "
                         "ACCOUNTING_FILE...\n" % argv[0])
        return 2
    totals = {}
    for path in args:
        try:
            fh = open(path, errors="replace")
        except (IOError, OSError) as exc:
            sys.stderr.write("skipping %s: %s\n" % (path, exc))
            continue
        with fh:
            for line in fh:
                fields = line.rstrip("\n").split(";", 3)
                if len(fields) < 4 or fields[1] != "E":
                    continue
                rec = dict((k, v.strip('"')) for k, v in PAIR.findall(fields[3]))
                try:
                    ncpus = int(rec.get("Resource_List.ncpus", 1))
                    used = seconds(rec.get("resources_used.walltime", "0"))
                except ValueError:
                    continue
                key = rec.get(group_by) or UNKNOWN
                entry = totals.setdefault(key, [0, 0.0])
                entry[0] += 1
                entry[1] += ncpus * used / 3600.0
    print("%-24s %8s %14s" % (group_by, "jobs", "core-hours"))
    for key, (jobs, hours) in sorted(totals.items(), key=lambda kv: -kv[1][1]):
        print("%-24s %8d %14.1f" % (key, jobs, hours))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
