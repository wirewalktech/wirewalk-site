JOBTAG = '''# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi
'''
JSON_ESC = '''# Escape a string for use inside a JSON string literal.
json_escape() {
    printf '%s' "$1" | sed -e 's/\\\\/\\\\\\\\/g' -e 's/"/\\\\"/g' | tr -d '\\n\\r\\t'
}
'''
ROOT_NOTE = ["# lsf.sudoers: this script needs root, so pre- and post-exec must run as root",
             "LSB_PRE_POST_EXEC_USER=root"]

SCRIPTS = [
dict(
    slug="log-submissions-as-json", app="sublog", kind="epsub", language="bash",
    title="Log every LSF submission, accepted or failed, to syslog",
    description="LSF epsub that writes one JSON record per bsub call to syslog with the job ID, final queue, error number and the main requested options.",
    category="audit-notify",
    summary="lsb.events records jobs that were accepted, in a format that needs a parser, and nothing about submissions that failed. An epsub runs after every submission attempt and knows the outcome, so it can log both.",
    how=["Reads the job ID, final queue and error number that LSF passes to an epsub.",
         "Reads project, slots, run limit and job name from the submission parameter file.",
         "Sends one JSON line to syslog through logger, tagged so it can be filtered."],
    config=[("TAG", "lsf-submit", "syslog tag."),
            ("FACILITY", "local3.info", "syslog facility.priority."),
            ("LOGGER", "logger", "logger command (a full path if it is not on PATH).")],
    prelude=True,
    body=JSON_ESC + '''
job_id=${LSB_SUB_JOB_ID:--1}
record=$(printf '{"user":"%s","host":"%s","job_id":%s,"queue":"%s","err":%s,"project":"%s","slots":"%s","run_limit_s":"%s","name":"%s"}' \\
    "$(json_escape "$(id -un)")" "$(json_escape "$(hostname)")" \\
    "${job_id:--1}" "$(json_escape "${LSB_SUB_JOB_QUEUE:-}")" "${LSB_SUB_JOB_ERR:-0}" \\
    "$(json_escape "$(parm LSB_SUB_PROJECT_NAME)")" \\
    "$(json_escape "$(parm LSB_SUB_NUM_PROCESSORS)")" \\
    "$(json_escape "$(parm LSB_SUB_RLIMIT_RUN)")" \\
    "$(json_escape "$(parm LSB_SUB_JOB_NAME)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
''',
    tests=[dict(name="accepted job", stubs={"logger": "echo \"$@\" >> {tmp}/syslog", "id": "echo alice", "hostname": "echo login01"}, parm={"LSB_SUB_PROJECT_NAME": "proj123", "LSB_SUB_NUM_PROCESSORS": 4, "LSB_SUB_JOB_NAME": "my \"job\""}, env={"LSB_SUB_JOB_ID": 4711, "LSB_SUB_JOB_QUEUE": "normal", "LSB_SUB_JOB_ERR": 0}, expect_exit=0,
                check=["'\"job_id\":4711' in read(tmp + '/syslog')", "'\"queue\":\"normal\"' in read(tmp + '/syslog')", "'my \\\\\"job\\\\\"' in read(tmp + '/syslog')", "'-t lsf-submit' in read(tmp + '/syslog')"]),
           dict(name="failed submission", stubs={"logger": "echo \"$@\" >> {tmp}/syslog", "id": "echo alice", "hostname": "echo login01"}, parm={}, env={"LSB_SUB_JOB_ID": -1, "LSB_SUB_JOB_ERR": 12}, expect_exit=0,
                check=["'\"job_id\":-1' in read(tmp + '/syslog')", "'\"err\":12' in read(tmp + '/syslog')"]),
           dict(name="logger missing", cfg={"LOGGER": "{tmp}/bin/nologger"}, parm={}, env={"LSB_SUB_JOB_ID": 1}, expect_exit=0)],
    caveats=["An epsub runs as the submitting user on the submission host, so the log is only as trustworthy as that host. It complements lsb.events; it does not replace it.",
             "Forward the syslog facility from the login hosts to your log server."],
    keywords=["lsf epsub example", "lsf log job submissions", "lsf failed submission log", "lsf LSB_SUB_JOB_ID epsub"],
    related=["print-submission-summary", "write-job-end-record", "audit-job-start-eexec"],
),
dict(
    slug="print-submission-summary", app="subinfo", kind="epsub", language="bash",
    title="Tell LSF users where their job actually went",
    description="LSF epsub that prints a short summary after bsub: the final queue, including changes made by esubs, and the run limit and slots the job was queued with.",
    category="audit-notify",
    summary="When esubs route jobs and fill in defaults, what is queued is not what the user typed. A one-line summary after submission shows the final queue and limits, which saves a round of bjobs -l and support tickets.",
    how=["Does nothing for failed submissions, which bsub already reports.",
         "Compares the queue the user asked for with the final queue that LSF passes to the epsub.",
         "Prints one line with the job ID, queue, slots and run limit, and notes when the queue was changed."],
    config=[("QUIET_VAR", "SITE_SUBMIT_QUIET", "Users can set this environment variable to 1 to suppress the summary.")],
    prelude=True,
    body='''
job_id=${LSB_SUB_JOB_ID:--1}
[ "$job_id" = "-1" ] && exit 0
eval "quiet=\\${$QUIET_VAR:-0}"
# shellcheck disable=SC2154
[ "$quiet" = 1 ] && exit 0
asked=$(parm LSB_SUB_QUEUE)
final=${LSB_SUB_JOB_QUEUE:-$asked}
slots=$(parm LSB_SUB_NUM_PROCESSORS)
limit=$(parm LSB_SUB_RLIMIT_RUN)
line="Job $job_id: queue ${final:-default}, ${slots:-1} slot(s)"
case "$limit" in
    ''|*[!0-9]*) line="$line, no run limit" ;;
    *) line="$line, run limit $((limit / 60)) min" ;;
esac
if [ -n "$asked" ] && [ -n "$final" ] && [ "$asked" != "$final" ]; then
    line="$line (queue changed from $asked by site policy)"
fi
echo "$line" >&2
exit 0
''',
    tests=[dict(name="summary", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_NUM_PROCESSORS": 8, "LSB_SUB_RLIMIT_RUN": 7200}, env={"LSB_SUB_JOB_ID": 4711, "LSB_SUB_JOB_QUEUE": "normal"}, expect_exit=0, stderr=r"Job 4711: queue normal, 8 slot\(s\), run limit 120 min$"),
           dict(name="queue changed", parm={"LSB_SUB_QUEUE": "auto"}, env={"LSB_SUB_JOB_ID": 4712, "LSB_SUB_JOB_QUEUE": "short"}, expect_exit=0, stderr="queue changed from auto"),
           dict(name="failed submission silent", parm={}, env={"LSB_SUB_JOB_ID": -1}, expect_exit=0, check=["err == ''"]),
           dict(name="quiet", parm={}, env={"LSB_SUB_JOB_ID": 5, "SITE_SUBMIT_QUIET": 1}, expect_exit=0, check=["err == ''"])],
    caveats=["The parameter file an epsub sees is a separate copy; whether it reflects values changed by esubs is not stated in the documentation, so the queue comparison relies on the final queue variable, and slots and run limit may show the values as typed."],
    keywords=["lsf epsub print message", "lsf show final queue after bsub", "lsf esub changed my queue", "lsf submission summary"],
    related=["log-submissions-as-json", "route-by-run-limit", "default-run-limit-by-queue"],
),
dict(
    slug="audit-job-start-eexec", kind="eexec", language="bash",
    title="Log LSF job starts on the execution host with eexec",
    description="LSF eexec that writes a syslog line on each execution host when a job starts there, with job ID, user, queue and process ID, for host-side audit trails.",
    category="audit-notify",
    summary="Security teams ask which user ran what on a host at a given time, and want the answer from the host's own logs rather than from the scheduler. An eexec runs on the execution host for every job and can write that record locally.",
    how=["Reads the execution stage from LS_EXEC_T and acts only on START.",
         "Collects the job ID, array index, user, queue and the process ID LSF passes in LS_JOBPID.",
         "Writes one line to syslog through logger and always exits 0 so the job is not affected."],
    config=[("TAG", "lsf-exec", "syslog tag."),
            ("FACILITY", "authpriv.info", "syslog facility.priority."),
            ("LOGGER", "logger", "logger command (a full path if it is not on PATH).")],
    body='''
# Data written by an esub arrives on standard input; this eexec does not use
# it, but it must be drained.
cat > /dev/null
[ "${LS_EXEC_T:-}" = "START" ] || exit 0
"$LOGGER" -t "$TAG" -p "$FACILITY" -- \\
    "job=${LSB_JOBID:-none} index=${LSB_JOBINDEX:-0} user=$(id -un)" \\
    "queue=${LSB_QUEUE:-none} pid=${LS_JOBPID:-0} name=${LSB_JOBNAME:-}" 2>/dev/null
exit 0
''',
    tests=[dict(name="start logged", stubs={"logger": "echo \"$@\" >> {tmp}/syslog", "id": "echo alice"}, env={"LS_EXEC_T": "START", "LSB_JOBID": 4711, "LSB_QUEUE": "normal", "LS_JOBPID": 999}, expect_exit=0, check=["'job=4711 index=0 user=alice' in read(tmp + '/syslog')", "'pid=999' in read(tmp + '/syslog')"]),
           dict(name="end ignored", stubs={"logger": "echo \"$@\" >> {tmp}/syslog"}, env={"LS_EXEC_T": "END", "LSB_JOBID": 4711}, expect_exit=0, check=["read(tmp + '/syslog') == ''"]),
           dict(name="logger missing", cfg={"LOGGER": "{tmp}/bin/none"}, env={"LS_EXEC_T": "START"}, expect_exit=0)],
    caveats=["There can be only one eexec per cluster and it runs for every job and remote task, so keep it fast. Merge this logic into an existing eexec if you have one.",
             "The documentation read for this collection does not state which account runs eexec; check on your version before relying on it for anything privileged."],
    keywords=["lsf eexec example", "lsf audit job start host", "lsf LS_EXEC_T", "lsf who ran job on host syslog"],
    related=["log-submissions-as-json", "write-job-end-record", "save-job-script-copy"],
),
dict(
    slug="create-job-scratch-dir", kind="pre-exec", language="bash",
    title="Create a per-job scratch directory in an LSF pre-exec",
    description="LSF queue-level pre-exec script that creates a private scratch directory named after the job ID before the job starts and requeues the job if it cannot.",
    category="node-setup-cleanup",
    summary="Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns. A directory per job keeps runs apart and makes cleanup a single delete in the post-exec.",
    how=["Builds the path SCRATCH_ROOT/user/jobid, with the array index appended for array elements.",
         "Creates it with mode 0700.",
         "Exits non-zero when creation fails, which makes LSF requeue the job for another host."],
    config=[("SCRATCH_ROOT", "/scratch/local", "Host-local directory that holds per-user, per-job directories. Users need write access to their own subdirectory or the root must be mode 1777.")],
    body=JOBTAG + '''
dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
umask 077    # the per-user parent and the job directory are both private
if ! mkdir -p "$dir" 2>/dev/null; then
    echo "pre-exec: cannot create $dir on $(hostname)" >&2
    exit 1
fi
exit 0
''',
    tests=[dict(name="created", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, dirs=["{tmp}/scr"], stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711, "LSB_JOBINDEX": 0}, expect_exit=0, check=["os.path.isdir(tmp + '/scr/alice/4711')", "oct(os.stat(tmp + '/scr/alice/4711').st_mode)[-3:] == '700'"]),
           dict(name="array element", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, dirs=["{tmp}/scr"], stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711, "LSB_JOBINDEX": 7}, expect_exit=0, check=["os.path.isdir(tmp + '/scr/alice/4711.7')"]),
           dict(name="cannot create", cfg={"SCRATCH_ROOT": "/proc/nonexistent"}, stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711}, expect_exit=1)],
    install_extra=["# The job finds its directory as /scratch/local/$USER/$LSB_JOBID (plus .$LSB_JOBINDEX for arrays).",
                   "# A pre-exec cannot export variables into the job; set the path in a job starter if you want one."],
    caveats=["PRE_EXEC runs on the first execution host only. For multi-host jobs use HOST_PRE_EXEC so every host gets the directory.",
             "Pre-exec output goes to /dev/null, so the error text is only visible if you redirect it in the script."],
    keywords=["lsf per job scratch directory", "lsf PRE_EXEC mkdir scratch", "lsf pre-exec example", "lsf local scratch per job"],
    related=["remove-job-scratch-dir", "scratch-free-space-elim", "check-filesystems-pre-exec"],
),
dict(
    slug="remove-job-scratch-dir", kind="post-exec", language="bash",
    title="Remove the per-job scratch directory in an LSF post-exec",
    description="LSF queue-level post-exec script that deletes the job's private scratch directory after the job ends, with guards against removing the wrong path.",
    category="node-setup-cleanup",
    summary="Local scratch fills within days if job directories are not removed, and the next job then fails for lack of space. This post-exec removes each job's directory when the job leaves the host.",
    how=["Rebuilds the same path the pre-exec created from the user name, job ID and array index.",
         "Refuses to act unless the path is a real directory below SCRATCH_ROOT and not a symbolic link.",
         "Removes the tree; keeps it when the job failed and KEEP_ON_FAILURE is 1, or when the job was requeued."],
    config=[("SCRATCH_ROOT", "/scratch/local", "Host-local directory that holds per-user, per-job directories."),
            ("KEEP_ON_FAILURE", 0, "Set to 1 to keep the directory when the job exited non-zero.")],
    body=JOBTAG + '''
[ -n "${LSB_JOBID:-}" ] || exit 0
dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
[ -d "$dir" ] && [ ! -L "$dir" ] || exit 0
case "$dir" in "$SCRATCH_ROOT"/*/*) ;; *) exit 0 ;; esac
# A requeued job will run again and may be given the same host.
[ -n "${LSB_JOBPEND:-}" ] && exit 0
if [ "$KEEP_ON_FAILURE" = 1 ] && [ "${LSB_JOBEXIT_STAT:-0}" != "0" ]; then
    exit 0
fi
rm -rf -- "$dir"
exit 0
''',
    tests=[dict(name="removed", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, files={"{tmp}/scr/alice/4711/data/x": "1", "{tmp}/scr/alice/4712/y": "1"}, stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 0}, expect_exit=0, check=["not os.path.exists(tmp + '/scr/alice/4711')", "os.path.exists(tmp + '/scr/alice/4712/y')"]),
           dict(name="kept on failure", cfg={"SCRATCH_ROOT": "{tmp}/scr", "KEEP_ON_FAILURE": 1}, files={"{tmp}/scr/alice/4711/x": "1"}, stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 256}, expect_exit=0, check=["os.path.exists(tmp + '/scr/alice/4711/x')"]),
           dict(name="requeued job kept", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, files={"{tmp}/scr/alice/4711/x": "1"}, stubs={"id": "echo alice"}, env={"LSB_JOBID": 4711, "LSB_JOBPEND": 1}, expect_exit=0, check=["os.path.exists(tmp + '/scr/alice/4711/x')"]),
           dict(name="no job id", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, files={"{tmp}/scr/alice/unknown/x": "1"}, stubs={"id": "echo alice"}, expect_exit=0, check=["os.path.exists(tmp + '/scr/alice/unknown/x')"])],
    caveats=["POST_EXEC runs on the first execution host only; use HOST_POST_EXEC for multi-host jobs.",
             "If the execution host crashes, the post-exec never runs. Add a periodic sweep for old directories."],
    keywords=["lsf POST_EXEC clean scratch", "lsf delete job scratch", "lsf post-exec example", "lsf local disk full after jobs"],
    related=["create-job-scratch-dir", "clean-user-files-in-tmp", "scratch-free-space-elim"],
),
dict(
    slug="kill-stray-job-processes", kind="host post-exec", language="bash",
    title="Kill processes an LSF job left behind on its hosts",
    description="LSF host-based post-exec script that finds processes still carrying the ended job's LSB_JOBID in their environment and kills them on every execution host.",
    category="node-setup-cleanup",
    summary="Daemonized helpers and detached MPI ranks can outlive the job that started them and take CPU and memory from the next job on the host. This post-exec removes what still belongs to the job that just ended.",
    how=["Scans /proc for processes and reads each one's environment.",
         "Keeps those whose LSB_JOBID equals the ended job, skipping its own process tree.",
         "Sends SIGKILL to each, or only lists them when DRY_RUN is 1."],
    config=[("PROC", "/proc", "Location of procfs."),
            ("DRY_RUN", 0, "Set to 1 to log what would be killed without killing it."),
            ("LOG_FILE", "/var/log/lsf_stray_kill.log", "Where kills are recorded on each host.")],
    body='''
[ -n "${LSB_JOBID:-}" ] || exit 0
killed=""
for envfile in "$PROC"/[0-9]*/environ; do
    [ -r "$envfile" ] || continue
    pid=${envfile%/environ}
    pid=${pid##*/}
    [ "$pid" = "$$" ] || [ "$pid" = "$PPID" ] && continue
    if tr '\\0' '\\n' < "$envfile" 2>/dev/null | grep -qx "LSB_JOBID=$LSB_JOBID"; then
        killed="$killed $pid"
        [ "$DRY_RUN" = 1 ] || kill -KILL "$pid" 2>/dev/null
    fi
done
if [ -n "$killed" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') job $LSB_JOBID on $(hostname): leftover pids$killed (dry_run=$DRY_RUN)" \\
        >> "$LOG_FILE" 2>/dev/null
fi
exit 0
''',
    tests=[dict(name="finds leftovers (dry run)", cfg={"PROC": "{tmp}/proc", "DRY_RUN": 1, "LOG_FILE": "{tmp}/log"}, files={"{tmp}/proc/9001/environ": "A=1\0LSB_JOBID=4711\0", "{tmp}/proc/9002/environ": "LSB_JOBID=47110\0", "{tmp}/proc/9003/environ": "XLSB_JOBID=4711\0"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["'leftover pids 9001 (dry_run=1)' in read(tmp + '/log')", "'9002' not in read(tmp + '/log')", "'9003' not in read(tmp + '/log')"]),
           dict(name="nothing left", cfg={"PROC": "{tmp}/proc", "DRY_RUN": 1, "LOG_FILE": "{tmp}/log"}, files={"{tmp}/proc/9002/environ": "LSB_JOBID=5\0"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["read(tmp + '/log') == ''"]),
           dict(name="no job id", cfg={"PROC": "{tmp}/proc", "DRY_RUN": 1, "LOG_FILE": "{tmp}/log"}, files={"{tmp}/proc/9001/environ": "LSB_JOBID=\0"}, expect_exit=0, check=["read(tmp + '/log') == ''"])],
    install_extra=ROOT_NOTE,
    caveats=["Reading other users' /proc/PID/environ needs root, hence the lsf.sudoers setting. Without it the script only sees the job owner's processes, which is usually enough.",
             "Processes that clear their environment are not found; cgroup-based process tracking in LSF is the dependable mechanism."],
    keywords=["lsf kill leftover processes", "lsf HOST_POST_EXEC cleanup", "lsf orphan processes after job", "lsf host dirty after job"],
    related=["kill-leftover-gpu-processes", "clean-user-files-in-tmp", "remove-job-scratch-dir"],
),
dict(
    slug="clean-user-files-in-tmp", kind="host post-exec", language="bash",
    title="Clean a user's /tmp and /dev/shm files after LSF jobs",
    description="LSF host-based post-exec script that removes the job owner's files from /tmp and /dev/shm on each execution host once that user has no processes left.",
    category="node-setup-cleanup",
    summary="Files left in /dev/shm use memory until the host reboots, and /tmp fills until jobs fail. This post-exec clears a user's files when their last process on the host is gone, so other jobs of the same user are not disturbed.",
    how=["Takes the job owner from the job environment and skips system accounts.",
         "Does nothing if the user still has a process on the host.",
         "Deletes files and directories owned by that user directly under each directory in CLEAN_DIRS."],
    config=[("CLEAN_DIRS", "/tmp /dev/shm /var/tmp", "Space-separated directories to clean."),
            ("MIN_UID", 1000, "Never clean files of users below this UID."),
            ("PGREP", "pgrep", "pgrep command.")],
    body='''
user=${USER:-$(id -un)}
uid=$(id -u "$user" 2>/dev/null) || exit 0
[ "$uid" -ge "$MIN_UID" ] || exit 0
# Other processes of this user (another job, an ssh session): leave files alone.
others=$("$PGREP" -u "$uid" 2>/dev/null | grep -vx -e "$$" -e "$PPID" | head -n 1)
[ -n "$others" ] && exit 0
for top in $CLEAN_DIRS; do
    [ -d "$top" ] || continue
    find "$top" -mindepth 1 -maxdepth 1 -user "$uid" -exec rm -rf -- {} + 2>/dev/null
done
exit 0
''',
    tests=[dict(name="cleaned", cfg={"CLEAN_DIRS": "{tmp}/shm", "MIN_UID": 0}, files={"{tmp}/shm/a": "1", "{tmp}/shm/d/b": "1"}, stubs={"pgrep": "exit 1"}, env={"USER": "root"}, expect_exit=0, check=["os.listdir(tmp + '/shm') == []"]),
           dict(name="user still active", cfg={"CLEAN_DIRS": "{tmp}/shm", "MIN_UID": 0}, files={"{tmp}/shm/a": "1"}, stubs={"pgrep": "echo 1"}, env={"USER": "root"}, expect_exit=0, check=["os.path.exists(tmp + '/shm/a')"]),
           dict(name="system user skipped", cfg={"CLEAN_DIRS": "{tmp}/shm"}, files={"{tmp}/shm/a": "1"}, stubs={"pgrep": "exit 1"}, env={"USER": "root"}, expect_exit=0, check=["os.path.exists(tmp + '/shm/a')"])],
    install_extra=["# Works as the job owner (default) because it only removes that user's files.",
                   "# If pre- and post-exec run as root on your cluster, check that USER still names the job owner."],
    caveats=["The job owner is taken from USER in the job environment. When post-exec runs as root through lsf.sudoers, confirm which variable carries the owner on your version before enabling.",
             "A user logged in over ssh counts as active, so their files stay."],
    keywords=["lsf clean /dev/shm after job", "lsf post-exec clean tmp", "lsf host memory used by shm", "lsf tmp full"],
    related=["remove-job-scratch-dir", "kill-stray-job-processes", "drop-page-cache-post-exec"],
),
dict(
    slug="drop-page-cache-post-exec", kind="host post-exec", language="bash",
    title="Drop the page cache after exclusive LSF jobs",
    description="LSF host-based post-exec script that syncs and drops the Linux page cache after jobs in exclusive queues, so the next job starts with clean memory.",
    category="node-setup-cleanup",
    summary="After an I/O-heavy job most of a host's memory is page cache, spread unevenly across NUMA nodes, and the next job gets remote memory and runs slower. Dropping the cache between exclusive jobs removes that variation.",
    how=["Acts only when the job's queue is in EXCLUSIVE_QUEUES, where no other job shares the host.",
         "Runs sync, then writes DROP_VALUE to the kernel's drop_caches file.",
         "Exits 0 whatever happens, so a failure never affects job completion."],
    config=[("EXCLUSIVE_QUEUES", "wholehost benchmark", "Space-separated queues whose jobs have hosts to themselves."),
            ("DROP_FILE", "/proc/sys/vm/drop_caches", "Kernel control file."),
            ("DROP_VALUE", 3, "1 = page cache, 2 = dentries and inodes, 3 = both.")],
    body='''
case " $EXCLUSIVE_QUEUES " in
    *" ${LSB_QUEUE:-} "*) ;;
    *) exit 0 ;;
esac
[ -n "${LSB_QUEUE:-}" ] || exit 0
sync
echo "$DROP_VALUE" > "$DROP_FILE" 2>/dev/null
exit 0
''',
    tests=[dict(name="dropped", cfg={"DROP_FILE": "{tmp}/drop"}, env={"LSB_QUEUE": "wholehost"}, expect_exit=0, check=["read(tmp + '/drop') == '3\\n'"]),
           dict(name="shared queue skipped", cfg={"DROP_FILE": "{tmp}/drop"}, env={"LSB_QUEUE": "normal"}, expect_exit=0, check=["not os.path.exists(tmp + '/drop')"]),
           dict(name="no queue", cfg={"DROP_FILE": "{tmp}/drop"}, expect_exit=0, check=["not os.path.exists(tmp + '/drop')"])],
    install_extra=ROOT_NOTE,
    caveats=["On hosts shared between jobs this would slow everyone's I/O, which is why it is limited to exclusive queues.",
             "With a lot of dirty data the sync can take tens of seconds and delays the host becoming free."],
    keywords=["lsf drop caches post-exec", "lsf page cache between jobs", "lsf numa memory fragmentation", "lsf performance variation between runs"],
    related=["clean-user-files-in-tmp", "kill-stray-job-processes", "set-cpu-governor-pre-post"],
),
dict(
    slug="check-filesystems-pre-exec", kind="pre-exec", language="bash",
    title="Check required filesystems in an LSF pre-exec",
    description="LSF pre-exec script that verifies required mount points and the user's home directory on the execution host and requeues the job if any is missing.",
    category="health-checks",
    summary="A host that lost its shared filesystem accepts jobs and fails each one in seconds, draining the queue. This pre-exec tests the mounts first; when it fails, LSF puts the job back and tries another host.",
    how=["Checks that every path in REQUIRED_MOUNTS is a mount point.",
         "Optionally checks that the user's home directory exists and is writable.",
         "On failure, writes a marker file for the host-closing tool, and exits non-zero so the job is requeued."],
    config=[("REQUIRED_MOUNTS", "/home /scratch", "Space-separated paths that must be mount points."),
            ("CHECK_HOME", 1, "Also require a writable home directory."),
            ("MARKER_DIR", "/var/tmp/lsf_health", "Directory where a failure marker is left for a root-run health tool to act on. Must exist and be mode 1777.")],
    body='''
fail() {
    if [ -d "$MARKER_DIR" ]; then
        echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/fs_check_failed" 2>/dev/null
    fi
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
for path in $REQUIRED_MOUNTS; do
    mountpoint -q "$path" || fail "$path is not mounted"
done
if [ "$CHECK_HOME" = 1 ]; then
    home=${HOME:-}
    if [ -z "$home" ] || [ ! -d "$home" ] || [ ! -w "$home" ]; then
        fail "home directory ${home:-unset} is missing or not writable"
    fi
fi
exit 0
''',
    tests=[dict(name="all good", cfg={"REQUIRED_MOUNTS": "/", "MARKER_DIR": "{tmp}/h"}, dirs=["{tmp}/h"], expect_exit=0, check=["os.listdir(tmp + '/h') == []"]),
           dict(name="not mounted", cfg={"REQUIRED_MOUNTS": "{tmp}", "MARKER_DIR": "{tmp}/h"}, dirs=["{tmp}/h"], env={"LSB_JOBID": 4711}, expect_exit=1, stderr="is not mounted", check=["'job 4711' in read(tmp + '/h/fs_check_failed')"]),
           dict(name="home missing", cfg={"REQUIRED_MOUNTS": "/", "MARKER_DIR": "{tmp}/h"}, env={"HOME": "{tmp}/nohome"}, expect_exit=1, stderr="home directory")],
    caveats=["A pre-exec that fails on every host keeps the job circulating. Set LOCAL_MAX_PREEXEC_RETRY on the queue so a cluster-wide outage does not loop forever.",
             "The job owner cannot close a host; the marker file lets a root-run tool, such as the host-closing utility in this collection, do that."],
    keywords=["lsf check mount before job", "lsf pre-exec filesystem check", "lsf black hole host", "lsf requeue job bad host"],
    related=["check-gpus-pre-exec", "close-hosts-on-failed-health", "filesystem-mounted-elim"],
),
dict(
    slug="check-gpus-pre-exec", kind="pre-exec", language="bash",
    title="Check GPU health in an LSF pre-exec",
    description="LSF pre-exec script for GPU queues that runs nvidia-smi on the execution host and requeues the job if GPUs do not answer or report ECC errors.",
    category="health-checks",
    summary="A GPU that has fallen off the bus makes every job sent to that host fail in its first seconds, and LSF keeps sending more. This pre-exec tests the GPUs first and sends the job back to the queue when they are not usable.",
    how=["Runs nvidia-smi with a timeout and counts the GPUs that answer.",
         "Fails if the command errors, if fewer than MIN_GPUS answer, or if any GPU reports uncorrected ECC errors.",
         "On failure leaves a marker for the host-closing tool and exits non-zero so LSF requeues the job."],
    config=[("NVIDIA_SMI", "nvidia-smi", "nvidia-smi command."),
            ("MIN_GPUS", 1, "GPUs that must answer on the host."),
            ("TIMEOUT", 30, "Seconds to wait for nvidia-smi."),
            ("MARKER_DIR", "/var/tmp/lsf_health", "Directory where a failure marker is left. Must exist and be mode 1777.")],
    body='''
fail() {
    [ -d "$MARKER_DIR" ] && echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/gpu_check_failed" 2>/dev/null
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
out=$(timeout "$TIMEOUT" "$NVIDIA_SMI" \\
    --query-gpu=index,ecc.errors.uncorrected.volatile.total \\
    --format=csv,noheader,nounits 2>/dev/null) || fail "nvidia-smi failed"
count=$(printf '%s\\n' "$out" | grep -c '^[0-9]')
[ "$count" -ge "$MIN_GPUS" ] || fail "$count GPU(s) answer, $MIN_GPUS expected"
bad=$(printf '%s\\n' "$out" | awk -F', *' '$2 ~ /^[0-9]+$/ && $2 > 0 { print $1 }' | tr '\\n' ' ')
[ -z "$bad" ] || fail "uncorrected ECC errors on GPU(s) $bad"
exit 0
''',
    tests=[dict(name="healthy", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "MARKER_DIR": "{tmp}/h"}, dirs=["{tmp}/h"], stubs={"nvidia-smi": "echo '0, 0'; echo '1, [N/A]'"}, expect_exit=0, check=["os.listdir(tmp + '/h') == []"]),
           dict(name="smi fails", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "MARKER_DIR": "{tmp}/h"}, dirs=["{tmp}/h"], stubs={"nvidia-smi": "exit 9"}, expect_exit=1, stderr="nvidia-smi failed", check=["os.path.exists(tmp + '/h/gpu_check_failed')"]),
           dict(name="too few", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "MIN_GPUS": 4, "MARKER_DIR": "{tmp}/h"}, stubs={"nvidia-smi": "echo '0, 0'"}, expect_exit=1, stderr="1 GPU\\(s\\) answer, 4 expected"),
           dict(name="ecc", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "MARKER_DIR": "{tmp}/h"}, stubs={"nvidia-smi": "echo '0, 0'; echo '1, 7'"}, expect_exit=1, stderr="ECC errors on GPU\\(s\\) 1")],
    caveats=["The nvidia-smi query fields are standard ones but were not re-checked against NVIDIA documentation for this collection; run the command by hand on one of your hosts first.",
             "nvidia-smi can take several seconds on a loaded host, which is added to every job start in the queue."],
    keywords=["lsf gpu health check", "lsf pre-exec nvidia-smi", "lsf requeue job gpu failure", "lsf bad gpu host"],
    related=["check-filesystems-pre-exec", "gpu-health-elim", "close-hosts-on-failed-health"],
),
dict(
    slug="save-job-script-copy", kind="pre-exec", language="bash",
    title="Keep a copy of every LSF job script",
    description="LSF pre-exec script that copies the job file LSF created for the job into a per-user archive directory before the job runs, named by job ID.",
    category="audit-notify",
    summary="When a user asks why a job from last month behaved differently, the script they submitted has usually been edited since. Keeping the job file as it was at run time answers the question.",
    how=["Reads the path of the job file from LSB_JOBFILENAME.",
         "Copies it to ARCHIVE_ROOT/user/jobid, creating the user's directory on first use.",
         "Always exits 0: failing to archive must not stop or requeue the job."],
    config=[("ARCHIVE_ROOT", "/shared/lsf/job_scripts", "Shared directory for archived job files. Users need to be able to create their own subdirectory (mode 1777), or pre-create one per user."),
            ("MAX_BYTES", 1048576, "Job files larger than this are not copied.")],
    body=JOBTAG + '''
src=${LSB_JOBFILENAME:-}
[ -n "$src" ] && [ -r "$src" ] || exit 0
size=$(wc -c < "$src" 2>/dev/null || echo 0)
[ "$size" -le "$MAX_BYTES" ] || exit 0
dest="$ARCHIVE_ROOT/$(id -un)"
umask 077
mkdir -p "$dest" 2>/dev/null || exit 0
cp -p -- "$src" "$dest/$job_tag" 2>/dev/null
exit 0
''',
    tests=[dict(name="archived", cfg={"ARCHIVE_ROOT": "{tmp}/arch"}, dirs=["{tmp}/arch"], files={"{tmp}/jobfile": "#!/bin/sh\n./solver\n"}, stubs={"id": "echo alice"}, env={"LSB_JOBFILENAME": "{tmp}/jobfile", "LSB_JOBID": 4711}, expect_exit=0, check=["'./solver' in read(tmp + '/arch/alice/4711')"]),
           dict(name="too large", cfg={"ARCHIVE_ROOT": "{tmp}/arch", "MAX_BYTES": 5}, dirs=["{tmp}/arch"], files={"{tmp}/jobfile": "0123456789"}, stubs={"id": "echo alice"}, env={"LSB_JOBFILENAME": "{tmp}/jobfile", "LSB_JOBID": 4711}, expect_exit=0, check=["not os.path.exists(tmp + '/arch/alice/4711')"]),
           dict(name="no job file", cfg={"ARCHIVE_ROOT": "{tmp}/arch"}, dirs=["{tmp}/arch"], env={"LSB_JOBID": 4711}, expect_exit=0, check=["os.listdir(tmp + '/arch') == []"])],
    caveats=["The environment variable reference describes LSB_JOBFILENAME as the path to the batch job script file. Check on one host what that file contains on your version (the user's script, or an LSF wrapper around the command) before relying on the archive.",
             "The archive grows without bound; prune it by age."],
    keywords=["lsf save job script", "lsf archive submitted scripts", "lsf LSB_JOBFILENAME", "lsf what did the job run"],
    related=["write-job-end-record", "log-submissions-as-json", "audit-job-start-eexec"],
),
dict(
    slug="write-job-end-record", kind="post-exec", language="bash",
    title="Write a JSON record when each LSF job ends",
    description="LSF post-exec script that appends one JSON line per finished job with job ID, user, queue, hosts and exit status to syslog for dashboards and audits.",
    category="audit-notify",
    summary="lsb.acct holds everything about finished jobs in a positional format that needs a dedicated parser. A JSON line written as each job ends gives log platforms the basics with no parser at all.",
    how=["Collects job ID, array index, user, queue, project, slot count and host list from the post-exec environment.",
         "Adds the exit status LSF provides and whether the job is being requeued.",
         "Sends the record to syslog through logger."],
    config=[("TAG", "lsf-job-end", "syslog tag."),
            ("FACILITY", "local3.info", "syslog facility.priority."),
            ("LOGGER", "logger", "logger command.")],
    body=JSON_ESC + '''
record=$(printf '{"job_id":%s,"index":%s,"user":"%s","queue":"%s","project":"%s","slots":%s,"hosts":"%s","exit_stat":%s,"requeued":%s,"host":"%s"}' \\
    "${LSB_JOBID:-0}" "${LSB_JOBINDEX:-0}" "$(json_escape "$(id -un)")" \\
    "$(json_escape "${LSB_QUEUE:-}")" "$(json_escape "${LSB_PROJECT_NAME:-}")" \\
    "${LSB_DJOB_NUMPROC:-1}" "$(json_escape "${LSB_MCPU_HOSTS:-}")" \\
    "${LSB_JOBEXIT_STAT:-0}" "$([ -n "${LSB_JOBPEND:-}" ] && echo true || echo false)" \\
    "$(json_escape "$(hostname)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
''',
    tests=[dict(name="record", stubs={"logger": "echo \"$@\" >> {tmp}/syslog", "id": "echo alice", "hostname": "echo node001"}, env={"LSB_JOBID": 4711, "LSB_JOBINDEX": 3, "LSB_QUEUE": "normal", "LSB_MCPU_HOSTS": "node001 4 node002 4", "LSB_DJOB_NUMPROC": 8, "LSB_JOBEXIT_STAT": 256}, expect_exit=0,
                check=["'\"job_id\":4711,\"index\":3,\"user\":\"alice\"' in read(tmp + '/syslog')", "'\"hosts\":\"node001 4 node002 4\"' in read(tmp + '/syslog')", "'\"exit_stat\":256,\"requeued\":false' in read(tmp + '/syslog')"]),
           dict(name="requeued", stubs={"logger": "echo \"$@\" >> {tmp}/syslog"}, env={"LSB_JOBID": 1, "LSB_JOBPEND": 1}, expect_exit=0, check=["'\"requeued\":true' in read(tmp + '/syslog')"]),
           dict(name="logger missing", cfg={"LOGGER": "{tmp}/bin/none"}, env={"LSB_JOBID": 1}, expect_exit=0)],
    caveats=["LSB_JOBEXIT_STAT is recorded as LSF provides it. On many versions that is the raw wait status, where a normal exit code is the value divided by 256; confirm on yours before charting it.",
             "Resource usage is not available to a post-exec; take CPU time and memory from lsb.acct or bacct."],
    keywords=["lsf job end json", "lsf POST_EXEC logging", "lsf LSB_JOBEXIT_STAT", "lsf job accounting to syslog"],
    related=["log-submissions-as-json", "mail-admin-on-job-failure", "save-job-script-copy"],
),
dict(
    slug="mail-admin-on-job-failure", kind="post-exec", language="bash",
    title="Mail LSF admins when jobs end with chosen exit codes",
    description="LSF post-exec script that mails the administrators when a job ends with one of a list of exit codes that indicate infrastructure faults, rate-limited.",
    category="audit-notify",
    summary="Some exit codes point at the platform rather than the user's program: a wrapper that could not reach the license server, a filesystem error, a bus error. Hearing about the first one beats finding a hundred failed jobs in the morning.",
    how=["Converts the exit status LSF provides into an exit code, handling both raw wait status and plain codes.",
         "Checks the code against WATCH_CODES.",
         "Mails a short report through sendmail, at most once per host in any MIN_INTERVAL seconds."],
    config=[("WATCH_CODES", "75 99 135", "Space-separated exit codes that should raise a mail."),
            ("MAIL_TO", "hpc-admins@example.org", "Recipient."),
            ("SENDMAIL", "/usr/sbin/sendmail", "sendmail binary."),
            ("MIN_INTERVAL", 600, "Seconds between mails from one host."),
            ("STAMP_FILE", "/var/tmp/lsf_failure_mail.stamp", "Per-host file holding the time of the last mail.")],
    body='''
stat=${LSB_JOBEXIT_STAT:-0}
case "$stat" in ''|*[!0-9]*) exit 0 ;; esac
code=$stat
# A raw wait status carries the exit code in the high byte.
[ "$stat" -gt 255 ] && code=$((stat / 256))
case " $WATCH_CODES " in *" $code "*) ;; *) exit 0 ;; esac
now=$(date +%s)
last=$(cat "$STAMP_FILE" 2>/dev/null)
case "$last" in ''|*[!0-9]*) last=0 ;; esac
[ $((now - last)) -lt "$MIN_INTERVAL" ] && exit 0
echo "$now" > "$STAMP_FILE" 2>/dev/null
{
    echo "To: $MAIL_TO"
    echo "Subject: LSF job ${LSB_JOBID:-?} ended with exit code $code on $(hostname)"
    echo
    echo "job:    ${LSB_JOBID:-?} index ${LSB_JOBINDEX:-0}"
    echo "user:   $(id -un)"
    echo "queue:  ${LSB_QUEUE:-?}"
    echo "hosts:  ${LSB_MCPU_HOSTS:-?}"
    echo "status: $stat (exit code $code)"
} | "$SENDMAIL" -t 2>/dev/null
exit 0
''',
    tests=[dict(name="watched code mails", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STAMP_FILE": "{tmp}/stamp"}, stubs={"sendmail": "cat > {tmp}/mail", "hostname": "echo node001", "id": "echo alice", "date": "echo 1000000"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 25344, "LSB_QUEUE": "normal"}, expect_exit=0, check=["'exit code 99 on node001' in read(tmp + '/mail')", "read(tmp + '/stamp').strip() == '1000000'"]),
           dict(name="plain code form", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STAMP_FILE": "{tmp}/stamp"}, stubs={"sendmail": "cat > {tmp}/mail", "date": "echo 1000000"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 75}, expect_exit=0, check=["'exit code 75' in read(tmp + '/mail')"]),
           dict(name="ordinary failure ignored", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STAMP_FILE": "{tmp}/stamp"}, stubs={"sendmail": "cat > {tmp}/mail"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 256}, expect_exit=0, check=["not os.path.exists(tmp + '/mail')"]),
           dict(name="rate limited", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STAMP_FILE": "{tmp}/stamp"}, files={"{tmp}/stamp": "999900\n"}, stubs={"sendmail": "cat > {tmp}/mail", "date": "echo 1000000"}, env={"LSB_JOBID": 4711, "LSB_JOBEXIT_STAT": 99}, expect_exit=0, check=["not os.path.exists(tmp + '/mail')"])],
    caveats=["The exit codes are a site convention; nothing in LSF sets 75 or 99. REQUEUE_EXIT_VALUES in the queue is the place to make LSF retry such jobs.",
             "An exit code of 0 to 255 that arrives as a plain number cannot be told apart from a small raw wait status; on versions that pass the raw status, signals below 256 are treated as codes."],
    keywords=["lsf notify admin job failure", "lsf post-exec mail", "lsf exit code alert", "lsf REQUEUE_EXIT_VALUES notify"],
    related=["write-job-end-record", "check-filesystems-pre-exec", "close-hosts-on-failed-health"],
),
dict(
    slug="record-job-energy", kind="host pre-exec and post-exec", language="bash",
    title="Record CPU energy per LSF job with RAPL counters",
    description="LSF host-based pre-exec and post-exec script that reads RAPL package energy counters at job start and end and logs the joules each host spent on the job.",
    category="energy-power",
    summary="Energy per job is the basis for efficiency reports and energy-aware charging, and on Intel and AMD hosts the CPU packages already count it. This script takes the counter difference over the job's life on each host.",
    how=["Called with 'begin' from HOST_PRE_EXEC, it stores the sum of the package counters in a per-job state file.",
         "Called with 'end' from HOST_POST_EXEC, it reads the counters again and subtracts, correcting one counter wrap.",
         "Logs job ID, host and joules to syslog and removes the state file."],
    config=[("RAPL_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/energy_uj", "Package energy counters in microjoules."),
            ("RAPL_MAX_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj", "Counter ranges, used to correct wrap-around."),
            ("STATE_DIR", "/var/tmp/lsf_energy", "Per-host directory for start readings."),
            ("TAG", "lsf-energy", "syslog tag."),
            ("LOGGER", "logger", "logger command.")],
    body=JOBTAG + '''
sum_files() {
    total=0
    found=0
    # shellcheck disable=SC2086
    for f in $1; do
        [ -r "$f" ] || continue
        v=$(cat "$f" 2>/dev/null)
        case "$v" in ''|*[!0-9]*) continue ;; esac
        total=$((total + v))
        found=1
    done
    [ "$found" = 1 ] && echo "$total"
}
now=$(sum_files "$RAPL_GLOB")
[ -n "$now" ] || exit 0          # no RAPL on this host
state="$STATE_DIR/$job_tag"
case "${1:-}" in
    begin)
        mkdir -p "$STATE_DIR" 2>/dev/null
        echo "$now" > "$state" 2>/dev/null
        ;;
    end)
        start=$(cat "$state" 2>/dev/null)
        rm -f -- "$state"
        case "$start" in ''|*[!0-9]*) exit 0 ;; esac
        delta=$((now - start))
        if [ "$delta" -lt 0 ]; then
            span=$(sum_files "$RAPL_MAX_GLOB")
            delta=$((delta + ${span:-0}))
        fi
        "$LOGGER" -t "$TAG" -- "job=$job_tag host=$(hostname) user=$(id -un) joules=$((delta / 1000000))" 2>/dev/null
        ;;
    *)
        echo "usage: $0 begin|end" >&2
        exit 0
        ;;
esac
exit 0
''',
    install='''cp record-job-energy.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/record-job-energy.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_PRE_EXEC  = /shared/lsf/scripts/record-job-energy.sh begin
HOST_POST_EXEC = /shared/lsf/scripts/record-job-energy.sh end
badmin reconfig
# energy_uj is readable only by root on recent kernels; then also set in lsf.sudoers:
LSB_PRE_POST_EXEC_USER=root''',
    tests=[dict(name="begin stores", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "1000000000\n", "{tmp}/rapl1/energy_uj": "2000000000\n"}, args=["begin"], env={"LSB_JOBID": 4711}, expect_exit=0, check=["read(tmp + '/st/4711').strip() == '3000000000'"]),
           dict(name="end logs delta", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "4600000000\n", "{tmp}/st/4711": "1000000000\n"}, stubs={"logger": "echo \"$@\" >> {tmp}/syslog", "hostname": "echo node001", "id": "echo alice"}, args=["end"], env={"LSB_JOBID": 4711}, expect_exit=0, check=["'job=4711 host=node001 user=alice joules=3600' in read(tmp + '/syslog')", "not os.path.exists(tmp + '/st/4711')"]),
           dict(name="counter wrap", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "RAPL_MAX_GLOB": "{tmp}/rapl*/max_energy_range_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "100000000\n", "{tmp}/rapl0/max_energy_range_uj": "262143000000\n", "{tmp}/st/4711": "262000000000\n"}, stubs={"logger": "echo \"$@\" >> {tmp}/syslog"}, args=["end"], env={"LSB_JOBID": 4711}, expect_exit=0, check=["'joules=243' in read(tmp + '/syslog')"]),
           dict(name="no rapl", cfg={"RAPL_GLOB": "{tmp}/none*", "STATE_DIR": "{tmp}/st"}, args=["begin"], env={"LSB_JOBID": 4711}, expect_exit=0, check=["not os.path.exists(tmp + '/st')"])],
    caveats=["RAPL covers CPU packages (and DRAM on some servers), not GPUs, fans or power supply losses; treat the figure as a lower bound.",
             "On hosts shared between jobs the whole host's energy is attributed to each job that ran there. Use it for exclusive queues.",
             "A counter that wraps more than once during a very long job is undercounted."],
    keywords=["lsf job energy consumption", "lsf rapl pre-exec", "lsf energy accounting per job", "lsf HOST_PRE_EXEC HOST_POST_EXEC example"],
    related=["node-power-elim", "set-cpu-governor-pre-post", "write-job-end-record"],
),
dict(
    slug="set-cpu-governor-pre-post", kind="host pre-exec and post-exec", language="bash",
    title="Switch the CPU governor around exclusive LSF jobs",
    description="LSF host-based pre-exec and post-exec script that sets the cpufreq governor to performance while an exclusive job runs and to a power-saving one after.",
    category="energy-power",
    summary="Idle hosts waste power under the performance governor, and busy hosts lose speed under a power-saving one. Tying the governor to job start and end gives full speed for jobs and lower draw between them.",
    how=["Called with 'begin' from HOST_PRE_EXEC, writes BUSY_GOVERNOR to every CPU's scaling_governor file.",
         "Called with 'end' from HOST_POST_EXEC, writes IDLE_GOVERNOR back.",
         "Acts only for queues in EXCLUSIVE_QUEUES and never fails the job."],
    config=[("EXCLUSIVE_QUEUES", "wholehost benchmark", "Space-separated queues whose jobs have hosts to themselves."),
            ("BUSY_GOVERNOR", "performance", "Governor while a job runs."),
            ("IDLE_GOVERNOR", "powersave", "Governor when the host is idle."),
            ("GOVERNOR_GLOB", "/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor", "sysfs files to write.")],
    body='''
[ -n "${LSB_QUEUE:-}" ] || exit 0
case " $EXCLUSIVE_QUEUES " in *" $LSB_QUEUE "*) ;; *) exit 0 ;; esac
case "${1:-}" in
    begin) governor=$BUSY_GOVERNOR ;;
    end)   governor=$IDLE_GOVERNOR ;;
    *)     echo "usage: $0 begin|end" >&2; exit 0 ;;
esac
# shellcheck disable=SC2086
for f in $GOVERNOR_GLOB; do
    [ -w "$f" ] && echo "$governor" > "$f" 2>/dev/null
done
exit 0
''',
    install='''cp set-cpu-governor-pre-post.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/set-cpu-governor-pre-post.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_PRE_EXEC  = /shared/lsf/scripts/set-cpu-governor-pre-post.sh begin
HOST_POST_EXEC = /shared/lsf/scripts/set-cpu-governor-pre-post.sh end
badmin reconfig
# lsf.sudoers: writing the governor needs root
LSB_PRE_POST_EXEC_USER=root''',
    tests=[dict(name="begin", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "powersave\n", "{tmp}/cpu1/scaling_governor": "powersave\n"}, args=["begin"], env={"LSB_QUEUE": "wholehost"}, expect_exit=0, check=["read(tmp + '/cpu0/scaling_governor').strip() == 'performance'", "read(tmp + '/cpu1/scaling_governor').strip() == 'performance'"]),
           dict(name="end", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "performance\n"}, args=["end"], env={"LSB_QUEUE": "wholehost"}, expect_exit=0, check=["read(tmp + '/cpu0/scaling_governor').strip() == 'powersave'"]),
           dict(name="shared queue untouched", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "powersave\n"}, args=["begin"], env={"LSB_QUEUE": "normal"}, expect_exit=0, check=["read(tmp + '/cpu0/scaling_governor').strip() == 'powersave'"])],
    caveats=["Governor names depend on the cpufreq driver: intel_pstate offers performance and powersave only.",
             "LSF has its own energy-aware scheduling features for CPU frequency; use those if you are licensed for them rather than this script."],
    keywords=["lsf cpu governor", "lsf power saving idle hosts", "lsf cpufreq pre-exec", "lsf performance governor jobs"],
    related=["record-job-energy", "node-power-elim", "drop-page-cache-post-exec"],
),
dict(
    slug="remove-leftover-containers", kind="host post-exec", language="bash",
    title="Remove containers an LSF job left running",
    description="LSF host-based post-exec script that lists containers labeled with the ended job's ID through the docker or podman CLI and force-removes them.",
    category="containers",
    summary="Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after LSF has cleaned up the job's own processes. This post-exec removes them by label.",
    how=["Asks the container CLI for containers whose label matches the job ID.",
         "Force-removes each one found.",
         "Does nothing on hosts without the runtime and always exits 0."],
    config=[("RUNTIME", "docker", "Container CLI: docker or podman."),
            ("LABEL", "lsf_jobid", "Label your launch wrapper puts on containers, with the job ID as value.")],
    body=JOBTAG + '''
[ -n "${LSB_JOBID:-}" ] || exit 0
command -v "$RUNTIME" > /dev/null 2>&1 || exit 0
ids=$("$RUNTIME" ps -a -q --filter "label=$LABEL=$job_tag" 2>/dev/null) || exit 0
for id in $ids; do
    "$RUNTIME" rm -f "$id" > /dev/null 2>&1
done
exit 0
''',
    tests=[dict(name="removed", cfg={"RUNTIME": "{tmp}/bin/docker"}, stubs={"docker": "echo \"$@\" >> {tmp}/calls; if [ \"$1\" = ps ]; then echo abc123; echo def456; fi"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["'label=lsf_jobid=4711' in read(tmp + '/calls')", "'rm -f abc123' in read(tmp + '/calls')", "'rm -f def456' in read(tmp + '/calls')"]),
           dict(name="none", cfg={"RUNTIME": "{tmp}/bin/docker"}, stubs={"docker": "echo \"$@\" >> {tmp}/calls"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["'rm' not in read(tmp + '/calls')"]),
           dict(name="no runtime", cfg={"RUNTIME": "{tmp}/bin/missing"}, env={"LSB_JOBID": 4711}, expect_exit=0)],
    install_extra=ROOT_NOTE,
    caveats=["It only finds containers that carry the label, so whatever starts containers must add --label lsf_jobid=$LSB_JOBID.",
             "Containers that LSF itself launches through an application profile are tracked by LSF; this is for containers users start from job scripts."],
    keywords=["lsf docker container cleanup", "lsf podman leftover containers", "lsf post-exec remove containers", "lsf container still running after job"],
    related=["validate-container-image", "apptainer-job-starter", "kill-stray-job-processes"],
),
dict(
    slug="kill-leftover-gpu-processes", kind="host post-exec", language="bash",
    title="Kill an LSF job's leftover GPU processes",
    description="LSF host-based post-exec script that finds processes still holding GPU memory whose environment carries the ended job's ID and kills them.",
    category="gpu-policy",
    summary="Processes that detach from a job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory. This post-exec removes only the GPU processes that belong to the job that just ended.",
    how=["Lists the PIDs of compute processes on the GPUs with nvidia-smi.",
         "Reads each PID's environment and keeps those whose LSB_JOBID equals the ended job.",
         "Sends SIGKILL to those PIDs, or only reports them when DRY_RUN is 1."],
    config=[("NVIDIA_SMI", "nvidia-smi", "nvidia-smi command."),
            ("PROC", "/proc", "Location of procfs."),
            ("DRY_RUN", 0, "Set to 1 to report without killing."),
            ("LOG_FILE", "/var/log/lsf_gpu_cleanup.log", "Where actions are recorded on each host.")],
    body='''
[ -n "${LSB_JOBID:-}" ] || exit 0
pids=$("$NVIDIA_SMI" --query-compute-apps=pid --format=csv,noheader 2>/dev/null) || exit 0
for pid in $pids; do
    case "$pid" in ''|*[!0-9]*) continue ;; esac
    envfile="$PROC/$pid/environ"
    [ -r "$envfile" ] || continue
    if tr '\\0' '\\n' < "$envfile" 2>/dev/null | grep -qx "LSB_JOBID=$LSB_JOBID"; then
        [ "$DRY_RUN" = 1 ] || kill -KILL "$pid" 2>/dev/null
        echo "$(date '+%Y-%m-%d %H:%M:%S') job $LSB_JOBID: GPU process $pid (dry_run=$DRY_RUN)" \\
            >> "$LOG_FILE" 2>/dev/null
    fi
done
exit 0
''',
    tests=[dict(name="leftover found (dry run)", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "PROC": "{tmp}/proc", "DRY_RUN": 1, "LOG_FILE": "{tmp}/log"}, stubs={"nvidia-smi": "echo 4001; echo 4002"}, files={"{tmp}/proc/4001/environ": "HOME=/home/alice\0LSB_JOBID=4711\0", "{tmp}/proc/4002/environ": "LSB_JOBID=999\0"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["'GPU process 4001' in read(tmp + '/log')", "'4002' not in read(tmp + '/log')"]),
           dict(name="other job only", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "PROC": "{tmp}/proc", "DRY_RUN": 1, "LOG_FILE": "{tmp}/log"}, stubs={"nvidia-smi": "echo 4002"}, files={"{tmp}/proc/4002/environ": "LSB_JOBID=999\0"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["read(tmp + '/log') == ''"]),
           dict(name="no gpu host", cfg={"NVIDIA_SMI": "{tmp}/bin/none", "LOG_FILE": "{tmp}/log"}, env={"LSB_JOBID": 4711}, expect_exit=0, check=["read(tmp + '/log') == ''"])],
    install_extra=ROOT_NOTE,
    caveats=["A process that clears its environment is not recognised.",
             "The nvidia-smi option used here is a standard one but was not re-checked against NVIDIA documentation for this collection."],
    keywords=["lsf gpu memory not freed", "lsf zombie gpu process", "lsf post-exec kill gpu processes", "cuda out of memory after previous job"],
    related=["check-gpus-pre-exec", "kill-stray-job-processes", "gpu-health-elim"],
),
]
