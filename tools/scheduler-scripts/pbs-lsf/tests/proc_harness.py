"""Run a standalone script (LSF esub/elim/pre-exec/..., or a PBS admin
utility) in a fabricated environment and report what it did."""
import copy
import os
import re
import select
import shutil
import signal
import subprocess
import tempfile

ABORT = 97


def _sub(v, tmp):
    if isinstance(v, str):
        return v.replace("{tmp}", tmp)
    if isinstance(v, list):
        return [_sub(x, tmp) for x in v]
    if isinstance(v, dict):
        return {_sub(k, tmp): _sub(x, tmp) for k, x in v.items()}
    return v


def _kv(path):
    out = {}
    if os.path.exists(path):
        for line in open(path):
            if "=" in line:
                k, v = line.rstrip("\n").split("=", 1)
                if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                    v = v[1:-1]
                out[k] = v
    return out


def run_case(script_path, language, mode, case):
    tmp = tempfile.mkdtemp(prefix="proccase_")
    case = _sub(copy.deepcopy(case), tmp)
    src = open(script_path).read()
    marker = "END CONFIG\n"
    assert marker in src, "no CONFIG block"
    over = ""
    for k, v in case.get("cfg", {}).items():
        if language == "python":
            assert ("\n%s = " % k) in src, "unknown knob %s" % k
            over += "%s = %r\n" % (k, v)
        else:
            assert ("\n%s=" % k) in src, "unknown knob %s" % k
            over += "%s='%s'\n" % (k, str(v).replace("'", "'\\''"))
    src = src.replace(marker, marker + over, 1)
    script = os.path.join(tmp, os.path.basename(script_path))
    with open(script, "w") as fh:
        fh.write(src)
    os.chmod(script, 0o755)
    os.makedirs(os.path.join(tmp, "bin"))
    for name, body in case.get("stubs", {}).items():
        p = os.path.join(tmp, "bin", name)
        with open(p, "w") as fh:
            fh.write("#!/bin/bash\n" + body + "\n")
        os.chmod(p, 0o755)
    for path, content in case.get("files", {}).items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(content)
    for d in case.get("dirs", []):
        os.makedirs(d, exist_ok=True)
    env = {"PATH": os.path.join(tmp, "bin") + ":/usr/local/bin:/usr/bin:/bin",
           "HOME": tmp, "USER": "alice", "LOGNAME": "alice", "TMPDIR": tmp,
           "TZ": "UTC"}
    parm = os.path.join(tmp, "parm")
    modf = os.path.join(tmp, "modify")
    envf = os.path.join(tmp, "modify_env")
    if "parm" in case:
        with open(parm, "w") as fh:
            for k, v in case["parm"].items():
                fh.write('%s=%s\n' % (k, v if v in ("Y", "N") or
                                      str(v).isdigit() else '"%s"' % v))
        env.update(LSB_SUB_PARM_FILE=parm, LSB_SUB_MODIFY_FILE=modf,
                   LSB_SUB_MODIFY_ENVFILE=envf,
                   LSB_SUB_ABORT_VALUE=str(ABORT))
    env.update({k: str(v) for k, v in case.get("env", {}).items()})
    interp = ["bash"] if language == "bash" else ["python3"]
    cmd = interp + [script] + [str(a) for a in case.get("args", [])]
    problems = []
    if mode == "elim":
        env.setdefault("ELIM_ABORT_VALUE", str(ABORT))
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True,
                                cwd=tmp, start_new_session=True)
        line = ""
        r, _, _ = select.select([proc.stdout], [], [], 20)
        if r:
            line = proc.stdout.readline()
        if case.get("expect_exit") == "abort":
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        rc = proc.poll()
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
        err = proc.stderr.read()
        out = line
        if case.get("expect_exit") == "abort":
            if rc != ABORT:
                problems.append("elim exit %r, expected ELIM_ABORT_VALUE"
                                % rc)
        else:
            m = re.match(r"^(\d+)((?: \S+ \S+)*)\n$", line)
            if not m:
                problems.append("bad load update line %r (stderr %r)"
                                % (line, err[-300:]))
            else:
                pairs = m.group(2).split()
                if int(m.group(1)) * 2 != len(pairs):
                    problems.append("count does not match pairs: %r" % line)
                got = dict(zip(pairs[0::2], pairs[1::2]))
                for k, v in case.get("indices", {}).items():
                    if k not in got:
                        problems.append("index %s missing in %r" % (k, line))
                    elif v is not None and str(v) != got[k]:
                        problems.append("index %s=%s, expected %s"
                                        % (k, got[k], v))
                if "only" in case and sorted(got) != sorted(case["only"]):
                    problems.append("indices %s, expected exactly %s"
                                    % (sorted(got), sorted(case["only"])))
    else:
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True,
                               cwd=case.get("cwd", tmp), timeout=30,
                               input=case.get("stdin", ""))
            rc, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            rc, out, err = -999, "", "timeout"
        want = case.get("expect_exit", 0)
        if want == "abort":
            want = ABORT
        if want == "nonzero":
            if rc == 0:
                problems.append("exit 0, expected nonzero")
        elif rc != want:
            problems.append("exit %r, expected %r (stderr %r)"
                            % (rc, want, err[-400:]))
        mod, emod = _kv(modf), _kv(envf)
        if case.get("expect_exit") == "abort" and (mod or emod):
            problems.append("aborting esub wrote to modify files: %r %r"
                            % (mod, emod))
        for k, v in case.get("modify", {}).items():
            if mod.get(k) != str(v):
                problems.append("modify %s=%r, expected %r"
                                % (k, mod.get(k), v))
        if case.get("no_modify") and mod:
            problems.append("unexpected modify file content %r" % mod)
        for k, v in case.get("envmod", {}).items():
            if emod.get(k) != str(v):
                problems.append("env modify %s=%r, expected %r"
                                % (k, emod.get(k), v))
        if "stderr" in case and not re.search(case["stderr"], err, re.I):
            problems.append("stderr %r does not match %r"
                            % (err[-300:], case["stderr"]))
        if "stdout" in case and not re.search(case["stdout"], out, re.I | re.S):
            problems.append("stdout %r does not match %r"
                            % (out[-400:], case["stdout"]))
        ns = {"rc": rc, "out": out, "err": err, "mod": mod, "emod": emod,
              "tmp": tmp, "os": os, "re": re,
              "read": lambda p: open(p).read() if os.path.exists(p) else ""}
        for chk in case.get("check", []):
            try:
                if not eval(chk, ns):
                    problems.append("check failed: %s (out=%r err=%r)"
                                    % (chk, out[-200:], err[-200:]))
            except Exception as exc:
                problems.append("check raised %r: %s" % (exc, chk))
    shutil.rmtree(tmp, ignore_errors=True)
    return problems
