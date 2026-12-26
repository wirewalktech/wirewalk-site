---
title: "Six shell idioms that quietly corrupt a data pipeline"
category: Operations
tags: ["Bash", "Shell Scripting", "Linux", "Debugging", "Data Pipelines", "Automation", "IFS"]
summary: >-
  Each of these is valid shell that runs without error and produces a wrong
  answer: an empty field separator that looks like a newline, a grep that prints
  zero and fails, and an environment change discarded by a pipe.
date: "2026-09-02"
last_reviewed: "2026-10-17"
series: "HPC and AI infrastructure engineering"
seo_title: "Bash Data Pipeline Failures: Quoting, Pipes and Exit Status"
description: "Find Bash data-pipeline failures involving command substitution, SSH quoting, grep exit status, subshell environments and process matching."
---

The shell bugs that cost real time are not syntax errors. They are constructs that parse, run,
exit zero, and return something subtly wrong — so the failure surfaces three steps downstream as
bad data rather than as an error.

The six cases below show where a valid shell command can quietly corrupt the next stage's input.

## 1. `IFS=$(printf '\n')` is an empty IFS

The intent is to split a manifest on newlines only, so that paths containing spaces survive. The result splits on nothing.

{% include terminal-figure.html key="shell-idioms-that-corrupt-a-data-pipeline" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
IFS=$(printf '\n')      # IFS is now the EMPTY STRING
for path in $(cat manifest.txt); do ...; done
```

</details>

Command substitution strips **trailing newlines**, and a newline is all that `printf '\n'` prints.
`$(printf '\n')` is therefore `""`. With an empty `IFS`, the shell performs no field splitting at
all: the loop runs once, with the entire manifest in `$path`.

Downstream, every lookup keyed on `$path` misses, so a comparison script reports every object
missing — a dramatic, alarming, completely wrong result from a script with no errors in it.

```bash
IFS=$'\n'               # correct
```

The tab version of the same idiom, `IFS=$(printf '\t')`, does produce a tab, because only
trailing newlines are stripped. Relying on which characters survive a command substitution is
the fragile part; `$'...'` states the separator outright.

With a caveat that produced the follow-on bug: `$'\n'` contains a single quote character in its
*source form*, so embedding it inside a single-quoted remote command terminates the quoting:

```bash
ssh host 'IFS=$'\n'; for path in ...'      # the wrapper quote closes early
```

Workarounds exist (`$'\''` gymnastics, double quotes with escaping), and all of them are harder
to read than the thing that actually works: put the script in a file, copy it over, run it.

```bash
scp -q parse.sh host:/tmp/ && ssh host 'bash /tmp/parse.sh'
```

A useful habit for any loop over separated input — assert the split happened:

```bash
[ -n "$value" ] || { echo "field split failed on: $key" >&2; exit 1; }
```

## 2. `grep -c` prints `0` and exits non-zero

`grep -c` counts matches. With no matches it prints `0` **and exits 1**, because grep's exit
status reports whether anything matched, not whether the count succeeded.

So the defensive idiom produces two lines:

```bash
n=$(grep -c pattern file || echo 0)     # n is "0\n0" when there are no matches
[ "$n" -gt 0 ] && ...                   # integer expression expected
```

The `|| echo 0` fires *in addition to* grep's own `0`. Then an arithmetic test on a two-line
string fails with a syntax error, or worse, a `case` or string comparison silently takes the
wrong branch.

```bash
n=$(grep -c pattern file); n=${n:-0}    # grep already printed 0
# or
n=$(grep -c pattern file || true)
```

Same family: `wc -l < file` on a file with no trailing newline undercounts by one, and
`grep -q` is the right tool whenever you only need the boolean.

## 3. A pipe creates a subshell, and environment changes die in it

Any command whose effect is to modify the current shell's environment is lost when it runs in a
pipeline, because each element of a pipeline is a subshell.

This is how a module system gets wrongly accused:

```bash
module load gcc/13 | head -5        # loads in a subshell; PATH change discarded
gcc --version                       # still the system gcc
```

The conclusion drawn from that transcript — "the module is broken, it gives the wrong compiler"
— is wrong, and the test is what produced it. `module` is a shell function; piping it discards
exactly the thing it exists to do.

```bash
module load gcc/13
gcc --version
```

The same rule bites `read` in the famous form:

```bash
cat file | while read -r l; do n=$((n+1)); done
echo "$n"                 # empty: the loop ran in a subshell
while read -r l; do n=$((n+1)); done < file      # correct
```

And `shopt -s lastpipe` only helps in non-interactive shells with job control off, which is not
a thing to rely on in a script someone else will read.

## 4. `pgrep -f` matches the process doing the matching

`pgrep -f` matches against the full command line — including the command line of the shell that
is running your script, if the pattern appears in it.

```bash
pgrep -f "verify_objects" | xargs -r kill       # may include this very script
```

The script's own `bash /path/verify_objects.sh` contains the pattern. A kill list built this way
can include the session you are typing in. The symptom is a script that terminates itself
part-way through, intermittently, depending on how it was invoked.

```bash
pgrep -x -f "/usr/bin/python3 /opt/verify/worker.py" | grep -vx "$$"
# better: match the real binary, and exclude self explicitly
pgrep -f "$PATTERN" | grep -vx "$$" | grep -vx "$PPID"
```

Better still: have the workers write a PID file, or run them under a systemd scope and let
`systemctl kill` do it. String-matching process lists is a last resort.

## 5. `set -e` does not survive a pipeline, a subshell, or a condition

Three exemptions that make `set -e` much weaker than people assume:

```bash
set -e
false | tee out            # exit status is tee's: zero. Script continues.
f() { false; }; f || true  # the || suppresses it, as intended
if grep -q x file; then     # no exit here either, correctly
```

`set -o pipefail` fixes the first. The general point is that `set -euo pipefail` is a good
default and not a guarantee; anywhere the result matters, check it.

```bash
set -euo pipefail
mmapplypolicy ... -f "$OUT" || exit 1
[ -s "$OUT" ] || { echo "policy produced no records" >&2; exit 1; }   # the real check
```

That last line is the pattern worth taking away: tools that exit zero having done nothing are
common, and the only reliable test is on the artefact.

## 6. Locale makes `sort` and `comm` disagree between hosts

`comm` requires both inputs sorted the same way, and `sort` honours `LC_COLLATE`. Collect a list
from two machines with different locale settings and `comm` produces nonsense — most visibly, the
same line appearing in both "only in A" and "only in B", which is logically impossible and is
the tell.

```bash
ssh a 'find ... | sort' > a.txt      # sorted under a's locale
ssh b 'find ... | sort' > b.txt      # ... and b's
comm -23 a.txt b.txt                 # unreliable

LC_ALL=C sort -u a.txt > a.s; LC_ALL=C sort -u b.txt > b.s
LC_ALL=C comm -23 a.s b.s            # deterministic
```

Pin `LC_ALL=C` for any comparison, and re-sort locally rather than trusting remote sort order.

## Try it

Four of the six fit in a script that touches nothing. Save this as `/tmp/idioms.sh` and run `bash /tmp/idioms.sh`:

```bash
a=$(printf '\n'); b=$'\n'
printf 'substituted IFS: %d chars, literal: %d chars\n' "${#a}" "${#b}"
n=$(printf 'x\n' | grep -c nomatch || echo 0)
printf 'count is: [%s]\n' "$n"
n=0; printf '1\n2\n3\n' | while read -r l; do n=$((n+1)); done
printf 'lines counted after the pipe: %s\n' "$n"
false | cat; printf 'pipeline status: %s\n' "$?"
```

Output from bash 5.2:

```text
substituted IFS: 0 chars, literal: 1 chars
count is: [0
0]
lines counted after the pipe: 0
pipeline status: 0
```

An empty separator, a two-line count, a lost counter and a failure reported as success: none of them raised an error, and the script itself exits zero.

## Symptom against cause

| Symptom | Cause |
|---|---|
| Loop runs once with the whole input in one variable | `IFS` set from `$(printf '\n')` — it is empty |
| "integer expression expected" on a count | `grep -c` printed 0 and `\|\| echo 0` printed another |
| Environment change has no effect | Ran inside a pipeline or subshell |
| Script kills itself | `pgrep -f` matched its own command line |
| Failure reported as success | Pipeline exit status, no `pipefail` |
| A line is "only in A" and "only in B" | Inputs sorted under different locales |
| Tool exits 0, output empty | Nothing asserted on the artefact |

For each important step, check the row count, field split or output file as well as the command's exit status. These examples pass through the shell successfully; the mistake becomes visible only when the resulting data is inspected.
