#!/usr/bin/env python3
# run-esub-locally.py - Test an LSF esub from the command line without bsub
#
# Debugging an esub by submitting real jobs is slow and fills the queue with
# test jobs. This tool fakes what bsub gives an esub, a parameter file and the
# three environment variables, and shows what the esub decided.
#
# Kind: LSF admin utility
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import subprocess
import sys
import tempfile

# ---------------------------------------------------------------- CONFIG
# Value passed as LSB_SUB_ABORT_VALUE.
ABORT_VALUE = 97
# ------------------------------------------------------------ END CONFIG

def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ESUB [NAME=value ...]\n"
                         "example: %s ./esub.maxrun LSB_SUB_QUEUE=short "
                         "LSB_SUB_RLIMIT_RUN=36000\n" % (argv[0], argv[0]))
        return 2
    esub = argv[1]
    work = tempfile.mkdtemp(prefix="esubtest_")
    parm = os.path.join(work, "parm")
    modify = os.path.join(work, "modify")
    envfile = os.path.join(work, "modify_env")
    with open(parm, "w") as fh:
        for arg in argv[2:]:
            if "=" not in arg:
                sys.stderr.write("ignoring argument without '=': %s\n" % arg)
                continue
            name, value = arg.split("=", 1)
            bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
            fh.write(("%s=%s\n" if bare else '%s="%s"\n') % (name, value))
    env = dict(os.environ, LSB_SUB_PARM_FILE=parm, LSB_SUB_MODIFY_FILE=modify,
               LSB_SUB_MODIFY_ENVFILE=envfile,
               LSB_SUB_ABORT_VALUE=str(ABORT_VALUE))
    try:
        proc = subprocess.run([esub], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)
    except OSError as exc:
        sys.stderr.write("cannot run %s: %s\n" % (esub, exc))
        return 2
    rejected = proc.returncode == ABORT_VALUE
    print("verdict : %s (exit %d)" % ("REJECT" if rejected else "accept",
                                      proc.returncode))
    if proc.stderr.strip():
        print("message : " + proc.stderr.strip().replace("\n", "\n          "))
    if proc.stdout.strip():
        print("stdout  : (passed to eexec) " + proc.stdout.strip())
    for label, path in (("options ", modify), ("env     ", envfile)):
        if os.path.exists(path) and os.path.getsize(path):
            with open(path) as fh:
                for line in fh:
                    print("%s: %s" % (label, line.rstrip("\n")))
            if rejected:
                print("WARNING : the esub rejected the job but wrote to a modify file")
    for path in (parm, modify, envfile):
        if os.path.exists(path):
            os.unlink(path)
    os.rmdir(work)
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
