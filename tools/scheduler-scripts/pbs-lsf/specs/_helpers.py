# Helper snippets pasted into generated scripts (each script stays standalone).
RL = '''
def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None
'''
QN = '''
def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""
'''
SEL = '''
def _chunks(job):
    """Return [(count, {resource: value}), ...] parsed from the select spec."""
    sel = _rl(job, "select")
    out = []
    if sel is None:
        return out
    for part in str(sel).split("+"):
        fields = part.split(":")
        count = 1
        if fields and fields[0].isdigit():
            count = int(fields.pop(0))
        out.append((count, dict(f.split("=", 1) for f in fields if "=" in f)))
    return out
'''
TOT = '''
def _total(job, name, per_chunk_default=0):
    """Job-wide total of an integer resource: from select when present,
    otherwise from the job-wide Resource_List value."""
    chunks = _chunks(job)
    if chunks:
        return sum(n * int(r.get(name, per_chunk_default)) for n, r in chunks)
    val = _rl(job, name)
    return int(val) if val is not None else 0
'''
MEMKB = '''
def _total_mem_kb(job):
    """Job-wide memory request in kb, or None if no memory was requested."""
    chunks = _chunks(job)
    vals = [(n, r["mem"]) for n, r in chunks if "mem" in r]
    if vals:
        return sum(n * pbs.size_to_kbytes(pbs.size(v)) for n, v in vals)
    mem = _rl(job, "mem")
    return pbs.size_to_kbytes(mem) if mem is not None else None
'''
SYSREQ = '''
def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")
'''
RUN = '''
def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)
'''
OWNER = '''
def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]
'''
OFFLINE = '''
def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))
'''
