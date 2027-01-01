WHO = '''USER_NAME=$(id -un)
'''

SCRIPTS = [
dict(
    slug="default-run-limit-by-queue", app="defrun", kind="esub", language="bash",
    title="Set a default LSF run limit per queue",
    description="LSF esub that fills in a per-queue default run limit when bsub was called without -W, giving the scheduler a realistic run time for backfill.",
    category="defaults-autofill",
    summary="A job with no run limit is treated as endless, so nothing can be backfilled around it. This esub gives such jobs a modest default per queue and tells the user what it chose.",
    how=["Leaves jobs that already carry a run limit untouched, and skips bmod requests.",
         "Looks up the default for the job's queue.",
         "Writes LSB_SUB_RLIMIT_RUN in seconds to the modify file and prints a one-line notice."],
    config=[("DEFAULT_MINUTES", "short:30 normal:240 long:1440", "Space-separated queue:minutes pairs."),
            ("FALLBACK_MINUTES", 60, "Default for queues not listed and for jobs without -q."),
            ("QUIET", 0, "Set to 1 to suppress the notice.")],
    body='''
is_bmod && exit 0
[ -n "$(parm LSB_SUB_RLIMIT_RUN)" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
minutes=$(lookup "$DEFAULT_MINUTES" "$queue" "$FALLBACK_MINUTES")
modify LSB_SUB_RLIMIT_RUN $((minutes * 60))
[ "$QUIET" = 1 ] || echo "No run limit given: using -W $minutes (minutes)." >&2
exit 0
''',
    tests=[dict(name="already set", parm={"LSB_SUB_RLIMIT_RUN": 600}, expect_exit=0, no_modify=True),
           dict(name="queue default", parm={"LSB_SUB_QUEUE": "short"}, expect_exit=0, modify={"LSB_SUB_RLIMIT_RUN": 1800}, stderr="-W 30"),
           dict(name="fallback", parm={}, expect_exit=0, modify={"LSB_SUB_RLIMIT_RUN": 3600}),
           dict(name="bmod untouched", parm={"LSB_SUB_MODIFY": "Y"}, expect_exit=0, no_modify=True)],
    caveats=["A default RUNLIMIT in lsb.queues (two values: default and maximum) does this natively; the esub is for defaults that depend on more than the queue, or when you want the notice."],
    keywords=["lsf default run limit", "lsf RUNLIMIT default esub", "lsf backfill no run limit", "lsf set -W automatically"],
    related=["require-run-limit", "cap-run-limit-by-queue", "default-memory-reservation"],
),
dict(
    slug="default-memory-reservation", app="defmem", kind="esub", language="python",
    title="Add a default memory reservation to LSF jobs",
    description="LSF esub in Python that adds rusage[mem=] sized per slot to jobs whose -R string reserves no memory, keeping any existing rusage and select sections.",
    category="defaults-autofill",
    summary="Users who only think in cores submit jobs that reserve no memory, and LSF then packs them onto hosts as if they used none. This esub gives each such job a per-slot share of host memory.",
    how=["Parses the job's -R string and looks for mem= inside a rusage section.",
         "If there is none, computes slots times MB_PER_SLOT.",
         "Adds mem to the existing rusage section, or appends a new one, and writes the new string to the modify file."],
    config=[("MB_PER_SLOT", 3800, "Memory to reserve per slot, in the unit rusage[mem=] uses on your cluster (MB unless LSF_UNIT_FOR_LIMITS says otherwise)."),
            ("PER_SLOT_RESERVATION", False, "True if your lsb.params makes rusage[mem] a per-task amount; the value is then not multiplied by the slot count.")],
    imports="import re",
    body='''
def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    resreq = parms.get("LSB_SUB_RES_REQ", "")
    if re.search(r"rusage\\[([^\\]]*[^a-z_])?mem\\s*=", resreq):
        return
    if "||" in resreq or "{" in resreq:
        return  # alternative or compound strings: leave to the user
    slots = parms.get("LSB_SUB_NUM_PROCESSORS", "1")
    slots = int(slots) if slots.isdigit() else 1
    mem = MB_PER_SLOT if PER_SLOT_RESERVATION else MB_PER_SLOT * slots
    if "rusage[" in resreq:
        new = resreq.replace("rusage[", "rusage[mem=%d:" % mem, 1)
    else:
        new = (resreq + " " if resreq else "") + "rusage[mem=%d]" % mem
    modify("LSB_SUB_RES_REQ", new)


if __name__ == "__main__":
    main()
''',
    tests=[dict(name="added", parm={"LSB_SUB_NUM_PROCESSORS": 4}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "rusage[mem=15200]"}),
           dict(name="merged into rusage", parm={"LSB_SUB_RES_REQ": "select[type==any] rusage[lic=1]"}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "select[type==any] rusage[mem=3800:lic=1]"}),
           dict(name="already there", parm={"LSB_SUB_RES_REQ": "rusage[mem=100]"}, expect_exit=0, no_modify=True),
           dict(name="per slot mode", cfg={"PER_SLOT_RESERVATION": True}, parm={"LSB_SUB_NUM_PROCESSORS": 4, "LSB_SUB_RES_REQ": "span[hosts=1]"}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "span[hosts=1] rusage[mem=3800]"}),
           dict(name="alternative string left", parm={"LSB_SUB_RES_REQ": "{select[a]} || {select[b]}"}, expect_exit=0, no_modify=True)],
    caveats=["Whether rusage[mem] is per job or per task depends on lsb.params; set PER_SLOT_RESERVATION to match or every parallel job is off by a factor of its slot count.",
             "A default rusage in the queue or application profile RES_REQ is the simpler route when one value fits all jobs there."],
    keywords=["lsf default memory reservation", "lsf rusage mem default esub", "lsf python esub example", "lsf modify resource requirement"],
    related=["require-memory-request", "cap-memory-limit", "default-run-limit-by-queue"],
),
dict(
    slug="default-output-file", app="defout", kind="esub", language="bash",
    title="Give LSF jobs an output file instead of mailing output",
    description="LSF esub that sets -o to a job-ID based file name when a batch job has no output file, so LSF does not send the job's output by email.",
    category="defaults-autofill",
    summary="A batch job submitted without -o has its whole output mailed to the user when it ends. On a cluster that means megabytes of mail per job array and a mail server that falls over.",
    how=["Skips interactive jobs, bmod requests and jobs that already set -o.",
         "Sets LSB_SUB_OUT_FILE to the configured pattern, which LSF expands with the job ID and array index.",
         "Leaves -e alone, so stderr joins stdout unless the user separated them."],
    config=[("OUT_PATTERN", "lsf-%J.out", "Output file name; %J is the job ID and %I the array index."),
            ("ARRAY_PATTERN", "lsf-%J-%I.out", "Pattern used for job arrays.")],
    body='''
is_bmod && exit 0
[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] && exit 0
[ -n "$(parm LSB_SUB_OUT_FILE)" ] && exit 0
case "$(parm LSB_SUB_JOB_NAME)" in
    *\\[*\\]*) modify LSB_SUB_OUT_FILE "$ARRAY_PATTERN" ;;
    *)        modify LSB_SUB_OUT_FILE "$OUT_PATTERN" ;;
esac
exit 0
''',
    tests=[dict(name="added", parm={"LSB_SUB_COMMAND_LINE": "./run.sh"}, expect_exit=0, modify={"LSB_SUB_OUT_FILE": "lsf-%J.out"}),
           dict(name="array", parm={"LSB_SUB_JOB_NAME": "sweep[1-100]"}, expect_exit=0, modify={"LSB_SUB_OUT_FILE": "lsf-%J-%I.out"}),
           dict(name="user -o kept", parm={"LSB_SUB_OUT_FILE": "my.out"}, expect_exit=0, no_modify=True),
           dict(name="interactive", parm={"LSB_SUB_INTERACTIVE": "Y"}, expect_exit=0, no_modify=True)],
    caveats=["The file is created relative to the job's working directory. If users submit from directories the execution hosts cannot write to, combine this with the output path check."],
    keywords=["lsf job output sent by email", "bsub -o default", "lsf stop job output mail", "lsf esub LSB_SUB_OUT_FILE"],
    related=["restrict-output-paths", "block-mail-on-large-arrays", "default-run-limit-by-queue"],
),
dict(
    slug="default-project-from-group", app="defproj", kind="esub", language="bash",
    title="Set the LSF project from the user's Unix group",
    description="LSF esub that fills in -P with a project derived from the submitter's primary Unix group when none was given, so accounting never shows 'default'.",
    category="defaults-autofill",
    summary="Jobs submitted without -P are recorded under the project named default and drop out of per-project reports. This esub assigns a project from the user's primary group.",
    how=["Leaves jobs that name a project untouched.",
         "Looks up the user's primary group in the GROUP_PROJECTS table.",
         "Sets LSB_SUB_PROJECT_NAME to the mapped project, or to the group name when USE_GROUP_NAME is 1."],
    config=[("GROUP_PROJECTS", "chem:proj123 physics:proj456", "Space-separated unixgroup:project pairs."),
            ("USE_GROUP_NAME", 1, "For groups not in the table, use the group name as the project.")],
    body='''
is_bmod && exit 0
current=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$current" ] && [ "$current" != "default" ]; then
    exit 0
fi
group=$(id -gn)
project=$(lookup "$GROUP_PROJECTS" "$group" "")
if [ -z "$project" ] && [ "$USE_GROUP_NAME" = 1 ]; then
    project=$group
fi
[ -n "$project" ] && modify LSB_SUB_PROJECT_NAME "$project"
exit 0
''',
    tests=[dict(name="mapped", parm={}, stubs={"id": "echo chem"}, expect_exit=0, modify={"LSB_SUB_PROJECT_NAME": "proj123"}),
           dict(name="group name", parm={}, stubs={"id": "echo bio"}, expect_exit=0, modify={"LSB_SUB_PROJECT_NAME": "bio"}),
           dict(name="explicit kept", parm={"LSB_SUB_PROJECT_NAME": "mine"}, stubs={"id": "echo chem"}, expect_exit=0, no_modify=True),
           dict(name="no mapping no fallback", cfg={"USE_GROUP_NAME": 0}, parm={}, stubs={"id": "echo bio"}, expect_exit=0, no_modify=True)],
    keywords=["lsf default project", "bsub -P default esub", "lsf project from unix group", "lsf accounting project default"],
    related=["require-project", "validate-project-membership", "default-job-group"],
),
dict(
    slug="default-core-limit-zero", app="nocore", kind="esub", language="bash",
    title="Disable core dumps for LSF jobs by default",
    description="LSF esub that sets the core file size limit to zero when bsub was called without -C, so crashing parallel jobs do not fill shared filesystems.",
    category="defaults-autofill",
    summary="A crashing MPI job can write one multi-gigabyte core file per rank into a shared directory. This esub turns core dumps off unless the user asks for them with -C.",
    how=["Checks whether the job sets LSB_SUB_RLIMIT_CORE.",
         "If not, writes a core limit of 0 to the modify file.",
         "Leaves jobs in DEBUG_QUEUES alone, so developers can still collect cores there."],
    config=[("DEBUG_QUEUES", "debug", "Space-separated queues where the system default core limit stays in effect.")],
    body='''
is_bmod && exit 0
[ -n "$(parm LSB_SUB_RLIMIT_CORE)" ] && exit 0
in_list "$DEBUG_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
modify LSB_SUB_RLIMIT_CORE 0
exit 0
''',
    tests=[dict(name="set to zero", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0, modify={"LSB_SUB_RLIMIT_CORE": 0}),
           dict(name="user value kept", parm={"LSB_SUB_RLIMIT_CORE": 1000000}, expect_exit=0, no_modify=True),
           dict(name="debug queue", parm={"LSB_SUB_QUEUE": "debug"}, expect_exit=0, no_modify=True)],
    caveats=["CORELIMIT in lsb.queues sets the same limit for a whole queue; the esub is for a cluster-wide default with per-job opt-out."],
    keywords=["lsf disable core dumps", "bsub -C 0 default", "lsf core files fill disk", "lsf CORELIMIT esub"],
    related=["default-output-file", "default-run-limit-by-queue", "limit-core-and-umask-starter"],
),
dict(
    slug="set-app-profile-from-command", app="autoapp", kind="esub", language="bash",
    title="Pick the LSF application profile from the command name",
    description="LSF esub that sets -app to a matching application profile when the job command starts with a known program name and the user did not choose a profile.",
    category="defaults-autofill",
    summary="Application profiles carry the right run limits, pre-exec steps and resource requirements for a code, but only if users remember -app. This esub selects the profile from the first word of the command.",
    how=["Skips jobs that already name an application profile.",
         "Takes the base name of the first word of LSB_SUB_COMMAND_LINE.",
         "Sets LSB_SUB3_APP when that name is in the COMMAND_PROFILES table."],
    config=[("COMMAND_PROFILES", "fluent:fluent_app abaqus:abaqus_app vasp_std:vasp_app", "Space-separated command:profile pairs. The command is matched on its base name.")],
    body='''
is_bmod && exit 0
[ -n "$(parm LSB_SUB3_APP)" ] && exit 0
cmd=$(parm LSB_SUB_COMMAND_LINE)
first=${cmd%% *}
first=${first##*/}
profile=$(lookup "$COMMAND_PROFILES" "$first" "")
[ -n "$profile" ] && modify LSB_SUB3_APP "$profile"
exit 0
''',
    tests=[dict(name="matched", parm={"LSB_SUB_COMMAND_LINE": "/apps/ansys/bin/fluent 3ddp -g -i run.jou"}, expect_exit=0, modify={"LSB_SUB3_APP": "fluent_app"}),
           dict(name="unknown command", parm={"LSB_SUB_COMMAND_LINE": "./my_solver"}, expect_exit=0, no_modify=True),
           dict(name="profile given", parm={"LSB_SUB3_APP": "other", "LSB_SUB_COMMAND_LINE": "fluent"}, expect_exit=0, no_modify=True)],
    caveats=["Jobs submitted as a script (bsub < job.sh) show the script, not the program it runs, so only direct command submissions are matched.",
             "The profile must exist in lsb.applications or bsub rejects the job."],
    keywords=["lsf application profile automatic", "bsub -app default", "lsf esub LSB_SUB3_APP", "lsf lsb.applications select by command"],
    related=["require-license-rusage", "default-job-group", "route-by-slot-count"],
),
dict(
    slug="set-thread-count-from-slots", app="threads", kind="esub", language="bash",
    title="Set OMP_NUM_THREADS from the LSF slot count",
    description="LSF esub that exports OMP_NUM_THREADS equal to the -n slot count for single-host jobs through the submission environment file, unless the user set it.",
    category="defaults-autofill",
    summary="OpenMP programs start one thread per core of the host unless told otherwise, so a 4-slot job on a 64-core host runs 64 threads. This esub sets the thread count to the slots requested when the job stays on one host.",
    how=["Does nothing when OMP_NUM_THREADS is already in the submission environment.",
         "Reads the slot count and checks that the job is single-host (span[hosts=1]) or serial.",
         "Writes OMP_NUM_THREADS and any extra variables to LSB_SUB_MODIFY_ENVFILE."],
    config=[("EXTRA_VARS", "MKL_NUM_THREADS OPENBLAS_NUM_THREADS", "Other variables to set to the same value."),
            ("REQUIRE_SINGLE_HOST", 1, "Only set the variables when the job has span[hosts=1] or one slot.")],
    body='''
is_bmod && exit 0
[ -n "${OMP_NUM_THREADS:-}" ] && exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
n=${n:-1}
if [ "$REQUIRE_SINGLE_HOST" = 1 ] && [ "$n" -gt 1 ]; then
    case "$(parm LSB_SUB_RES_REQ)" in
        *span\\[hosts=1\\]*) ;;
        *) exit 0 ;;
    esac
fi
for var in OMP_NUM_THREADS $EXTRA_VARS; do
    echo "$var=$n" >> "$LSB_SUB_MODIFY_ENVFILE"
done
exit 0
''',
    tests=[dict(name="single host", parm={"LSB_SUB_NUM_PROCESSORS": 8, "LSB_SUB_RES_REQ": "span[hosts=1]"}, expect_exit=0, envmod={"OMP_NUM_THREADS": 8, "MKL_NUM_THREADS": 8}),
           dict(name="multi host untouched", parm={"LSB_SUB_NUM_PROCESSORS": 64}, expect_exit=0, check=["emod == {}"]),
           dict(name="user value kept", parm={"LSB_SUB_NUM_PROCESSORS": 8, "LSB_SUB_RES_REQ": "span[hosts=1]"}, env={"OMP_NUM_THREADS": 2}, expect_exit=0, check=["emod == {}"]),
           dict(name="serial", parm={}, expect_exit=0, envmod={"OMP_NUM_THREADS": 1})],
    caveats=["Hybrid MPI and OpenMP jobs need threads per task, not per job; such jobs should set OMP_NUM_THREADS themselves, which this esub respects."],
    keywords=["lsf OMP_NUM_THREADS", "lsf LSB_SUB_MODIFY_ENVFILE example", "lsf openmp too many threads", "lsf esub set environment variable"],
    related=["require-single-host-span", "clear-preload-variables", "module-environment-starter"],
),
dict(
    slug="default-job-group", app="jgroup", kind="esub", language="bash",
    title="Put every LSF job in a per-user job group",
    description="LSF esub that assigns jobs submitted without -g to a job group named after the user, so per-user job group limits and bulk operations apply.",
    category="defaults-autofill",
    summary="Job groups let you cap running jobs per group and act on many jobs at once, but only jobs submitted with -g belong to one. This esub files every job under a per-user group automatically.",
    how=["Skips jobs that already name a job group.",
         "Builds the group path from GROUP_PREFIX and the user name.",
         "Sets LSB_SUB2_JOB_GROUP in the modify file."],
    config=[("GROUP_PREFIX", "/users", "Parent job group. The job is placed in PREFIX/username.")],
    body=WHO + '''
is_bmod && exit 0
[ -n "$(parm LSB_SUB2_JOB_GROUP)" ] && exit 0
modify LSB_SUB2_JOB_GROUP "$GROUP_PREFIX/$USER_NAME"
exit 0
''',
    tests=[dict(name="assigned", parm={}, stubs={"id": "echo alice"}, expect_exit=0, modify={"LSB_SUB2_JOB_GROUP": "/users/alice"}),
           dict(name="explicit kept", parm={"LSB_SUB2_JOB_GROUP": "/proj/x"}, expect_exit=0, no_modify=True),
           dict(name="bmod", parm={"LSB_SUB_MODIFY": "Y"}, expect_exit=0, no_modify=True)],
    caveats=["The esub only files the job under a group. Create the parent group and set its job limit with the job group commands for a cap to take effect.",
             "A cluster-wide default job group puts everyone in one group; the esub is what makes it per user."],
    keywords=["lsf job group default", "bsub -g automatic", "lsf job group limit per user", "lsf esub LSB_SUB2_JOB_GROUP"],
    related=["default-project-from-group", "cap-user-priority", "throttle-submission-rate"],
),
# ------------------------------------------------------------ routing
dict(
    slug="route-gpu-jobs-to-gpu-queue", app="gpuq", kind="esub", language="bash",
    title="Route LSF jobs that request GPUs to the GPU queue",
    description="LSF esub that moves jobs with a -gpu option or an ngpus rusage into the GPU queue when no queue was named, and rejects GPU requests in CPU queues.",
    category="queue-routing",
    summary="Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts that have no GPUs. This esub puts GPU work in the right queue at submission.",
    how=["Detects a GPU request from LSB_SUB4_GPU_REQ or from ngpus in the -R string.",
         "If no queue was named, sets LSB_SUB_QUEUE to GPU_QUEUE.",
         "If a queue outside GPU_QUEUES was named, rejects the job with the queue to use."],
    config=[("GPU_QUEUE", "gpu", "Queue that GPU jobs are routed to."),
            ("GPU_QUEUES", "gpu gpu_debug gpu_interactive", "Space-separated queues where GPU requests are valid.")],
    body='''
gpu=$(parm LSB_SUB4_GPU_REQ)
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in *ngpus*) gpu=${gpu:-rusage} ;; esac
[ -z "$gpu" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -z "$queue" ]; then
    is_bmod && exit 0
    modify LSB_SUB_QUEUE "$GPU_QUEUE"
    exit 0
fi
in_list "$GPU_QUEUES" "$queue" && exit 0
reject "This job requests GPUs but queue '$queue' has none. Use -q $GPU_QUEUE."
''',
    tests=[dict(name="cpu job", parm={"LSB_SUB_RES_REQ": "rusage[mem=4G]"}, expect_exit=0, no_modify=True),
           dict(name="routed", parm={"LSB_SUB4_GPU_REQ": "num=1"}, expect_exit=0, modify={"LSB_SUB_QUEUE": "gpu"}),
           dict(name="rusage ngpus", parm={"LSB_SUB_RES_REQ": "rusage[ngpus_physical=2]"}, expect_exit=0, modify={"LSB_SUB_QUEUE": "gpu"}),
           dict(name="wrong queue", parm={"LSB_SUB4_GPU_REQ": "num=1", "LSB_SUB_QUEUE": "normal"}, expect_exit="abort", stderr="-q gpu"),
           dict(name="gpu debug ok", parm={"LSB_SUB4_GPU_REQ": "num=1", "LSB_SUB_QUEUE": "gpu_debug"}, expect_exit=0, no_modify=True)],
    caveats=["A job whose GPU request comes from the queue or application profile (GPU_REQ) has nothing in the job-level options and is not detected."],
    keywords=["lsf gpu queue routing", "bsub -gpu wrong queue", "lsf esub change queue", "lsf route gpu jobs"],
    related=["require-gpu-request-in-gpu-queue", "cap-gpus-per-job", "route-by-run-limit"],
),
dict(
    slug="route-by-run-limit", app="timeq", kind="esub", language="bash",
    title="Route LSF jobs to short, normal or long queues by run limit",
    description="LSF esub that picks the queue from the -W run limit when the user named no queue, so short jobs reach the fast queue without any extra option.",
    category="queue-routing",
    summary="Most users submit everything to the default queue, so five-minute jobs wait behind two-day ones even where a short queue exists. This esub sorts jobs by run limit at submission.",
    how=["Acts only on new submissions with no -q, or with -q set to the routing queue name.",
         "Walks the minutes:queue tiers in order and picks the first tier that covers the run limit.",
         "Rejects run limits longer than the last tier; jobs without a run limit go to NO_LIMIT_QUEUE."],
    config=[("TIERS", "120:short 2880:normal 10080:long", "Space-separated maxminutes:queue pairs, shortest first."),
            ("ROUTING_QUEUE", "auto", "Queue name that means 'choose for me'."),
            ("NO_LIMIT_QUEUE", "short", "Queue for jobs submitted without -W.")],
    body='''
is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -n "$queue" ] && [ "$queue" != "$ROUTING_QUEUE" ]; then
    exit 0
fi
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in *[!0-9]*) limit_s="" ;; esac
if [ -z "$limit_s" ]; then
    modify LSB_SUB_QUEUE "$NO_LIMIT_QUEUE"
    exit 0
fi
last=0
for tier in $TIERS; do
    last=${tier%%:*}
    if [ "$limit_s" -le $((last * 60)) ]; then
        modify LSB_SUB_QUEUE "${tier#*:}"
        exit 0
    fi
done
reject "Run limit of $((limit_s / 60)) minutes is longer than any queue allows ($last)."
''',
    tests=[dict(name="short", parm={"LSB_SUB_RLIMIT_RUN": 600}, expect_exit=0, modify={"LSB_SUB_QUEUE": "short"}),
           dict(name="long via routing queue", parm={"LSB_SUB_QUEUE": "auto", "LSB_SUB_RLIMIT_RUN": 300000}, expect_exit=0, modify={"LSB_SUB_QUEUE": "long"}),
           dict(name="explicit kept", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_RLIMIT_RUN": 600}, expect_exit=0, no_modify=True),
           dict(name="too long", parm={"LSB_SUB_RLIMIT_RUN": 9999999}, expect_exit="abort", stderr="longer than any queue"),
           dict(name="no limit", parm={}, expect_exit=0, modify={"LSB_SUB_QUEUE": "short"})],
    caveats=["A list of default queues in lsb.params lets LSF pick the first one that accepts the job, which covers simple cases without an esub."],
    keywords=["lsf route queue by run limit", "lsf short queue automatic", "lsf default queue by run limit", "lsf esub queue selection"],
    related=["cap-run-limit-by-queue", "route-by-slot-count", "route-large-memory-jobs"],
),
dict(
    slug="route-large-memory-jobs", app="memq", kind="esub", language="python",
    title="Route high-memory LSF jobs to the himem queue",
    description="LSF esub in Python that reads the rusage[mem=] value, sends jobs above standard host memory to the high-memory queue and keeps small jobs out of it.",
    category="queue-routing",
    summary="Large-memory hosts are few, so they should run the jobs that fit nowhere else. This esub routes by the memory reservation: big jobs go to the himem queue and small ones are refused there.",
    how=["Extracts the mem value from the rusage section and converts units such as GB to megabytes.",
         "Routes jobs above STANDARD_HOST_MB to HIMEM_QUEUE when no queue was named, and rejects them in other queues.",
         "Rejects jobs that name HIMEM_QUEUE but reserve less than the threshold."],
    config=[("STANDARD_HOST_MB", 256000, "Usable memory of a standard host in MB."),
            ("HIMEM_QUEUE", "himem", "Queue that serves the large-memory hosts."),
            ("DEFAULT_UNIT", "MB", "Unit of a bare number in rusage[mem=] on your cluster: KB, MB or GB."),
            ("BLOCK_SMALL_IN_HIMEM", True, "Reject jobs in the himem queue that would fit a standard host.")],
    imports="import re",
    body='''
UNITS = {"KB": 1.0 / 1024, "K": 1.0 / 1024, "MB": 1, "M": 1, "GB": 1024,
         "G": 1024, "TB": 1024 * 1024, "T": 1024 * 1024}


def mem_mb(resreq):
    m = re.search(r"rusage\\[(?:[^\\]]*[^a-z_])?mem\\s*=\\s*([0-9.]+)\\s*([A-Za-z]*)",
                  resreq)
    if not m:
        return None
    unit = (m.group(2) or DEFAULT_UNIT).upper()
    return float(m.group(1)) * UNITS.get(unit, 1)


def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    mem = mem_mb(parms.get("LSB_SUB_RES_REQ", ""))
    queue = parms.get("LSB_SUB_QUEUE", "")
    if mem is not None and mem > STANDARD_HOST_MB:
        if not queue:
            modify("LSB_SUB_QUEUE", HIMEM_QUEUE)
        elif queue != HIMEM_QUEUE:
            reject("A reservation of %.0f MB does not fit hosts of queue '%s'. "
                   "Use -q %s." % (mem, queue, HIMEM_QUEUE))
    elif queue == HIMEM_QUEUE and BLOCK_SMALL_IN_HIMEM:
        reject("Queue '%s' is for jobs above %d MB; this job reserves %s."
               % (HIMEM_QUEUE, STANDARD_HOST_MB,
                  "no memory" if mem is None else "%.0f MB" % mem))


if __name__ == "__main__":
    main()
''',
    tests=[dict(name="small stays", parm={"LSB_SUB_RES_REQ": "rusage[mem=4000]"}, expect_exit=0, no_modify=True),
           dict(name="big routed", parm={"LSB_SUB_RES_REQ": "rusage[mem=900GB]"}, expect_exit=0, modify={"LSB_SUB_QUEUE": "himem"}),
           dict(name="big in normal", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_RES_REQ": "rusage[mem=900G]"}, expect_exit="abort", stderr="-q himem"),
           dict(name="small in himem", parm={"LSB_SUB_QUEUE": "himem", "LSB_SUB_RES_REQ": "rusage[mem=4000]"}, expect_exit="abort", stderr="above 256000"),
           dict(name="no mem in himem", parm={"LSB_SUB_QUEUE": "himem"}, expect_exit="abort", stderr="no memory")],
    caveats=["With per-task reservation the value is per slot; multiply by slots yourself or route on the -M limit instead."],
    keywords=["lsf himem queue", "lsf route by memory", "lsf large memory hosts policy", "lsf rusage mem parse"],
    related=["cap-memory-limit", "route-by-run-limit", "route-gpu-jobs-to-gpu-queue"],
),
dict(
    slug="route-interactive-jobs", app="iq", kind="esub", language="bash",
    title="Route interactive LSF jobs to the interactive queue",
    description="LSF esub that sends bsub -I, -Ip and -Is sessions to the interactive queue when no queue is named and rejects them in batch-only queues.",
    category="queue-routing",
    summary="Interactive sessions need to start at once, which only works on a pool kept free for them. This esub steers interactive submissions to that queue and keeps them out of batch queues.",
    how=["Detects interactive submissions from LSB_SUB_INTERACTIVE.",
         "Sets the queue to INTERACTIVE_QUEUE when the user named none.",
         "Rejects interactive jobs in queues that are not on the allowed list."],
    config=[("INTERACTIVE_QUEUE", "interactive", "Queue for interactive sessions."),
            ("ALSO_ALLOWED", "debug gpu_interactive", "Other queues that accept interactive jobs.")],
    body='''
[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] || exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -z "$queue" ]; then
    modify LSB_SUB_QUEUE "$INTERACTIVE_QUEUE"
    exit 0
fi
[ "$queue" = "$INTERACTIVE_QUEUE" ] && exit 0
in_list "$ALSO_ALLOWED" "$queue" && exit 0
reject "Interactive jobs are not accepted in queue '$queue'. Use bsub -q $INTERACTIVE_QUEUE -Is ..."
''',
    tests=[dict(name="batch", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0, no_modify=True),
           dict(name="routed", parm={"LSB_SUB_INTERACTIVE": "Y", "LSB_SUB_PTY_SHELL": "Y"}, expect_exit=0, modify={"LSB_SUB_QUEUE": "interactive"}),
           dict(name="wrong queue", parm={"LSB_SUB_INTERACTIVE": "Y", "LSB_SUB_QUEUE": "long"}, expect_exit="abort", stderr="-q interactive"),
           dict(name="debug ok", parm={"LSB_SUB_INTERACTIVE": "Y", "LSB_SUB_QUEUE": "debug"}, expect_exit=0, no_modify=True)],
    caveats=["INTERACTIVE=NO and INTERACTIVE=ONLY in lsb.queues enforce the same split on the server side; keep them set and use the esub for the automatic routing."],
    keywords=["lsf interactive queue", "bsub -Is routing", "lsf INTERACTIVE=ONLY", "lsf esub interactive job"],
    related=["cap-interactive-run-limit", "route-by-run-limit", "route-gpu-jobs-to-gpu-queue"],
),
dict(
    slug="route-by-slot-count", app="sizeq", kind="esub", language="bash",
    title="Route LSF jobs by slot count",
    description="LSF esub that sends serial and small jobs to one queue and large parallel jobs to another, based on bsub -n, when the user did not pick a queue.",
    category="queue-routing",
    summary="Serial jobs scattered over every host fragment the cluster so that large parallel jobs cannot find whole hosts. Splitting the two into queues bound to different host pools keeps both moving.",
    how=["Acts only on new submissions that name no queue.",
         "Reads the slot count from LSB_SUB_NUM_PROCESSORS, treating a missing value as 1.",
         "Sets the queue to SMALL_QUEUE up to the threshold and LARGE_QUEUE above it."],
    config=[("SMALL_MAX_SLOTS", 16, "Jobs with at most this many slots go to SMALL_QUEUE."),
            ("SMALL_QUEUE", "small", "Queue for serial and small jobs."),
            ("LARGE_QUEUE", "parallel", "Queue for larger jobs.")],
    body='''
is_bmod && exit 0
[ -n "$(parm LSB_SUB_QUEUE)" ] && exit 0
n=$(parm LSB_SUB_MAX_NUM_PROCESSORS)
[ -z "$n" ] && n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) n=1 ;; esac
if [ "${n:-1}" -le "$SMALL_MAX_SLOTS" ]; then
    modify LSB_SUB_QUEUE "$SMALL_QUEUE"
else
    modify LSB_SUB_QUEUE "$LARGE_QUEUE"
fi
exit 0
''',
    tests=[dict(name="serial", parm={}, expect_exit=0, modify={"LSB_SUB_QUEUE": "small"}),
           dict(name="large", parm={"LSB_SUB_NUM_PROCESSORS": 256, "LSB_SUB_MAX_NUM_PROCESSORS": 256}, expect_exit=0, modify={"LSB_SUB_QUEUE": "parallel"}),
           dict(name="explicit kept", parm={"LSB_SUB_QUEUE": "debug", "LSB_SUB_NUM_PROCESSORS": 256}, expect_exit=0, no_modify=True)],
    keywords=["lsf route by slots", "lsf serial and parallel queues", "lsf serial jobs fragment hosts", "bsub -n queue selection"],
    related=["route-by-run-limit", "cap-slots-per-job", "require-single-host-span"],
),
# ------------------------------------------------------- projects/accounting
dict(
    slug="require-project", app="needproj", kind="esub", language="bash",
    title="Require a project on every LSF job",
    description="LSF esub that rejects bsub without -P, or with the placeholder project, and optionally checks the name against a pattern, so all usage is attributable.",
    category="accounting-projects",
    summary="Usage recorded under the default project cannot be charged or reported. This esub makes the project mandatory and checks that it looks like one of yours.",
    how=["Reads LSB_SUB_PROJECT_NAME from the parameter file.",
         "Rejects new submissions where it is missing or equal to the placeholder.",
         "Rejects names that do not match PROJECT_PATTERN."],
    config=[("PROJECT_PATTERN", "^[a-z]+[0-9]{3,6}$", "Extended regular expression a project name must match. Empty accepts any name."),
            ("PLACEHOLDER", "default", "Project LSF records when none is given."),
            ("EXEMPT_QUEUES", "debug", "Space-separated queues that do not need a project.")],
    body='''
is_bmod && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
project=$(parm LSB_SUB_PROJECT_NAME)
if [ -z "$project" ] || [ "$project" = "$PLACEHOLDER" ]; then
    reject "No project given. Submit with: bsub -P <project> ..."
fi
if [ -n "$PROJECT_PATTERN" ] && ! printf '%s' "$project" | grep -Eq "$PROJECT_PATTERN"; then
    reject "Project '$project' is not a valid project name."
fi
exit 0
''',
    tests=[dict(name="valid", parm={"LSB_SUB_PROJECT_NAME": "proj123"}, expect_exit=0),
           dict(name="missing", parm={}, expect_exit="abort", stderr="bsub -P"),
           dict(name="bad format", parm={"LSB_SUB_PROJECT_NAME": "My Project"}, expect_exit="abort", stderr="not a valid"),
           dict(name="debug exempt", parm={"LSB_SUB_QUEUE": "debug"}, expect_exit=0)],
    caveats=["A default project can also come from cluster configuration or the user's environment; check on your version whether such a value appears in the parameter file before making the esub mandatory."],
    keywords=["lsf require project", "bsub -P mandatory", "lsf esub project check", "lsf accounting project enforce"],
    related=["validate-project-membership", "default-project-from-group", "lock-project-on-bmod"],
),
dict(
    slug="validate-project-membership", app="projmem", kind="esub", language="bash",
    title="Check LSF projects against a membership file",
    description="LSF esub that accepts a job only if the submitter is listed as a member of the -P project in a flat file, and fills in the project when there is just one.",
    category="accounting-projects",
    summary="A format check does not stop a user charging work to another group's project. This esub checks membership against a file exported from your allocation database.",
    how=["Reads the membership file: one line per project followed by its users.",
         "If the job names a project, rejects unless the user is on that line.",
         "If none is named and the user belongs to exactly one project, sets it; otherwise asks the user to choose."],
    config=[("MEMBERSHIP_FILE", "/shared/lsf/site/project_members", "Text file of 'project: user1 user2 ...' lines, readable by all users."),
            ("FAIL_OPEN", 1, "Accept jobs when the file is unreadable (1) or reject them (0).")],
    body=WHO + '''
is_bmod && exit 0
if [ ! -r "$MEMBERSHIP_FILE" ]; then
    [ "$FAIL_OPEN" = 1 ] && exit 0
    reject "Project membership data is unavailable; try again later."
fi
mine=$(sed 's/#.*//' "$MEMBERSHIP_FILE" | awk -F: -v u="$USER_NAME" '
    NF >= 2 { n = split($2, users, " "); for (i = 1; i <= n; i++) if (users[i] == u) { gsub(/ /, "", $1); print $1 } }' | tr '\\n' ' ')
mine=${mine% }
project=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$project" ] && [ "$project" != "default" ]; then
    in_list "$mine" "$project" && exit 0
    reject "You are not a member of project '$project'. Your projects: ${mine:-none}"
fi
set -- $mine
case $# in
    0) reject "You do not belong to any project; contact the administrators." ;;
    1) modify LSB_SUB_PROJECT_NAME "$1" ;;
    *) reject "You belong to several projects ($mine). Choose one with bsub -P." ;;
esac
exit 0
''',
    tests=[dict(name="member", cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, files={"{tmp}/m": "proj123: alice bob\nproj456: bob # note\n"}, stubs={"id": "echo alice"}, parm={"LSB_SUB_PROJECT_NAME": "proj123"}, expect_exit=0, no_modify=True),
           dict(name="not member", cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, stubs={"id": "echo alice"}, parm={"LSB_SUB_PROJECT_NAME": "proj456"}, expect_exit="abort", stderr="proj123"),
           dict(name="auto fill", cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, stubs={"id": "echo alice"}, parm={}, expect_exit=0, modify={"LSB_SUB_PROJECT_NAME": "proj123"}),
           dict(name="ambiguous", cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, stubs={"id": "echo bob"}, parm={}, expect_exit="abort", stderr="several"),
           dict(name="file missing", cfg={"MEMBERSHIP_FILE": "{tmp}/none"}, parm={"LSB_SUB_PROJECT_NAME": "x"}, expect_exit=0)],
    caveats=["The file must be readable by every user because the esub runs as the submitter, so do not put anything confidential in it.",
             "A user can bypass a client-side check; reconcile lsb.acct against membership in your reports."],
    keywords=["lsf validate project", "lsf project membership esub", "lsf charge wrong project", "lsf allocation project check"],
    related=["require-project", "check-allocation-balance", "default-project-from-group"],
),
dict(
    slug="check-allocation-balance", app="balance", kind="esub", language="python",
    title="Reject LSF jobs that exceed the project's allocation",
    description="LSF esub in Python that prices a job as slots times run limit and rejects it when the project's remaining core-hours in a ledger file are too low.",
    category="accounting-projects",
    summary="Without a balance check a project can queue far more work than it has hours for and discover it only in the quarterly report. This esub compares each job's maximum cost with the remaining balance.",
    how=["Computes the cost as slots times run limit in hours.",
         "Reads the remaining core-hours for the job's project from a JSON ledger file.",
         "Rejects the job when the cost is above the balance, or when the project has no entry and UNKNOWN_PROJECT_OK is False."],
    config=[("LEDGER_FILE", "/shared/lsf/site/allocations.json", "JSON object mapping project to remaining core-hours, readable by all users."),
            ("UNKNOWN_PROJECT_OK", False, "Accept jobs whose project is not in the ledger."),
            ("FAIL_OPEN", True, "Accept jobs when the ledger cannot be read.")],
    imports="import json",
    body='''
def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    project = parms.get("LSB_SUB_PROJECT_NAME", "")
    limit = parms.get("LSB_SUB_RLIMIT_RUN", "")
    if not project or not limit.isdigit():
        return  # other esubs require these; nothing to price
    try:
        with open(LEDGER_FILE) as fh:
            ledger = json.load(fh)
    except (IOError, OSError, ValueError):
        if FAIL_OPEN:
            return
        reject("Allocation data is unavailable; try again later.")
    if project not in ledger:
        if UNKNOWN_PROJECT_OK:
            return
        reject("Project '%s' has no allocation." % project)
    slots = parms.get("LSB_SUB_MAX_NUM_PROCESSORS") or \\
        parms.get("LSB_SUB_NUM_PROCESSORS") or "1"
    slots = int(slots) if slots.isdigit() else 1
    cost = slots * int(limit) / 3600.0
    left = float(ledger[project])
    if cost > left:
        reject("This job could use %.0f core-hours but project '%s' has %.0f "
               "left. Request less time or fewer slots." % (cost, project, left))


if __name__ == "__main__":
    main()
''',
    tests=[dict(name="enough", cfg={"LEDGER_FILE": "{tmp}/l.json"}, files={"{tmp}/l.json": '{"proj123": 1000}'}, parm={"LSB_SUB_PROJECT_NAME": "proj123", "LSB_SUB_NUM_PROCESSORS": 32, "LSB_SUB_RLIMIT_RUN": 36000}, expect_exit=0),
           dict(name="too expensive", cfg={"LEDGER_FILE": "{tmp}/l.json"}, files={"{tmp}/l.json": '{"proj123": 100}'}, parm={"LSB_SUB_PROJECT_NAME": "proj123", "LSB_SUB_NUM_PROCESSORS": 32, "LSB_SUB_RLIMIT_RUN": 36000}, expect_exit="abort", stderr="320 core-hours"),
           dict(name="unknown project", cfg={"LEDGER_FILE": "{tmp}/l.json"}, files={"{tmp}/l.json": "{}"}, parm={"LSB_SUB_PROJECT_NAME": "zzz", "LSB_SUB_RLIMIT_RUN": 3600}, expect_exit="abort", stderr="no allocation"),
           dict(name="ledger missing", cfg={"LEDGER_FILE": "{tmp}/none"}, parm={"LSB_SUB_PROJECT_NAME": "proj123", "LSB_SUB_RLIMIT_RUN": 3600}, expect_exit=0)],
    caveats=["Each job is priced on its own; many pending jobs can together exceed the balance.",
             "Something outside this esub must keep the ledger current, for example a nightly job that reads lsb.acct."],
    keywords=["lsf allocation check", "lsf core hours balance esub", "lsf reject job no budget", "lsf project budget"],
    related=["validate-project-membership", "require-project", "require-run-limit"],
),
dict(
    slug="lock-project-on-bmod", app="lockproj", kind="esub", language="bash",
    title="Lock the LSF project and user group after submission",
    description="LSF esub that rejects bmod requests which change a job's project or user group, so charges cannot be moved to another account after the fact.",
    category="accounting-projects",
    summary="Checking the project at submission means little if bmod -P can swap it afterwards. This esub freezes the charging options for everyone except the administrators you list.",
    how=["Acts only on bmod requests.",
         "Checks whether the request carries a project or a user group.",
         "Rejects it unless the user is in ADMINS."],
    config=[("ADMINS", "lsfadmin", "Space-separated users allowed to change project and user group."),
            ("LOCK_USER_GROUP", 1, "Also lock bmod -G.")],
    body=WHO + '''
[ "$(parm LSB_SUB_MODIFY)" = "Y" ] || exit 0
in_list "$ADMINS" "$USER_NAME" && exit 0
if [ -n "$(parm LSB_SUB_PROJECT_NAME)" ]; then
    reject "The project of a submitted job cannot be changed. Kill and resubmit the job."
fi
if [ "$LOCK_USER_GROUP" = 1 ] && [ -n "$(parm LSB_SUB_USER_GROUP)" ]; then
    reject "The user group of a submitted job cannot be changed. Kill and resubmit the job."
fi
exit 0
''',
    tests=[dict(name="submission", parm={"LSB_SUB_PROJECT_NAME": "proj123"}, expect_exit=0),
           dict(name="bmod project", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_PROJECT_NAME": "proj999"}, expect_exit="abort", stderr="project"),
           dict(name="bmod group", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_USER_GROUP": "other"}, expect_exit="abort", stderr="user group"),
           dict(name="bmod other", parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_JOB_NAME": "x"}, expect_exit=0),
           dict(name="admin", cfg={"ADMINS": "root"}, parm={"LSB_SUB_MODIFY": "Y", "LSB_SUB_PROJECT_NAME": "proj999"}, expect_exit=0)],
    keywords=["lsf bmod -P restrict", "lsf lock project after submit", "lsf esub bmod check", "lsf change project running job"],
    related=["require-project", "block-bmod-run-limit-increase", "validate-project-membership"],
),
# ---------------------------------------------------------- fairness
dict(
    slug="cap-user-priority", app="maxprio", kind="esub", language="bash",
    title="Cap the priority users can give their own LSF jobs",
    description="LSF esub that clamps or rejects bsub -sp user priority values above a ceiling for ordinary users, leaving higher values to administrators.",
    category="priority-fairness",
    summary="With user-assigned job priority enabled, everyone soon submits at the maximum and the feature stops meaning anything. This esub keeps ordinary users below a ceiling so that higher values stay available for real urgency.",
    how=["Reads LSB_SUB2_JOB_PRIORITY from bsub -sp or bmod -sp.",
         "Leaves values at or below MAX_USER_PRIORITY alone.",
         "Clamps higher values to the ceiling, or rejects them when REJECT is 1."],
    config=[("MAX_USER_PRIORITY", 50, "Highest -sp value an ordinary user may set."),
            ("REJECT", 0, "Set to 1 to reject instead of clamping."),
            ("ADMINS", "lsfadmin", "Space-separated users who may set any priority.")],
    body=WHO + '''
prio=$(parm LSB_SUB2_JOB_PRIORITY)
[ -z "$prio" ] && exit 0
case "$prio" in *[!0-9]*) exit 0 ;; esac
in_list "$ADMINS" "$USER_NAME" && exit 0
[ "$prio" -le "$MAX_USER_PRIORITY" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Priorities above $MAX_USER_PRIORITY are reserved for administrators."
fi
modify LSB_SUB2_JOB_PRIORITY "$MAX_USER_PRIORITY"
echo "Priority lowered to $MAX_USER_PRIORITY (site maximum for users)." >&2
exit 0
''',
    tests=[dict(name="no priority", parm={}, expect_exit=0, no_modify=True),
           dict(name="within", parm={"LSB_SUB2_JOB_PRIORITY": 20}, expect_exit=0, no_modify=True),
           dict(name="clamped", parm={"LSB_SUB2_JOB_PRIORITY": 100}, expect_exit=0, modify={"LSB_SUB2_JOB_PRIORITY": 50}),
           dict(name="rejected", cfg={"REJECT": 1}, parm={"LSB_SUB2_JOB_PRIORITY": 100}, expect_exit="abort", stderr="reserved"),
           dict(name="admin", cfg={"ADMINS": "root"}, parm={"LSB_SUB2_JOB_PRIORITY": 100}, expect_exit=0, no_modify=True)],
    caveats=["User-assigned priority only exists when MAX_USER_PRIORITY is set in lsb.params, and that value is the ceiling LSF itself enforces for ordinary users. Set the knob here lower than that."],
    keywords=["lsf bsub -sp limit", "lsf user priority cap", "lsf MAX_USER_PRIORITY", "lsf job priority abuse"],
    related=["throttle-submission-rate", "default-job-group", "defer-large-jobs-to-off-hours"],
),
dict(
    slug="throttle-submission-rate", app="rate", kind="esub", language="bash",
    title="Throttle LSF job submissions per user per minute",
    description="LSF esub that counts a user's recent bsub calls in a small state file and rejects submissions above a per-minute rate, pointing to job arrays.",
    category="priority-fairness",
    summary="A shell loop that calls bsub ten thousand times slows mbatchd for everyone. This esub catches runaway loops by limiting how many submissions a user can make per minute.",
    how=["Keeps one state file per user with the timestamps of recent submissions.",
         "Drops entries older than WINDOW_SECONDS and counts the rest.",
         "Rejects when the count has reached MAX_PER_WINDOW; otherwise appends the current time."],
    config=[("MAX_PER_WINDOW", 60, "Submissions allowed per user per window."),
            ("WINDOW_SECONDS", 60, "Length of the window."),
            ("STATE_DIR", "/var/tmp/lsf_submit_rate", "Directory for per-user state files on the submission host. Create it with mode 1777.")],
    body=WHO + '''
is_bmod && exit 0
[ -d "$STATE_DIR" ] && [ -w "$STATE_DIR" ] || exit 0
state="$STATE_DIR/$USER_NAME"
now=$(date +%s)
recent=""
count=0
if [ -r "$state" ]; then
    while read -r stamp; do
        case "$stamp" in ''|*[!0-9]*) continue ;; esac
        if [ $((now - stamp)) -lt "$WINDOW_SECONDS" ]; then
            recent="$recent$stamp
"
            count=$((count + 1))
        fi
    done < "$state"
fi
if [ "$count" -ge "$MAX_PER_WINDOW" ]; then
    reject "Too many submissions: $count in the last $WINDOW_SECONDS seconds." \\
        "Use a job array (bsub -J \\"name[1-N]\\") for many similar jobs."
fi
printf '%s%s\\n' "$recent" "$now" > "$state"
exit 0
''',
    tests=[dict(name="first", cfg={"STATE_DIR": "{tmp}/rate"}, dirs=["{tmp}/rate"], stubs={"date": "echo 1000000", "id": "echo alice"}, parm={}, expect_exit=0, check=["read(tmp + '/rate/alice') == '1000000\\n'"]),
           dict(name="over limit", cfg={"STATE_DIR": "{tmp}/rate", "MAX_PER_WINDOW": 3}, files={"{tmp}/rate/alice": "999990\n999995\n999999\n"}, stubs={"date": "echo 1000000", "id": "echo alice"}, parm={}, expect_exit="abort", stderr="job array"),
           dict(name="old entries expire", cfg={"STATE_DIR": "{tmp}/rate", "MAX_PER_WINDOW": 3}, files={"{tmp}/rate/alice": "900000\n900001\n900002\n"}, stubs={"date": "echo 1000000", "id": "echo alice"}, parm={}, expect_exit=0, check=["read(tmp + '/rate/alice') == '1000000\\n'"]),
           dict(name="no state dir", cfg={"STATE_DIR": "{tmp}/none"}, parm={}, expect_exit=0)],
    caveats=["The state file belongs to the user, who can delete it. This stops accidental loops, which is the common case, not deliberate flooding.",
             "State is per submission host; a user on two login hosts gets two allowances."],
    keywords=["lsf bsub loop overload", "lsf submission rate limit", "lsf throttle bsub", "lsf mbatchd slow many submissions"],
    related=["cap-array-size", "cap-user-priority", "block-suspended-users"],
),
dict(
    slug="block-suspended-users", app="suspend", kind="esub", language="bash",
    title="Block LSF submissions from suspended users",
    description="LSF esub that rejects jobs from users listed in a suspension file and shows each the reason recorded for them, with optional expiry dates.",
    category="priority-fairness",
    summary="When an account is suspended from the batch system the user should see why, not a bare permission error. This esub reads a small file of suspended users, reasons and optional end dates.",
    how=["Looks for a line in the suspension file that starts with the user's name.",
         "Ignores the entry if its expiry date has passed.",
         "Rejects the submission with the reason text from the file."],
    config=[("SUSPEND_FILE", "/shared/lsf/site/suspended_users", "Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry."),
            ("CONTACT", "the administrators", "Who to contact, shown in the message.")],
    body=WHO + '''
[ -r "$SUSPEND_FILE" ] || exit 0
today=$(date +%Y-%m-%d)
while read -r user until reason; do
    [ "$user" = "$USER_NAME" ] || continue
    if [ "$until" != "-" ] && [ "$until" \\< "$today" ]; then
        continue
    fi
    reject "Your account is suspended from submitting jobs: ${reason:-no reason recorded}." \\
        "Contact $CONTACT."
done < "$SUSPEND_FILE"
exit 0
''',
    tests=[dict(name="no file", cfg={"SUSPEND_FILE": "{tmp}/none"}, parm={}, expect_exit=0),
           dict(name="suspended", cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "# user until reason\nalice - running jobs on login hosts\n"}, stubs={"id": "echo alice"}, parm={}, expect_exit="abort", stderr="login hosts"),
           dict(name="expired", cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "alice 2020-01-01 old issue\n"}, stubs={"id": "echo alice", "date": "echo 2027-01-01"}, parm={}, expect_exit=0),
           dict(name="someone else", cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "bob - reason\n"}, stubs={"id": "echo alice"}, parm={}, expect_exit=0)],
    caveats=["For a suspension the user cannot bypass, also restrict the user on the server side, in the queue and user configuration.",
             "Pending and running jobs are not touched."],
    keywords=["lsf block user", "lsf suspend user submissions", "lsf ban user esub", "lsf deny user with message"],
    related=["block-root-submissions", "submission-freeze-switch", "throttle-submission-rate"],
),
dict(
    slug="defer-large-jobs-to-off-hours", app="nightly", kind="esub", language="bash",
    title="Start large LSF jobs only outside business hours",
    description="LSF esub that gives jobs above a slot count a begin time at the end of the working day when they are submitted during weekday business hours.",
    category="priority-fairness",
    summary="Reserving slots for one very large job during the day idles hosts just when short and interactive work is busiest. This esub lets big jobs queue at any time but not start before the evening.",
    how=["Ignores jobs at or below BIG_JOB_SLOTS and jobs that already have a begin time.",
         "Checks whether the current time falls inside the weekday busy window.",
         "If so, sets LSB_SUB_BEGIN_TIME to today's end of the window and tells the user."],
    config=[("BIG_JOB_SLOTS", 512, "Jobs with more slots than this are deferred."),
            ("BUSY_START_HOUR", 8, "Start of the busy window, local time, 24h."),
            ("BUSY_END_HOUR", 18, "End of the busy window."),
            ("EXEMPT_QUEUES", "priority", "Space-separated queues never deferred.")],
    body='''
is_bmod && exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
[ "${n:-1}" -le "$BIG_JOB_SLOTS" ] && exit 0
[ -n "$(parm LSB_SUB_BEGIN_TIME)" ] && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
dow=$(date +%u)          # 1 = Monday ... 7 = Sunday
hour=$(date +%H)
hour=${hour#0}
[ "$dow" -ge 6 ] && exit 0
if [ "${hour:-0}" -lt "$BUSY_START_HOUR" ] || [ "${hour:-0}" -ge "$BUSY_END_HOUR" ]; then
    exit 0
fi
midnight=$(date -d "today 00:00" +%s)
begin=$((midnight + BUSY_END_HOUR * 3600))
modify LSB_SUB_BEGIN_TIME "$begin"
echo "Jobs above $BIG_JOB_SLOTS slots start after ${BUSY_END_HOUR}:00 on weekdays;" \\
    "begin time set accordingly." >&2
exit 0
''',
    tests=[dict(name="small job", parm={"LSB_SUB_NUM_PROCESSORS": 16}, expect_exit=0, no_modify=True),
           dict(name="big job daytime", parm={"LSB_SUB_NUM_PROCESSORS": 2048}, stubs={"date": "case \"$*\" in *%u*) echo 2 ;; *%H*) echo 09 ;; *) echo 1800230400 ;; esac"}, expect_exit=0, modify={"LSB_SUB_BEGIN_TIME": 1800295200}, stderr="begin time set"),
           dict(name="big job evening", parm={"LSB_SUB_NUM_PROCESSORS": 2048}, stubs={"date": "case \"$*\" in *%u*) echo 2 ;; *%H*) echo 21 ;; *) echo 1800230400 ;; esac"}, expect_exit=0, no_modify=True),
           dict(name="weekend", parm={"LSB_SUB_NUM_PROCESSORS": 2048}, stubs={"date": "case \"$*\" in *%u*) echo 6 ;; *%H*) echo 10 ;; *) echo 1800230400 ;; esac"}, expect_exit=0, no_modify=True)],
    caveats=["Uses GNU date (date -d). The time zone is that of the submission host.",
             "A queue-level DISPATCH_WINDOW applies the same idea to a whole queue; the esub does it by job size."],
    keywords=["lsf run large jobs at night", "lsf esub begin time", "lsf DISPATCH_WINDOW by job size", "lsf business hours policy"],
    related=["cap-deferred-start-time", "hold-jobs-crossing-maintenance", "cap-slots-per-job"],
),
]
