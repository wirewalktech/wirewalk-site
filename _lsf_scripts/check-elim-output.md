---
layout: script
title: "Validate the output of an LSF elim before installing it"
seo_title: "Validate the output of an LSF elim before installing it"
description: "LSF admin utility in Python that runs an elim for a few reports and checks each line against the load update format LIM expects, flagging common mistakes."
summary: "An elim with a malformed report line is ignored without much explanation, and the resource simply never appears in lsload. This tool runs the elim the way MELIM does and checks every line it prints."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: admin-utilities
category_title: "Admin utilities"
kind_label: "LSF admin utility"
code_language: python
filename: "check-elim-output.py"
download: /assets/lsf-scripts/check-elim-output.py
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["test lsf elim", "lsf elim output format", "lsf elim not showing in lsload", "debug elim script"]
related:
  - { slug: run-esub-locally, title: "Test an LSF esub from the command line without bsub" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
---
{% raw %}
## What it does

- Starts the elim with LSF_RESOURCES and LSF_MASTER set as given on the command line.
- Reads the requested number of report lines with a timeout and checks each: a count followed by that many name and numeric value pairs.
- Prints each line with a verdict, warns about reports less than 15 seconds apart, and stops the elim.

## The script

[Download check-elim-output.py](/assets/lsf-scripts/check-elim-output.py){: .download-link} 116 lines, Python 3.

```python
#!/usr/bin/env python3
# check-elim-output.py - Validate the output of an LSF elim before installing it
#
# An elim with a malformed report line is ignored without much explanation,
# and the resource simply never appears in lsload. This tool runs the elim the
# way MELIM does and checks every line it prints.
#
# Kind: LSF admin utility
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import re
import select
import signal
import subprocess
import sys
import time

# ---------------------------------------------------------------- CONFIG
# Seconds to wait for each report line.
LINE_TIMEOUT = 120
# Reports closer together than this many seconds draw a warning.
MIN_INTERVAL = 15
# ------------------------------------------------------------ END CONFIG

LINE = re.compile(r"^(\d+)((?: \S+ \S+)*) ?$")


def check(line):
    if not line.endswith("\n"):
        return "no newline at end of report"
    m = LINE.match(line[:-1])
    if not m:
        return "not in the form: COUNT name value [name value ...]"
    pairs = m.group(2).split()
    if int(m.group(1)) * 2 != len(pairs):
        return "count says %s indices but %d name/value pairs follow" % (
            m.group(1), len(pairs) // 2)
    for name, value in zip(pairs[0::2], pairs[1::2]):
        try:
            float(value)
        except ValueError:
            return "value for %s is not numeric: %s" % (name, value)
    return None


def read_line(fd, buf, timeout):
    """One line from fd, "" at end of file, None on timeout. Reads the pipe
    directly so a line already received is never hidden in a stdio buffer."""
    deadline = time.time() + timeout
    while b"\n" not in buf[0]:
        left = deadline - time.time()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            return None
        chunk = os.read(fd, 4096)
        if not chunk:
            rest, buf[0] = buf[0], b""
            return rest.decode("ascii", "replace")
        buf[0] += chunk
    line, _, buf[0] = buf[0].partition(b"\n")
    return line.decode("ascii", "replace") + "\n"


def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ELIM [reports=2] [LSF_RESOURCES='a b'] "
                         "[LSF_MASTER=Y|N]\n" % argv[0])
        return 2
    want = 2
    env = dict(os.environ)
    for arg in argv[2:]:
        if arg.startswith("reports="):
            want = int(arg.split("=", 1)[1])
        elif "=" in arg:
            name, value = arg.split("=", 1)
            env[name] = value
    try:
        proc = subprocess.Popen([argv[1]], env=env, stdout=subprocess.PIPE,
                                bufsize=0, start_new_session=True)
    except OSError as exc:
        sys.stderr.write("cannot run %s: %s\n" % (argv[1], exc))
        return 2
    bad, last, buf = 0, None, [b""]
    try:
        for _ in range(want):
            line = read_line(proc.stdout.fileno(), buf, LINE_TIMEOUT)
            if line is None:
                print("FAIL no report within %d seconds" % LINE_TIMEOUT)
                bad += 1
                break
            if line == "":
                status = proc.wait()
                print("elim exited with status %s%s" % (
                    status, " (ELIM_ABORT_VALUE: not needed on this host)"
                    if status == 97 else ""))
                if status != 97:
                    bad += 1
                break
            now = time.time()
            problem = check(line)
            print("%s %s%s" % ("FAIL" if problem else "ok  ", line.rstrip("\n"),
                                "   <- " + problem if problem else ""))
            bad += 1 if problem else 0
            if last is not None and now - last < MIN_INTERVAL:
                print("warn reports %.0f s apart; LIM forwards load every 15 s"
                      % (now - last))
            last = now
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LINE_TIMEOUT` | `120` | Seconds to wait for each report line. |
| `MIN_INTERVAL` | `15` | Reports closer together than this many seconds draw a warning. |

## Install

```
cp check-elim-output.py /usr/local/bin/lsf-elim-check && chmod 755 /usr/local/bin/lsf-elim-check
lsf-elim-check $LSF_SERVERDIR/elim.scratch reports=2 LSF_RESOURCES="scratch_free"
```

## How it was checked

Not run on a live LSF cluster. python3 -m py_compile, then 6 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- String and Boolean external resources are not reported by an elim loop in this form, so only numeric values are accepted here.
- The value 97 for ELIM_ABORT_VALUE is the documented default; if your LIM sets another value, an aborting elim is reported as a failure.

{% endraw %}
