#!/usr/bin/env python3
# license-count-for-server-dyn-res.py - Report free FlexLM licenses to the PBS scheduler
#
# The PBS scheduler can query a script each cycle for the current value of a
# resource. This one asks the FlexLM server how many seats of a feature are
# free and prints that number, minus an optional reserve for users outside
# PBS.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import re
import subprocess
import sys

# ---------------------------------------------------------------- CONFIG
# Path to lmutil.
LMUTIL = '/opt/flexlm/bin/lmutil'
# port@host of the license server.
LICENSE_SERVER = '27000@licserver'
# Seats to keep back for interactive users outside PBS.
RESERVE = 0
# Seconds to wait for lmutil.
TIMEOUT = 10
# ------------------------------------------------------------ END CONFIG


def free_seats(feature):
    try:
        out = subprocess.run([LMUTIL, "lmstat", "-c", LICENSE_SERVER, "-f", feature],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=TIMEOUT, universal_newlines=True).stdout
    except Exception:
        return 0
    m = re.search(r"Users of %s:\s+\(Total of (\d+) licenses? issued;\s+"
                  r"Total of (\d+) licenses? in use\)" % re.escape(feature), out)
    if not m:
        return 0
    return max(int(m.group(1)) - int(m.group(2)) - RESERVE, 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.stderr.write("usage: %s FEATURE\n" % sys.argv[0])
        sys.exit(2)
    print(free_seats(sys.argv[1]))
