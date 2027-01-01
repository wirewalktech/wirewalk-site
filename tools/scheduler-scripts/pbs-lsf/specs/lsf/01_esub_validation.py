WHO = '''USER_NAME=$(id -un)
'''

SCRIPTS = [
dict(
    slug="require-run-limit", app="runlimit", kind="esub", language="bash",
    title="Require a run limit on every LSF job",
    description="LSF esub that rejects bsub submissions without a -W run limit, so the scheduler can backfill and plan around reservations and maintenance.",
    category="submission-validation",
    summary="Jobs without a run limit are assumed to run forever, so LSF cannot backfill around them or tell users when work will start. This esub makes -W mandatory outside the queues you exempt.",
    how=["Reads LSB_SUB_RLIMIT_RUN and LSB_SUB_QUEUE from the bsub parameter file.",
         "Skips bmod and brestart requests, exempt queues and exempt users.",
         "Rejects the submission with an example when no run limit was given."],
    config=[("EXEMPT_QUEUES", "interactive", "Space-separated queues where a missing run limit is allowed (give them a RUNLIMIT default in lsb.queues)."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users that are never rejected.")],
    body=WHO + '''
is_bmod && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
if [ -z "$(parm LSB_SUB_RLIMIT_RUN)" ]; then
    reject "No run limit given. Add one, for example: bsub -W 2:00 ..."
fi
exit 0
''',
    tests=[dict(name="has limit", parm={"LSB_SUB_RLIMIT_RUN": 7200}, expect_exit=0, no_modify=True),
           dict(name="missing", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit="abort", stderr="bsub -W"),
           dict(name="exempt queue", parm={"LSB_SUB_QUEUE": "interactive"}, expect_exit=0),
           dict(name="bmod skipped", parm={"LSB_SUB_MODIFY": "Y"}, expect_exit=0)],
    caveats=["An esub runs on the submission host as the submitting user. Treat it as a guard against mistakes and back it with queue-level RUNLIMIT for enforcement."],
    keywords=["lsf require run limit", "lsf esub reject job without -W", "bsub -W mandatory", "lsf esub example"],
    related=["cap-run-limit-by-queue", "default-run-limit-by-queue", "require-memory-request"],
),
dict(
    slug="cap-run-limit-by-queue", app="maxrun", kind="esub", language="bash",
    title="Cap the LSF run limit per queue with a clear message",
    description="LSF esub that rejects -W run limits above a per-queue maximum and tells the user which queue accepts longer jobs, instead of a terse bsub error.",
    category="submission-validation",
    summary="When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line error that does not say what the limit is. This esub applies the same limits from one table and names the queue to use instead.",
    how=["Reads the run limit in seconds and the queue from the parameter file.",
         "Looks up the queue's maximum in MAX_MINUTES, falling back to the default.",
         "Rejects longer requests, including bmod requests that raise the limit."],
    config=[("MAX_MINUTES", "short:120 normal:2880 long:10080", "Space-separated queue:minutes pairs."),
            ("DEFAULT_MAX_MINUTES", 2880, "Limit for queues not listed and for jobs submitted without -q."),
            ("LONGEST_QUEUE", "long", "Queue named in the message as the place for long jobs.")],
    body='''
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
[ -z "$limit_s" ] && exit 0
case "$limit_s" in *[!0-9]*) exit 0 ;; esac   # SUB_RESET or unexpected value
queue=$(parm LSB_SUB_QUEUE)
max_min=$(lookup "$MAX_MINUTES" "$queue" "$DEFAULT_MAX_MINUTES")
if [ "$limit_s" -gt $((max_min * 60)) ]; then
    reject "Run limit of $((limit_s / 60)) minutes exceeds the ${max_min}-minute" \\
        "limit of queue '${queue:-default}'. Longer jobs go to queue '$LONGEST_QUEUE'."
fi
exit 0
''',
    tests=[dict(name="within", parm={"LSB_SUB_QUEUE": "short", "LSB_SUB_RLIMIT_RUN": 3600}, expect_exit=0),
           dict(name="over", parm={"LSB_SUB_QUEUE": "short", "LSB_SUB_RLIMIT_RUN": 36000}, expect_exit="abort", stderr="600 minutes exceeds the 120-minute"),
           dict(name="default queue over", parm={"LSB_SUB_RLIMIT_RUN": 999999}, expect_exit="abort", stderr="default"),
           dict(name="no limit", parm={"LSB_SUB_QUEUE": "short"}, expect_exit=0)],
    caveats=["The parameter file gives the run limit in seconds even though bsub -W takes minutes.",
             "If ABS_RUNLIMIT is not set, LSF normalizes run limits by host CPU factor; the esub compares the raw value."],
    keywords=["lsf max run limit per queue", "lsf RUNLIMIT error message", "lsf esub run limit check", "bsub -W too long"],
    related=["require-run-limit", "route-by-run-limit", "block-bmod-run-limit-increase"],
),
dict(
    slug="require-memory-request", app="needmem", kind="esub", language="bash",
    title="Require a memory request on every LSF job",
    description="LSF esub that rejects jobs with neither a rusage[mem=] reservation nor a -M limit, so hosts are not overcommitted by jobs of unknown size.",
    category="submission-validation",
    summary="A job that reserves no memory can be dispatched to a host that is already full, and the host then swaps or the OOM killer picks a victim. This esub makes users state how much memory the job needs.",
    how=["Looks for mem= inside a rusage section of the -R string.",
         "Accepts the job if it is there, or if a -M memory limit was given and ACCEPT_LIMIT_ONLY is 1.",
         "Rejects everything else with an example, except bmod requests and exempt queues."],
    config=[("ACCEPT_LIMIT_ONLY", 0, "Set to 1 to accept jobs that give only -M without rusage[mem=]."),
            ("EXEMPT_QUEUES", "", "Space-separated queues that do not need a memory request.")],
    body='''
is_bmod && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
resreq=$(parm LSB_SUB_RES_REQ)
if printf '%s' "$resreq" | grep -Eq 'rusage\\[([^]]*[^a-z_])?mem *='; then
    exit 0
fi
if [ "$ACCEPT_LIMIT_ONLY" = 1 ] && [ -n "$(parm LSB_SUB_RLIMIT_RSS)" ]; then
    exit 0
fi
reject "No memory requested. Reserve it, for example:" \\
    "bsub -R \\"rusage[mem=4GB]\\" -M 4GB ..."
''',
    tests=[dict(name="rusage mem", parm={"LSB_SUB_RES_REQ": "select[type==any] rusage[mem=4096]"}, expect_exit=0),
           dict(name="none", parm={"LSB_SUB_RES_REQ": "span[hosts=1]"}, expect_exit="abort", stderr="rusage"),
           dict(name="other resource only", parm={"LSB_SUB_RES_REQ": "rusage[maxmem=1,lic=1]"}, expect_exit="abort"),
           dict(name="limit only accepted", cfg={"ACCEPT_LIMIT_ONLY": 1}, parm={"LSB_SUB_RLIMIT_RSS": 4096}, expect_exit=0),
           dict(name="mem after another", parm={"LSB_SUB_RES_REQ": "rusage[lic=1:mem=2G]"}, expect_exit=0)],
    caveats=["Jobs that get their rusage from an application profile or queue RES_REQ have no mem in the job-level string; exempt those queues or accept the limit only."],
    keywords=["lsf require memory reservation", "lsf rusage mem mandatory", "lsf job no memory request", "lsf host overcommit memory"],
    related=["default-memory-reservation", "cap-memory-limit", "require-run-limit"],
),
dict(
    slug="cap-memory-limit", app="maxmem", kind="esub", language="bash",
    title="Reject LSF memory limits larger than any host",
    description="LSF esub that rejects -M memory limits above the size of the largest host, or above a per-queue cap, before the job pends forever.",
    category="submission-validation",
    summary="A job that asks for more memory than any host has never starts, and its pending reason is easy to miss. This esub compares the -M value with what the cluster can offer.",
    how=["Reads LSB_SUB_RLIMIT_RSS from the parameter file.",
         "Converts it to megabytes using the configured unit.",
         "Rejects values above the per-queue or default maximum."],
    config=[("LIMIT_UNIT_KB", 1, "Size in KB of one unit of the -M value as it appears in the parameter file. 1 if LSF_UNIT_FOR_LIMITS is unset (KB), 1024 for MB, 1048576 for GB."),
            ("MAX_MB", "normal:256000 himem:2000000", "Space-separated queue:megabytes pairs."),
            ("DEFAULT_MAX_MB", 256000, "Limit for queues not listed.")],
    body='''
raw=$(parm LSB_SUB_RLIMIT_RSS)
[ -z "$raw" ] && exit 0
case "$raw" in *[!0-9]*) exit 0 ;; esac
queue=$(parm LSB_SUB_QUEUE)
mb=$((raw * LIMIT_UNIT_KB / 1024))
max=$(lookup "$MAX_MB" "$queue" "$DEFAULT_MAX_MB")
if [ "$mb" -gt "$max" ]; then
    reject "Memory limit of ${mb} MB is more than queue '${queue:-default}' can" \\
        "provide (${max} MB). The job could never run."
fi
exit 0
''',
    tests=[dict(name="fits", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_RLIMIT_RSS": 8388608}, expect_exit=0),
           dict(name="too big", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_RLIMIT_RSS": 999999999}, expect_exit="abort", stderr="never run"),
           dict(name="himem ok", parm={"LSB_SUB_QUEUE": "himem", "LSB_SUB_RLIMIT_RSS": 999999999}, expect_exit=0),
           dict(name="unit MB", cfg={"LIMIT_UNIT_KB": 1024}, parm={"LSB_SUB_RLIMIT_RSS": 300000}, expect_exit="abort")],
    caveats=["The unit of LSB_SUB_RLIMIT_RSS in the parameter file depends on your LSF_UNIT_FOR_LIMITS setting. Print the file from a test esub on your cluster and set LIMIT_UNIT_KB to match before enabling."],
    keywords=["lsf memory limit too large", "bsub -M max", "lsf job pending never runs memory", "lsf esub memory check"],
    related=["require-memory-request", "route-large-memory-jobs", "cap-slots-per-job"],
),
dict(
    slug="cap-slots-per-job", app="maxslots", kind="esub", language="bash",
    title="Cap the slots a single LSF job can request",
    description="LSF esub that rejects bsub -n requests above a per-queue slot limit and catches a minimum larger than the maximum, with a message naming the limit.",
    category="submission-validation",
    summary="A very large parallel request sits at the head of the queue while LSF reserves slots for it, delaying everything behind. This esub sets a per-queue ceiling on job size at submission.",
    how=["Reads the minimum and maximum slot counts from LSB_SUB_NUM_PROCESSORS and LSB_SUB_MAX_NUM_PROCESSORS.",
         "Uses the larger of the two as the job's size.",
         "Rejects the job when that size is above the limit for its queue."],
    config=[("MAX_SLOTS", "short:64 normal:1024", "Space-separated queue:slots pairs."),
            ("DEFAULT_MAX_SLOTS", 1024, "Limit for queues not listed."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users not subject to the limit.")],
    body=WHO + '''
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
min=$(parm LSB_SUB_NUM_PROCESSORS)
max=$(parm LSB_SUB_MAX_NUM_PROCESSORS)
case "${min:-0}${max:-0}" in *[!0-9]*) exit 0 ;; esac
size=${min:-1}
[ -n "$max" ] && [ "$max" -gt "$size" ] && size=$max
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_SLOTS" "$queue" "$DEFAULT_MAX_SLOTS")
if [ "$size" -gt "$limit" ]; then
    reject "Job asks for $size slots; queue '${queue:-default}' allows $limit per job."
fi
exit 0
''',
    tests=[dict(name="small", parm={"LSB_SUB_QUEUE": "short", "LSB_SUB_NUM_PROCESSORS": 16, "LSB_SUB_MAX_NUM_PROCESSORS": 16}, expect_exit=0),
           dict(name="too big", parm={"LSB_SUB_QUEUE": "short", "LSB_SUB_NUM_PROCESSORS": 128, "LSB_SUB_MAX_NUM_PROCESSORS": 128}, expect_exit="abort", stderr="128 slots"),
           dict(name="range max counts", parm={"LSB_SUB_QUEUE": "short", "LSB_SUB_NUM_PROCESSORS": 8, "LSB_SUB_MAX_NUM_PROCESSORS": 512}, expect_exit="abort", stderr="512 slots"),
           dict(name="serial", parm={"LSB_SUB_QUEUE": "short"}, expect_exit=0)],
    keywords=["lsf max slots per job", "bsub -n limit", "lsf limit job size esub", "lsf large parallel job blocks queue"],
    related=["cap-run-limit-by-queue", "route-by-slot-count", "require-single-host-span"],
),
dict(
    slug="require-single-host-span", app="span", kind="esub", language="bash",
    title="Keep LSF jobs in the SMP queue on one host",
    description="LSF esub that adds span[hosts=1] to multi-slot jobs in threaded queues when the user gave no span, so OpenMP jobs are not split across hosts.",
    category="submission-validation",
    summary="A threaded program submitted with -n 16 and no span can be given slots on several hosts, where it runs 16 threads on the first host's 4 slots. This esub pins multi-slot jobs in SMP queues to one host.",
    how=["Applies to queues in SMP_QUEUES when more than one slot is requested.",
         "Leaves the job alone if its -R string already has a span section.",
         "Otherwise appends span[hosts=1] to the resource requirement; rejects requests larger than the biggest host."],
    config=[("SMP_QUEUES", "smp threaded", "Space-separated queues for shared-memory jobs."),
            ("MAX_HOST_SLOTS", 128, "Slots on the largest host; bigger single-host requests are rejected.")],
    body='''
queue=$(parm LSB_SUB_QUEUE)
in_list "$SMP_QUEUES" "$queue" || exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
[ "${n:-1}" -le 1 ] && exit 0
if [ "$n" -gt "$MAX_HOST_SLOTS" ]; then
    reject "Queue '$queue' runs each job on one host; -n $n is more than the" \\
        "largest host has ($MAX_HOST_SLOTS)."
fi
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *span\\[*) exit 0 ;;
esac
modify LSB_SUB_RES_REQ "${resreq:+$resreq }span[hosts=1]"
exit 0
''',
    tests=[dict(name="span added", parm={"LSB_SUB_QUEUE": "smp", "LSB_SUB_NUM_PROCESSORS": 16}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "span[hosts=1]"}),
           dict(name="appended to resreq", parm={"LSB_SUB_QUEUE": "smp", "LSB_SUB_NUM_PROCESSORS": 16, "LSB_SUB_RES_REQ": "rusage[mem=4G]"}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "rusage[mem=4G] span[hosts=1]"}),
           dict(name="user span kept", parm={"LSB_SUB_QUEUE": "smp", "LSB_SUB_NUM_PROCESSORS": 16, "LSB_SUB_RES_REQ": "span[ptile=8]"}, expect_exit=0, no_modify=True),
           dict(name="too large", parm={"LSB_SUB_QUEUE": "smp", "LSB_SUB_NUM_PROCESSORS": 512}, expect_exit="abort", stderr="one host"),
           dict(name="other queue", parm={"LSB_SUB_QUEUE": "mpi", "LSB_SUB_NUM_PROCESSORS": 16}, expect_exit=0, no_modify=True)],
    caveats=["A span section in the queue's own RES_REQ does this without an esub for every job in the queue; the esub is for queues that take both kinds of job or where you want the size check.",
             "Compound and alternative resource requirement strings are not handled; the esub appends to the string as written."],
    keywords=["lsf span hosts=1", "lsf openmp job split across hosts", "lsf threaded job esub", "bsub -n single host"],
    related=["cap-slots-per-job", "set-thread-count-from-slots", "route-by-slot-count"],
),
dict(
    slug="restrict-submit-hosts", app="subhost", kind="esub", language="bash",
    title="Allow LSF job submission only from login hosts",
    description="LSF esub that rejects bsub run on hosts whose name does not match an allowed pattern, which stops jobs from submitting more jobs on compute hosts.",
    category="submission-validation",
    summary="Jobs that call bsub from inside a job can multiply without anyone noticing until the queue is full. This esub accepts submissions only from hosts whose names you list as patterns.",
    how=["Takes the short name of the host bsub is running on.",
         "Compares it with each extended regular expression in ALLOWED_HOSTS.",
         "Rejects when none matches, unless the user is exempt."],
    config=[("ALLOWED_HOSTS", "^login[0-9]+$ ^lsfmgmt", "Space-separated extended regular expressions matched against the short host name."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users who may submit from anywhere.")],
    body=WHO + '''
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
host=$(hostname -s 2>/dev/null || hostname)
for pattern in $ALLOWED_HOSTS; do
    if printf '%s' "$host" | grep -Eq "$pattern"; then
        exit 0
    fi
done
reject "Job submission from host '$host' is not allowed. Submit from a login host."
''',
    tests=[dict(name="login host", parm={}, stubs={"hostname": "echo login02"}, expect_exit=0),
           dict(name="compute host", parm={}, stubs={"hostname": "echo node017"}, expect_exit="abort", stderr="node017"),
           dict(name="exempt user", parm={}, cfg={"EXEMPT_USERS": "root"}, stubs={"hostname": "echo node017", "id": "echo root"}, expect_exit=0)],
    caveats=["The check runs in the user's own process on the submission host, so it stops accidents, not a determined user. For enforcement, remove LSF client access from compute hosts or use the queue HOSTS and submission host controls."],
    keywords=["lsf restrict submission host", "lsf bsub from compute node", "lsf recursive job submission", "lsf esub hostname check"],
    related=["block-root-submissions", "throttle-submission-rate", "log-submissions-as-json"],
),
dict(
    slug="block-root-submissions", app="noroot", kind="esub", language="bash",
    title="Block root and system accounts from submitting LSF jobs",
    description="LSF esub that rejects bsub from root, from UIDs below a threshold and from a deny list, keeping system identities out of the batch system.",
    category="submission-validation",
    summary="Jobs submitted as root or a service account run with that identity on the execution hosts and leave files ordinary cleanup cannot touch. This esub refuses them unless the account is explicitly allowed.",
    how=["Reads the submitting user's name and numeric UID.",
         "Accepts users on the allow list.",
         "Rejects users on the deny list and any UID below MIN_UID."],
    config=[("MIN_UID", 1000, "Lowest UID allowed to submit."),
            ("DENY_USERS", "root nobody", "Space-separated accounts that may never submit."),
            ("ALLOW_USERS", "lsfadmin", "Space-separated accounts allowed despite a low UID.")],
    body=WHO + '''
uid=$(id -u)
in_list "$ALLOW_USERS" "$USER_NAME" && exit 0
if in_list "$DENY_USERS" "$USER_NAME"; then
    reject "User '$USER_NAME' is not allowed to submit jobs."
fi
if [ "$uid" -lt "$MIN_UID" ]; then
    reject "Account '$USER_NAME' (uid $uid) is a system account and cannot submit jobs."
fi
exit 0
''',
    tests=[dict(name="root denied", parm={}, expect_exit="abort", stderr="not allowed"),
           dict(name="normal user", parm={}, stubs={"id": "case \"$1\" in -un) echo alice ;; -u) echo 12345 ;; esac"}, expect_exit=0),
           dict(name="low uid", parm={}, stubs={"id": "case \"$1\" in -un) echo svc ;; -u) echo 400 ;; esac"}, expect_exit="abort", stderr="system account"),
           dict(name="allowed service", parm={}, cfg={"ALLOW_USERS": "svc"}, stubs={"id": "case \"$1\" in -un) echo svc ;; -u) echo 400 ;; esac"}, expect_exit=0)],
    caveats=["LSF itself normally refuses jobs from root unless configured otherwise; this esub mainly covers other low-UID accounts."],
    keywords=["lsf block root jobs", "lsf system account bsub", "lsf deny user submit", "lsf root job submission"],
    related=["restrict-submit-hosts", "block-suspended-users", "require-project"],
),
dict(
    slug="restrict-host-selection", app="nohosts", kind="esub", language="bash",
    title="Stop LSF users pinning jobs to specific hosts",
    description="LSF esub that rejects bsub -m requests naming individual hosts and accepts only approved host groups, so users cannot cherry-pick machines.",
    category="submission-validation",
    summary="Users who learn which hosts are fastest start pinning every job to them with -m, which unbalances the cluster and breaks when those hosts are down. This esub limits -m to host groups you publish.",
    how=["Reads LSB_SUB_HOSTS, the list given to bsub -m.",
         "Strips preference markers such as + and ! from each entry.",
         "Rejects the job if any entry is not in ALLOWED_GROUPS; exempt users and queues pass."],
    config=[("ALLOWED_GROUPS", "cpu_hosts gpu_hosts himem_hosts", "Space-separated host group names users may pass to -m."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users who may name any host."),
            ("EXEMPT_QUEUES", "admin", "Space-separated queues where -m is unrestricted.")],
    body=WHO + '''
hosts=$(parm LSB_SUB_HOSTS)
[ -z "$hosts" ] && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
for entry in $hosts; do
    name=${entry%%[+!]*}
    if ! in_list "$ALLOWED_GROUPS" "$name"; then
        reject "bsub -m '$name' is not allowed. Use a host group: $ALLOWED_GROUPS"
    fi
done
exit 0
''',
    tests=[dict(name="no -m", parm={}, expect_exit=0),
           dict(name="group ok", parm={"LSB_SUB_HOSTS": "gpu_hosts"}, expect_exit=0),
           dict(name="group with preference", parm={"LSB_SUB_HOSTS": "cpu_hosts+2 himem_hosts"}, expect_exit=0),
           dict(name="single host", parm={"LSB_SUB_HOSTS": "cpu_hosts node042"}, expect_exit="abort", stderr="node042")],
    keywords=["lsf bsub -m restrict", "lsf users pick hosts", "lsf host group only", "lsf esub LSB_SUB_HOSTS"],
    related=["block-exclusive-jobs", "cap-slots-per-job", "route-gpu-jobs-to-gpu-queue"],
),
dict(
    slug="block-exclusive-jobs", app="noexcl", kind="esub", language="bash",
    title="Block bsub -x exclusive jobs outside chosen LSF queues",
    description="LSF esub that rejects exclusive execution requests (bsub -x) except in queues meant for whole-host work, so small jobs cannot hold entire hosts.",
    category="submission-validation",
    summary="A one-slot job submitted with -x occupies a whole host while accounting shows one slot. This esub allows exclusive execution only in the queues designed for it.",
    how=["Checks LSB_SUB_EXCLUSIVE in the parameter file.",
         "Accepts the job when the flag is absent or the queue is in EXCLUSIVE_QUEUES.",
         "Rejects otherwise and names the queues where -x is allowed."],
    config=[("EXCLUSIVE_QUEUES", "wholehost benchmark", "Space-separated queues where bsub -x is allowed.")],
    body='''
[ "$(parm LSB_SUB_EXCLUSIVE)" = "Y" ] || exit 0
queue=$(parm LSB_SUB_QUEUE)
in_list "$EXCLUSIVE_QUEUES" "$queue" && exit 0
reject "Exclusive jobs (bsub -x) are only allowed in: $EXCLUSIVE_QUEUES"
''',
    tests=[dict(name="not exclusive", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0),
           dict(name="exclusive rejected", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_EXCLUSIVE": "Y"}, expect_exit="abort", stderr="wholehost"),
           dict(name="exclusive allowed", parm={"LSB_SUB_QUEUE": "wholehost", "LSB_SUB_EXCLUSIVE": "Y"}, expect_exit=0)],
    caveats=["LSF only honors -x in queues configured with EXCLUSIVE=Y, so on many clusters the queue setting already does this; the esub adds the explanation."],
    keywords=["lsf bsub -x restrict", "lsf exclusive job policy", "lsf EXCLUSIVE queue", "lsf small job whole host"],
    related=["restrict-host-selection", "cap-slots-per-job", "require-single-host-span"],
),
dict(
    slug="block-bmod-run-limit-increase", app="nobmodw", kind="esub", language="bash",
    title="Stop LSF users changing run limits with bmod",
    description="LSF esub that rejects bmod requests which set or reset the run limit for anyone but administrators, closing the way around submission-time limits.",
    category="submission-validation",
    summary="Limits checked at submission can be undone a minute later with bmod -W. This esub refuses run limit changes through bmod except from the administrators you list.",
    how=["Acts only when LSB_SUB_MODIFY is Y, which marks a bmod request.",
         "Checks whether the request carries LSB_SUB_RLIMIT_RUN, including a reset.",
         "Rejects it unless the user is in ADMINS."],
    config=[("ADMINS", "lsfadmin", "Space-separated users allowed to change run limits with bmod.")],
    body=WHO + '''
[ "$(parm LSB_SUB_MODIFY)" = "Y" ] || exit 0
[ -z "$(parm LSB_SUB_RLIMIT_RUN)" ] && exit 0
in_list "$ADMINS" "$USER_NAME" && exit 0
reject "The run limit of a submitted job can only be changed by an administrator."
''',
    tests=[dict(name="plain submission", parm={"LSB_SUB_RLIMIT_RUN": 3600}, expect_exit=0),
           dict(name="bmod other option", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_JOB_NAME": "x"}, expect_exit=0),
           dict(name="bmod -W", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_RLIMIT_RUN": 999999}, expect_exit="abort", stderr="administrator"),
           dict(name="bmod -Wn reset", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_RLIMIT_RUN": "SUB_RESET"}, expect_exit="abort"),
           dict(name="admin", cfg={"ADMINS": "root"}, parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_RLIMIT_RUN": 999999}, expect_exit=0)],
    caveats=["The esub cannot see the job's current run limit, so it blocks decreases as well as increases.",
             "bmod runs the esubs named in LSB_ESUB_METHOD; an esub requested per job with bsub -a is not applied to later bmod calls unless the user repeats -a."],
    keywords=["lsf bmod -W restrict", "lsf users extend run limit", "lsf esub LSB_SUB_MODIFY", "lsf lock job limits after submit"],
    related=["cap-run-limit-by-queue", "lock-project-on-bmod", "require-run-limit"],
),
dict(
    slug="cap-deferred-start-time", app="maxdefer", kind="esub", language="bash",
    title="Limit how far ahead LSF jobs can be scheduled to start",
    description="LSF esub that rejects bsub -b begin times more than a set number of days in the future, so the queue is not used as a long-term calendar.",
    category="submission-validation",
    summary="Jobs parked months ahead with -b count against pending limits, outlive the environment they were written for and are usually forgotten. This esub bounds the deferral window.",
    how=["Reads LSB_SUB_BEGIN_TIME, which holds the begin time in seconds since the epoch.",
         "Compares it with the current time plus MAX_DEFER_DAYS.",
         "Rejects later begin times."],
    config=[("MAX_DEFER_DAYS", 14, "Furthest ahead a job may be deferred with bsub -b.")],
    body='''
begin=$(parm LSB_SUB_BEGIN_TIME)
[ -z "$begin" ] && exit 0
case "$begin" in *[!0-9]*) exit 0 ;; esac
now=$(date +%s)
if [ "$begin" -gt $((now + MAX_DEFER_DAYS * 86400)) ]; then
    reject "Begin time is more than $MAX_DEFER_DAYS days ahead. Submit closer to the date."
fi
exit 0
''',
    tests=[dict(name="no -b", parm={}, expect_exit=0),
           dict(name="tomorrow", parm={"LSB_SUB_BEGIN_TIME": 1000086400}, stubs={"date": "echo 1000000000"}, expect_exit=0),
           dict(name="next year", parm={"LSB_SUB_BEGIN_TIME": 1031536000}, stubs={"date": "echo 1000000000"}, expect_exit="abort", stderr="14 days")],
    keywords=["lsf bsub -b limit", "lsf begin time far future", "lsf deferred jobs policy", "lsf esub LSB_SUB_BEGIN_TIME"],
    related=["cap-run-limit-by-queue", "defer-large-jobs-to-off-hours", "hold-jobs-crossing-maintenance"],
),
dict(
    slug="require-rerunnable-in-preemptable-queue", app="rerun", kind="esub", language="bash",
    title="Require rerunnable jobs in a preemptable LSF queue",
    description="LSF esub that marks jobs in preemptable queues as rerunnable, or rejects bsub -rn there, so preempted work is requeued instead of lost.",
    category="submission-validation",
    summary="A low-priority queue that gives way by requeueing jobs only works if its jobs can restart from the beginning. This esub makes jobs in such queues rerunnable and refuses interactive jobs there.",
    how=["Applies to queues listed in PREEMPTABLE_QUEUES.",
         "Rejects interactive jobs and jobs submitted with -rn.",
         "Sets LSB_SUB_RERUNNABLE to Y on jobs that did not ask for it."],
    config=[("PREEMPTABLE_QUEUES", "scavenger idle", "Space-separated queues whose jobs may be preempted and requeued.")],
    body='''
queue=$(parm LSB_SUB_QUEUE)
in_list "$PREEMPTABLE_QUEUES" "$queue" || exit 0
is_bmod && exit 0
if [ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ]; then
    reject "Queue '$queue' is preemptable; interactive jobs cannot be rerun there."
fi
case "$(parm LSB_SUB_RERUNNABLE)" in
    N) reject "Queue '$queue' is preemptable: jobs must be rerunnable (remove -rn)." ;;
    Y) exit 0 ;;
esac
modify LSB_SUB_RERUNNABLE Y
exit 0
''',
    tests=[dict(name="made rerunnable", parm={"LSB_SUB_QUEUE": "scavenger"}, expect_exit=0, modify={"LSB_SUB_RERUNNABLE": "Y"}),
           dict(name="already", parm={"LSB_SUB_QUEUE": "scavenger", "LSB_SUB_RERUNNABLE": "Y"}, expect_exit=0, no_modify=True),
           dict(name="-rn rejected", parm={"LSB_SUB_QUEUE": "scavenger", "LSB_SUB_RERUNNABLE": "N"}, expect_exit="abort", stderr="rerunnable"),
           dict(name="interactive", parm={"LSB_SUB_QUEUE": "scavenger", "LSB_SUB_INTERACTIVE": "Y"}, expect_exit="abort", stderr="interactive"),
           dict(name="other queue", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0, no_modify=True)],
    caveats=["RERUNNABLE=yes in the queue definition makes every job in the queue rerunnable without an esub; use the esub when you also want the interactive check and the message."],
    keywords=["lsf rerunnable preemption", "bsub -r preemptable queue", "lsf RERUNNABLE esub", "lsf scavenger queue requeue"],
    related=["cap-user-priority", "block-exclusive-jobs", "cap-interactive-run-limit"],
),
dict(
    slug="block-user-pre-exec", app="nopreexec", kind="esub", language="bash",
    title="Block job-level pre-exec and post-exec commands in LSF",
    description="LSF esub that rejects bsub -E and -Ep commands outside listed queues, since a failing user pre-exec makes a job bounce between hosts indefinitely.",
    category="submission-validation",
    summary="A user pre-exec command that exits non-zero sends the job back to the queue to be tried on the next host, and the next, so one bad script churns through the cluster. Most sites have no need for job-level pre-exec.",
    how=["Checks the parameter file for LSB_SUB_PRE_EXEC and LSB_SUB3_POST_EXEC.",
         "Accepts the job when neither is set or the queue is in ALLOWED_QUEUES.",
         "Rejects otherwise and points to the job script as the place for setup steps."],
    config=[("ALLOWED_QUEUES", "", "Space-separated queues where bsub -E and -Ep are allowed."),
            ("BLOCK_POST_EXEC", 1, "Set to 0 to allow job-level post-exec (-Ep) everywhere.")],
    body='''
queue=$(parm LSB_SUB_QUEUE)
in_list "$ALLOWED_QUEUES" "$queue" && exit 0
if [ -n "$(parm LSB_SUB_PRE_EXEC)" ]; then
    reject "Job-level pre-exec commands (bsub -E) are not allowed. Put setup" \\
        "steps at the top of the job script."
fi
if [ "$BLOCK_POST_EXEC" = 1 ] && [ -n "$(parm LSB_SUB3_POST_EXEC)" ]; then
    reject "Job-level post-exec commands (bsub -Ep) are not allowed."
fi
exit 0
''',
    tests=[dict(name="clean", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0),
           dict(name="pre-exec", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_PRE_EXEC": "/home/alice/check.sh"}, expect_exit="abort", stderr="bsub -E"),
           dict(name="post-exec", parm={"LSB_SUB3_POST_EXEC": "/home/alice/clean.sh"}, expect_exit="abort", stderr="-Ep"),
           dict(name="post allowed", cfg={"BLOCK_POST_EXEC": 0}, parm={"LSB_SUB3_POST_EXEC": "/home/alice/clean.sh"}, expect_exit=0)],
    caveats=["LOCAL_MAX_PREEXEC_RETRY in lsb.queues caps how often a failing pre-exec is retried; set it even if you allow -E."],
    keywords=["lsf bsub -E disable", "lsf user pre-exec policy", "lsf job bounces between hosts pre-exec", "lsf LOCAL_MAX_PREEXEC_RETRY"],
    related=["restrict-host-selection", "check-filesystems-pre-exec", "block-exclusive-jobs"],
),
dict(
    slug="block-reserved-resources-in-resreq", app="resguard", kind="esub", language="bash",
    title="Stop LSF users requesting admin-only resources",
    description="LSF esub that rejects -R strings mentioning resources reserved for administrators, such as maintenance flags or benchmark-only host tags.",
    category="submission-validation",
    summary="Boolean resources used to tag special hosts, and shared resources used for internal bookkeeping, are visible to every user in lsinfo. This esub stops users selecting or reserving the ones you mark as reserved.",
    how=["Reads the -R resource requirement string.",
         "Searches it for each name in RESERVED_RESOURCES as a whole word.",
         "Rejects the job on a match unless the user is exempt."],
    config=[("RESERVED_RESOURCES", "maint bench_only admin_lic", "Space-separated resource names users may not mention in -R."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users who may use them.")],
    body=WHO + '''
resreq=$(parm LSB_SUB_RES_REQ)
[ -z "$resreq" ] && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
for name in $RESERVED_RESOURCES; do
    if printf '%s' "$resreq" | grep -Eq "(^|[^A-Za-z0-9_])${name}([^A-Za-z0-9_]|\\$)"; then
        reject "Resource '$name' is reserved for administrators and cannot be used in -R."
    fi
done
exit 0
''',
    tests=[dict(name="ordinary", parm={"LSB_SUB_RES_REQ": "select[mem>1000] rusage[mem=2000]"}, expect_exit=0),
           dict(name="reserved select", parm={"LSB_SUB_RES_REQ": "select[bench_only]"}, expect_exit="abort", stderr="bench_only"),
           dict(name="reserved rusage", parm={"LSB_SUB_RES_REQ": "rusage[admin_lic=1]"}, expect_exit="abort"),
           dict(name="substring not matched", parm={"LSB_SUB_RES_REQ": "select[maintained]"}, expect_exit=0)],
    keywords=["lsf restrict resource requirement", "lsf esub LSB_SUB_RES_REQ check", "lsf admin only resource", "lsf bsub -R policy"],
    related=["restrict-host-selection", "require-license-rusage", "require-gpu-option-syntax"],
),
]
