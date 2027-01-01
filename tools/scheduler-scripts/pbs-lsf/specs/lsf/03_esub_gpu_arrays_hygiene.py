WHO = '''USER_NAME=$(id -un)
'''
GPUNUM = '''# Number of GPUs asked for with -gpu "num=N[...]"; "-" or an empty string
# means the site default of one.
gpu_num() {
    case "$1" in
        ""|-) echo 1 ;;
        *num=*) printf '%s' "$1" | sed -n 's/.*num=\\([0-9][0-9]*\\).*/\\1/p' ;;
        *) echo 1 ;;
    esac
}
'''
ARRAY = '''# Print "start end sSTEP" for a job name such as name[1-100:2]%10 (the step
# keeps an "s" prefix so an absent step is still a word). Prints nothing
# when the name has no array index list.
array_spec() {
    printf '%s' "$1" | sed -n 's/^[^[]*\\[\\([0-9][0-9]*\\)-\\([0-9][0-9]*\\)\\(:\\([0-9][0-9]*\\)\\)\\{0,1\\}[^]]*\\]\\(%[0-9][0-9]*\\)\\{0,1\\}$/\\1 \\2 s\\4/p'
}
'''

SCRIPTS = [
dict(
    slug="require-gpu-request-in-gpu-queue", app="needgpu", kind="esub", language="bash",
    title="Keep CPU-only jobs out of the LSF GPU queue",
    description="LSF esub that rejects jobs submitted to GPU queues without a -gpu option or an ngpus rusage, so GPU hosts are not filled with CPU-only work.",
    category="gpu-policy",
    summary="GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and leave the GPUs idle but unreachable. This esub requires a GPU request in the GPU queues.",
    how=["Applies to queues listed in GPU_QUEUES.",
         "Looks for a -gpu option in LSB_SUB4_GPU_REQ or ngpus in the -R string.",
         "Rejects jobs that have neither, unless the queue supplies a default GPU request."],
    config=[("GPU_QUEUES", "gpu gpu_debug", "Space-separated queues that serve GPU hosts."),
            ("QUEUE_HAS_DEFAULT_GPU_REQ", 0, "Set to 1 if the queues define GPU_REQ, so a job without -gpu still gets a GPU."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users allowed to run CPU-only jobs there.")],
    body=WHO + '''
is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
in_list "$GPU_QUEUES" "$queue" || exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
[ "$QUEUE_HAS_DEFAULT_GPU_REQ" = 1 ] && exit 0
[ -n "$(parm LSB_SUB4_GPU_REQ)" ] && exit 0
case "$(parm LSB_SUB_RES_REQ)" in *ngpus*) exit 0 ;; esac
reject "Queue '$queue' is for GPU jobs. Request GPUs, for example:" \\
    "bsub -q $queue -gpu \\"num=1\\" ..."
''',
    tests=[dict(name="gpu job", parm={"LSB_SUB_QUEUE": "gpu", "LSB_SUB4_GPU_REQ": "num=1:mode=exclusive_process"}, expect_exit=0),
           dict(name="cpu job in gpu queue", parm={"LSB_SUB_QUEUE": "gpu"}, expect_exit="abort", stderr="-gpu"),
           dict(name="cpu queue", parm={"LSB_SUB_QUEUE": "normal"}, expect_exit=0),
           dict(name="queue default", cfg={"QUEUE_HAS_DEFAULT_GPU_REQ": 1}, parm={"LSB_SUB_QUEUE": "gpu"}, expect_exit=0)],
    keywords=["lsf gpu queue cpu only jobs", "lsf require -gpu", "lsf gpu hosts idle gpus", "lsf gpu policy esub"],
    related=["route-gpu-jobs-to-gpu-queue", "cap-gpus-per-job", "force-gpu-exclusive-mode"],
),
dict(
    slug="cap-gpus-per-job", app="maxgpu", kind="esub", language="bash",
    title="Cap the GPUs one LSF job can request",
    description="LSF esub that reads num= from the bsub -gpu string and rejects jobs asking for more GPUs than a per-queue limit allows, naming both numbers.",
    category="gpu-policy",
    summary="GPUs are the scarcest resource on most clusters, and one job holding all of them blocks every other user for its whole run limit. This esub sets a per-job ceiling by queue.",
    how=["Extracts the GPU count from the num= keyword of LSB_SUB4_GPU_REQ.",
         "Looks up the limit for the job's queue.",
         "Rejects the job when the count is above the limit."],
    config=[("MAX_GPUS", "gpu_debug:1 gpu_interactive:1 gpu:8", "Space-separated queue:count pairs."),
            ("DEFAULT_MAX_GPUS", 4, "Limit for queues not listed.")],
    body=GPUNUM + '''
req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
num=$(gpu_num "$req")
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_GPUS" "$queue" "$DEFAULT_MAX_GPUS")
if [ "${num:-1}" -gt "$limit" ]; then
    reject "Job requests $num GPUs; queue '${queue:-default}' allows $limit per job."
fi
exit 0
''',
    tests=[dict(name="within", parm={"LSB_SUB_QUEUE": "gpu", "LSB_SUB4_GPU_REQ": "num=4:mode=shared"}, expect_exit=0),
           dict(name="over", parm={"LSB_SUB_QUEUE": "gpu", "LSB_SUB4_GPU_REQ": "num=16"}, expect_exit="abort", stderr="16 GPUs"),
           dict(name="debug", parm={"LSB_SUB_QUEUE": "gpu_debug", "LSB_SUB4_GPU_REQ": "mode=shared:num=2"}, expect_exit="abort", stderr="allows 1"),
           dict(name="default request", parm={"LSB_SUB_QUEUE": "gpu_debug", "LSB_SUB4_GPU_REQ": "-"}, expect_exit=0),
           dict(name="no gpu", parm={"LSB_SUB_QUEUE": "gpu"}, expect_exit=0)],
    caveats=["num= counts GPUs per host unless the request says per task. A multi-host job can therefore hold more GPUs than the number checked here.",
             "GPU requests written as rusage[ngpus_physical=N] in -R are not parsed by this esub."],
    keywords=["lsf max gpus per job", "bsub -gpu num limit", "lsf gpu hogging", "lsf esub LSB_SUB4_GPU_REQ"],
    related=["require-gpu-request-in-gpu-queue", "force-gpu-exclusive-mode", "require-gpu-option-syntax"],
),
dict(
    slug="force-gpu-exclusive-mode", app="gpuexcl", kind="esub", language="bash",
    title="Make LSF GPU jobs exclusive by default",
    description="LSF esub that adds j_exclusive=yes to bsub -gpu requests which do not set it, so two jobs are not placed on the same GPU unless the user asks.",
    category="gpu-policy",
    summary="In shared mode LSF may place several jobs on one GPU, and the second job then fails with out-of-memory or halves the first one's speed. This esub makes exclusive use the default while still honoring an explicit choice.",
    how=["Reads the -gpu string from LSB_SUB4_GPU_REQ.",
         "Leaves it alone if it already sets j_exclusive, or uses mode=exclusive_process, or the queue is in SHARED_QUEUES.",
         "Otherwise appends j_exclusive=yes and writes the new string to the modify file."],
    config=[("SHARED_QUEUES", "gpu_shared", "Space-separated queues where GPU sharing stays the default.")],
    body='''
req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
in_list "$SHARED_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
case "$req" in
    *j_exclusive=*|*mode=exclusive_process*) exit 0 ;;
    -) modify LSB_SUB4_GPU_REQ "num=1:j_exclusive=yes" ;;
    *) modify LSB_SUB4_GPU_REQ "$req:j_exclusive=yes" ;;
esac
exit 0
''',
    tests=[dict(name="added", parm={"LSB_SUB4_GPU_REQ": "num=2"}, expect_exit=0, modify={"LSB_SUB4_GPU_REQ": "num=2:j_exclusive=yes"}),
           dict(name="user chose no", parm={"LSB_SUB4_GPU_REQ": "num=2:j_exclusive=no"}, expect_exit=0, no_modify=True),
           dict(name="exclusive_process", parm={"LSB_SUB4_GPU_REQ": "num=1:mode=exclusive_process"}, expect_exit=0, no_modify=True),
           dict(name="default request", parm={"LSB_SUB4_GPU_REQ": "-"}, expect_exit=0, modify={"LSB_SUB4_GPU_REQ": "num=1:j_exclusive=yes"}),
           dict(name="shared queue", parm={"LSB_SUB_QUEUE": "gpu_shared", "LSB_SUB4_GPU_REQ": "num=2"}, expect_exit=0, no_modify=True)],
    caveats=["Setting j_exclusive=yes in LSB_GPU_REQ in lsf.conf or GPU_REQ in the queue gives a cluster or queue default without an esub, subject to how your version merges GPU requirements from different levels."],
    keywords=["lsf gpu j_exclusive", "lsf two jobs same gpu", "bsub -gpu exclusive default", "lsf gpu sharing policy"],
    related=["cap-gpus-per-job", "require-gpu-request-in-gpu-queue", "check-gpus-pre-exec"],
),
dict(
    slug="require-gpu-option-syntax", app="gpusyntax", kind="esub", language="bash",
    title="Require bsub -gpu instead of raw ngpus rusage strings",
    description="LSF esub that rejects GPU requests written as rusage[ngpus_physical=...] in -R and asks for the bsub -gpu option, which LSF can schedule and account fully.",
    category="gpu-policy",
    summary="GPU requests hidden in a -R rusage string bypass the -gpu handling that sets exclusivity, MPS and GPU affinity, and other policy scripts cannot read them reliably. This esub asks users to use -gpu.",
    how=["Searches the -R string for ngpus_physical, ngpus_shared or ngpus_excl_p in a rusage section.",
         "Rejects the job with the equivalent -gpu syntax.",
         "Accepts jobs that use -gpu, and everything in queues listed as exempt."],
    config=[("EXEMPT_QUEUES", "", "Space-separated queues where rusage-style GPU requests are still accepted.")],
    body='''
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *ngpus_physical*|*ngpus_shared*|*ngpus_excl_p*) ;;
    *) exit 0 ;;
esac
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
n=$(printf '%s' "$resreq" | sed -n 's/.*ngpus_[a-z_]*= *\\([0-9][0-9]*\\).*/\\1/p')
reject "Request GPUs with the -gpu option, not in -R. For example:" \\
    "bsub -gpu \\"num=${n:-1}\\" ..."
''',
    tests=[dict(name="rusage style", parm={"LSB_SUB_RES_REQ": "rusage[ngpus_physical=2]"}, expect_exit="abort", stderr="num=2"),
           dict(name="gpu option", parm={"LSB_SUB4_GPU_REQ": "num=2", "LSB_SUB_RES_REQ": "rusage[mem=8G]"}, expect_exit=0),
           dict(name="exempt queue", cfg={"EXEMPT_QUEUES": "legacy"}, parm={"LSB_SUB_QUEUE": "legacy", "LSB_SUB_RES_REQ": "rusage[ngpus_excl_p=1]"}, expect_exit=0)],
    caveats=["The -gpu option needs LSF 10.1 Fix Pack 6 or later with LSB_GPU_NEW_SYNTAX enabled. On older clusters rusage is the only way to ask for GPUs, so do not install this there."],
    keywords=["lsf ngpus_physical vs -gpu", "lsf gpu request syntax", "lsf LSB_GPU_NEW_SYNTAX", "lsf rusage ngpus reject"],
    related=["cap-gpus-per-job", "route-gpu-jobs-to-gpu-queue", "block-reserved-resources-in-resreq"],
),
# ------------------------------------------------------ arrays/interactive
dict(
    slug="cap-array-size", app="maxarray", kind="esub", language="bash",
    title="Cap the size of LSF job arrays per queue",
    description="LSF esub that parses the index range in bsub -J and rejects job arrays with more elements than a per-queue limit, reporting the count it found.",
    category="arrays-interactive",
    summary="The array size limit in lsb.params is one number for the whole cluster. This esub applies per-queue limits, so a debug queue can refuse a thousand-element array that the batch queue accepts.",
    how=["Parses start, end and step from the index list in LSB_SUB_JOB_NAME.",
         "Computes the number of elements.",
         "Rejects arrays above the limit for the job's queue."],
    config=[("MAX_ELEMENTS", "debug:10 gpu:500", "Space-separated queue:count pairs."),
            ("DEFAULT_MAX_ELEMENTS", 5000, "Limit for queues not listed.")],
    body=ARRAY + '''
spec=$(array_spec "$(parm LSB_SUB_JOB_NAME)")
[ -z "$spec" ] && exit 0
# shellcheck disable=SC2086
set -- $spec
start=$1; end=$2; step=${3#s}
[ "${step:-0}" -lt 1 ] && step=1
count=$(( (end - start) / step + 1 ))
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_ELEMENTS" "$queue" "$DEFAULT_MAX_ELEMENTS")
if [ "$count" -gt "$limit" ]; then
    reject "Array has $count elements; queue '${queue:-default}' allows $limit." \\
        "Split the array or pack several tasks into each element."
fi
exit 0
''',
    tests=[dict(name="not an array", parm={"LSB_SUB_JOB_NAME": "run1"}, expect_exit=0),
           dict(name="small", parm={"LSB_SUB_JOB_NAME": "sweep[1-100]"}, expect_exit=0),
           dict(name="too big", parm={"LSB_SUB_JOB_NAME": "sweep[1-20000]%50"}, expect_exit="abort", stderr="20000 elements"),
           dict(name="step counted", parm={"LSB_SUB_QUEUE": "debug", "LSB_SUB_JOB_NAME": "s[0-100:10]"}, expect_exit="abort", stderr="11 elements")],
    caveats=["Index lists with several comma-separated ranges are not parsed; such arrays pass unchecked."],
    keywords=["lsf max job array size per queue", "lsf job array size limit", "bsub -J array too large", "lsf array limit esub"],
    related=["default-array-slot-limit", "block-arrays-in-queues", "throttle-submission-rate"],
),
dict(
    slug="default-array-slot-limit", app="arraylimit", kind="esub", language="bash",
    title="Give LSF job arrays a default concurrency limit",
    description="LSF esub that appends a %limit to the bsub -J array specification when the user gave none, so a large array cannot occupy every free slot at once.",
    category="arrays-interactive",
    summary="An array of thousands of elements with no slot limit starts on every free slot the moment it becomes eligible. This esub adds a default limit that users can still set lower or, up to a ceiling, higher.",
    how=["Parses the array specification in LSB_SUB_JOB_NAME.",
         "If it has no %limit and more elements than the default, appends %DEFAULT_LIMIT.",
         "If the user's limit is above MAX_LIMIT, rewrites it to MAX_LIMIT."],
    config=[("DEFAULT_LIMIT", 100, "Concurrent elements when the user gives no %limit."),
            ("MAX_LIMIT", 500, "Highest %limit a user may ask for.")],
    body=ARRAY + '''
is_bmod && exit 0
name=$(parm LSB_SUB_JOB_NAME)
spec=$(array_spec "$name")
[ -z "$spec" ] && exit 0
limit=$(printf '%s' "$name" | sed -n 's/.*\\]%\\([0-9][0-9]*\\)$/\\1/p')
if [ -z "$limit" ]; then
    # shellcheck disable=SC2086
    set -- $spec
    step=${3#s}
    [ "${step:-0}" -lt 1 ] && step=1
    count=$(( ($2 - $1) / step + 1 ))
    [ "$count" -le "$DEFAULT_LIMIT" ] && exit 0
    modify LSB_SUB_JOB_NAME "${name}%${DEFAULT_LIMIT}"
elif [ "$limit" -gt "$MAX_LIMIT" ]; then
    modify LSB_SUB_JOB_NAME "${name%\\%*}%${MAX_LIMIT}"
fi
exit 0
''',
    tests=[dict(name="limit added", parm={"LSB_SUB_JOB_NAME": "sweep[1-5000]"}, expect_exit=0, modify={"LSB_SUB_JOB_NAME": "sweep[1-5000]%100"}),
           dict(name="small array untouched", parm={"LSB_SUB_JOB_NAME": "sweep[1-20]"}, expect_exit=0, no_modify=True),
           dict(name="user limit kept", parm={"LSB_SUB_JOB_NAME": "sweep[1-5000]%20"}, expect_exit=0, no_modify=True),
           dict(name="ceiling", parm={"LSB_SUB_JOB_NAME": "sweep[1-5000]%4000"}, expect_exit=0, modify={"LSB_SUB_JOB_NAME": "sweep[1-5000]%500"}),
           dict(name="not array", parm={"LSB_SUB_JOB_NAME": "run"}, expect_exit=0, no_modify=True)],
    caveats=["The limit counts running elements, not slots; an array of 64-slot elements with %100 can still take 6400 slots."],
    keywords=["lsf job array slot limit", "bsub -J percent limit default", "lsf array takes all slots", "lsf array concurrency esub"],
    related=["cap-array-size", "block-arrays-in-queues", "cap-slots-per-job"],
),
dict(
    slug="block-arrays-in-queues", app="noarray", kind="esub", language="bash",
    title="Block job arrays in selected LSF queues",
    description="LSF esub that rejects job array submissions in queues meant for single sessions, such as interactive, debug or visualization queues.",
    category="arrays-interactive",
    summary="Debug and interactive queues promise a fast start for one small job per person. A job array submitted there takes every slot and removes that promise for everyone else.",
    how=["Checks whether LSB_SUB_JOB_NAME carries an array index list.",
         "Rejects the job if its queue is in NO_ARRAY_QUEUES.",
         "Accepts everything else."],
    config=[("NO_ARRAY_QUEUES", "debug interactive viz", "Space-separated queues that do not accept job arrays.")],
    body='''
queue=$(parm LSB_SUB_QUEUE)
in_list "$NO_ARRAY_QUEUES" "$queue" || exit 0
case "$(parm LSB_SUB_JOB_NAME)" in
    *\\[*\\]*) reject "Job arrays are not accepted in queue '$queue'." ;;
esac
exit 0
''',
    tests=[dict(name="array in normal", parm={"LSB_SUB_QUEUE": "normal", "LSB_SUB_JOB_NAME": "a[1-10]"}, expect_exit=0),
           dict(name="array in debug", parm={"LSB_SUB_QUEUE": "debug", "LSB_SUB_JOB_NAME": "a[1-10]%2"}, expect_exit="abort", stderr="debug"),
           dict(name="single in debug", parm={"LSB_SUB_QUEUE": "debug", "LSB_SUB_JOB_NAME": "a"}, expect_exit=0)],
    keywords=["lsf no arrays in debug queue", "lsf block job arrays", "lsf array policy queue", "lsf esub job name array"],
    related=["cap-array-size", "default-array-slot-limit", "route-interactive-jobs"],
),
dict(
    slug="cap-interactive-run-limit", app="imax", kind="esub", language="bash",
    title="Cap and default the run limit of interactive LSF jobs",
    description="LSF esub that gives bsub -I sessions a default run limit and rejects interactive requests longer than a maximum, with a lower one for GPU sessions.",
    category="arrays-interactive",
    summary="Interactive sessions get left open and idle, holding slots or GPUs for days. This esub bounds how long an interactive session may ask for and fills in a short default when none is given.",
    how=["Ignores batch jobs.",
         "Sets DEFAULT_MINUTES on interactive jobs that give no run limit.",
         "Rejects interactive jobs above MAX_MINUTES, or above MAX_GPU_MINUTES when the job requests GPUs."],
    config=[("DEFAULT_MINUTES", 60, "Run limit for interactive jobs that give none."),
            ("MAX_MINUTES", 480, "Longest interactive session."),
            ("MAX_GPU_MINUTES", 240, "Longest interactive session that holds GPUs.")],
    body='''
[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] || exit 0
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in *[!0-9]*) exit 0 ;; esac
max=$MAX_MINUTES
kind=""
if [ -n "$(parm LSB_SUB4_GPU_REQ)" ]; then
    max=$MAX_GPU_MINUTES
    kind="GPU "
fi
if [ -z "$limit_s" ]; then
    default=$DEFAULT_MINUTES
    [ "$default" -gt "$max" ] && default=$max
    modify LSB_SUB_RLIMIT_RUN $((default * 60))
    exit 0
fi
if [ "$limit_s" -gt $((max * 60)) ]; then
    reject "Interactive ${kind}sessions are limited to $max minutes; submit longer work as a batch job."
fi
exit 0
''',
    tests=[dict(name="batch", parm={"LSB_SUB_RLIMIT_RUN": 999999}, expect_exit=0, no_modify=True),
           dict(name="default", parm={"LSB_SUB_INTERACTIVE": "Y"}, expect_exit=0, modify={"LSB_SUB_RLIMIT_RUN": 3600}),
           dict(name="too long", parm={"LSB_SUB_INTERACTIVE": "Y", "LSB_SUB_RLIMIT_RUN": 86400}, expect_exit="abort", stderr="480 minutes"),
           dict(name="gpu limit", parm={"LSB_SUB_INTERACTIVE": "Y", "LSB_SUB_RLIMIT_RUN": 21600, "LSB_SUB4_GPU_REQ": "num=1"}, expect_exit="abort", stderr="GPU")],
    keywords=["lsf interactive job run limit", "bsub -Is time limit", "lsf idle interactive sessions", "lsf interactive gpu limit"],
    related=["route-interactive-jobs", "block-arrays-in-queues", "cap-run-limit-by-queue"],
),
# --------------------------------------------------------------- hygiene
dict(
    slug="sanitize-job-name", app="jobname", kind="esub", language="bash",
    title="Enforce a naming pattern for LSF jobs",
    description="LSF esub that rejects bsub -J names that are too long or use characters outside a safe set, keeping bjobs output and generated file names clean.",
    category="hygiene",
    summary="Job names end up in output file names, in dependency expressions and in monitoring dashboards. Names with spaces, quotes or shell metacharacters break scripts that parse them.",
    how=["Reads LSB_SUB_JOB_NAME and removes any array index list and slot limit.",
         "Rejects names longer than MAX_LENGTH.",
         "Rejects names that do not match NAME_PATTERN."],
    config=[("MAX_LENGTH", 64, "Longest job name accepted, not counting the array index list."),
            ("NAME_PATTERN", "^[A-Za-z0-9][A-Za-z0-9_.+=-]*$", "Extended regular expression a job name must match.")],
    body='''
name=$(parm LSB_SUB_JOB_NAME)
[ -z "$name" ] && exit 0
base=${name%%\\[*}
if [ "${#base}" -gt "$MAX_LENGTH" ]; then
    reject "Job name is ${#base} characters; the limit is $MAX_LENGTH."
fi
if [ -n "$base" ] && ! printf '%s' "$base" | grep -Eq "$NAME_PATTERN"; then
    reject "Job name '$base' has characters that are not allowed." \\
        "Use letters, digits and _ . + = -"
fi
exit 0
''',
    tests=[dict(name="good", parm={"LSB_SUB_JOB_NAME": "run_01.test"}, expect_exit=0),
           dict(name="array good", parm={"LSB_SUB_JOB_NAME": "sweep[1-10]%2"}, expect_exit=0),
           dict(name="too long", parm={"LSB_SUB_JOB_NAME": "x" * 100}, expect_exit="abort", stderr="limit is 64"),
           dict(name="bad chars", parm={"LSB_SUB_JOB_NAME": "my job;rm"}, expect_exit="abort", stderr="not allowed")],
    keywords=["lsf job name restrictions", "bsub -J validation", "lsf job name special characters", "lsf job name length"],
    related=["restrict-output-paths", "cap-array-size", "restrict-mail-recipients"],
),
dict(
    slug="restrict-output-paths", app="outpath", kind="esub", language="bash",
    title="Reject LSF jobs whose output cannot be delivered",
    description="LSF esub that rejects jobs submitted from, or writing -o and -e files to, node-local directories such as /tmp that do not exist on the execution host.",
    category="hygiene",
    summary="A job submitted from /tmp on a login host, or with -o pointing there, runs to the end and then loses its output because that path is different on the execution host. This esub catches the mistake at submission.",
    how=["Collects the -o, -e, -cwd and -outdir values and the directory bsub was run from.",
         "Resolves relative output paths against the working directory.",
         "Rejects the job if any of them lies under a directory in LOCAL_ONLY_PREFIXES."],
    config=[("LOCAL_ONLY_PREFIXES", "/tmp /var/tmp /dev/shm /run", "Space-separated directories that are not shared with the execution hosts."),
            ("CHECK_SUBMIT_DIR", 1, "Also check the directory bsub was run from when no -cwd is given.")],
    body='''
is_local() {
    for prefix in $LOCAL_ONLY_PREFIXES; do
        case "$1" in "$prefix"|"$prefix"/*) return 0 ;; esac
    done
    return 1
}
cwd=$(parm LSB_SUB3_CWD)
if [ -z "$cwd" ]; then
    [ "$CHECK_SUBMIT_DIR" = 1 ] || cwd=/
    cwd=${cwd:-$PWD}
fi
for opt in LSB_SUB_OUT_FILE LSB_SUB_ERR_FILE LSB_SUB4_OUTDIR; do
    path=$(parm "$opt")
    [ -z "$path" ] && continue
    case "$path" in /*) ;; *) path="$cwd/$path" ;; esac
    if is_local "$path"; then
        reject "Output path $path is on node-local storage and cannot be delivered." \\
            "Use a shared filesystem."
    fi
done
if [ "$(parm LSB_SUB_INTERACTIVE)" != "Y" ] && is_local "$cwd"; then
    reject "The job would run in $cwd, which is node-local. Submit from a shared" \\
        "directory or use -cwd."
fi
exit 0
''',
    tests=[dict(name="shared", parm={"LSB_SUB_OUT_FILE": "/home/alice/out.%J"}, cwd="/", expect_exit=0),
           dict(name="output in tmp", parm={"LSB_SUB_OUT_FILE": "/tmp/out.txt"}, cwd="/", expect_exit="abort", stderr="node-local"),
           dict(name="relative output from tmp", parm={"LSB_SUB_OUT_FILE": "out.txt", "LSB_SUB3_CWD": "/tmp/work"}, cwd="/", expect_exit="abort", stderr="/tmp/work/out.txt"),
           dict(name="submitted from tmp", parm={}, cwd="/tmp", expect_exit="abort", stderr="would run in /tmp"),
           dict(name="tmpfoo is fine", parm={"LSB_SUB3_CWD": "/tmpfoo"}, cwd="/", expect_exit=0)],
    caveats=["Paths containing LSF patterns such as %J are compared as written, which is fine for a prefix test."],
    keywords=["lsf job output missing", "lsf submit from /tmp", "bsub -o path not found", "lsf output file lost"],
    related=["default-output-file", "sanitize-job-name", "restrict-mail-recipients"],
),
dict(
    slug="restrict-mail-recipients", app="maildom", kind="esub", language="bash",
    title="Restrict LSF job mail to approved domains",
    description="LSF esub that rejects bsub -u addresses outside an allowed list of mail domains, so job notifications cannot be aimed at arbitrary mailboxes.",
    category="hygiene",
    summary="bsub -u accepts any address, which turns a large job array with notifications into a way to flood an outside mailbox through your relay. This esub limits recipients to your own domains.",
    how=["Reads the address list from LSB_SUB_MAIL_USER.",
         "Accepts bare user names when ALLOW_LOCAL is 1.",
         "Rejects any address whose domain is not in ALLOWED_DOMAINS or a subdomain of one."],
    config=[("ALLOWED_DOMAINS", "example.org", "Space-separated mail domains jobs may send to."),
            ("ALLOW_LOCAL", 1, "Accept addresses without a domain.")],
    body='''
addrs=$(parm LSB_SUB_MAIL_USER)
[ -z "$addrs" ] && exit 0
for addr in $(printf '%s' "$addrs" | tr ',' ' '); do
    case "$addr" in
        *@*) domain=$(printf '%s' "${addr##*@}" | tr 'A-Z' 'a-z') ;;
        *)  [ "$ALLOW_LOCAL" = 1 ] && continue
            reject "Mail address '$addr' has no domain." ;;
    esac
    ok=0
    for allowed in $ALLOWED_DOMAINS; do
        case "$domain" in "$allowed"|*."$allowed") ok=1 ;; esac
    done
    if [ "$ok" = 0 ]; then
        reject "Job mail to '$addr' is not allowed; use an address at: $ALLOWED_DOMAINS"
    fi
done
exit 0
''',
    tests=[dict(name="no mail", parm={}, expect_exit=0),
           dict(name="allowed", parm={"LSB_SUB_MAIL_USER": "alice@example.org"}, expect_exit=0),
           dict(name="subdomain", parm={"LSB_SUB_MAIL_USER": "alice@hpc.example.org"}, expect_exit=0),
           dict(name="external", parm={"LSB_SUB_MAIL_USER": "someone@elsewhere.test"}, expect_exit="abort", stderr="example.org"),
           dict(name="lookalike", parm={"LSB_SUB_MAIL_USER": "x@notexample.org"}, expect_exit="abort")],
    keywords=["lsf bsub -u restrict", "lsf job mail domain", "lsf mail spam job array", "lsf esub LSB_SUB_MAIL_USER"],
    related=["block-mail-on-large-arrays", "default-output-file", "sanitize-job-name"],
),
dict(
    slug="block-mail-on-large-arrays", app="arraymail", kind="esub", language="bash",
    title="Refuse per-job mail on large LSF job arrays",
    description="LSF esub that rejects bsub -B and -N notifications on job arrays above a size, so a 10,000 element array does not send 20,000 emails.",
    category="hygiene",
    summary="With -B or -N every element of a job array sends its own mail. On a large array that floods the mail relay and can get the cluster's sender address blocklisted.",
    how=["Parses the array range from LSB_SUB_JOB_NAME and counts the elements.",
         "Checks whether begin or end notification was requested.",
         "Rejects arrays above MAX_ELEMENTS_WITH_MAIL that ask for either."],
    config=[("MAX_ELEMENTS_WITH_MAIL", 20, "Largest array that may request -B or -N.")],
    body=ARRAY + '''
spec=$(array_spec "$(parm LSB_SUB_JOB_NAME)")
[ -z "$spec" ] && exit 0
if [ "$(parm LSB_SUB_NOTIFY_BEGIN)" != "Y" ] && [ "$(parm LSB_SUB_NOTIFY_END)" != "Y" ]; then
    exit 0
fi
# shellcheck disable=SC2086
set -- $spec
step=${3#s}
[ "${step:-0}" -lt 1 ] && step=1
count=$(( ($2 - $1) / step + 1 ))
if [ "$count" -gt "$MAX_ELEMENTS_WITH_MAIL" ]; then
    reject "A $count element array with -B or -N would send at least $count emails." \\
        "Remove -B and -N and check results with bjobs."
fi
exit 0
''',
    tests=[dict(name="small array with mail", parm={"LSB_SUB_JOB_NAME": "a[1-10]", "LSB_SUB_NOTIFY_END": "Y"}, expect_exit=0),
           dict(name="large array with mail", parm={"LSB_SUB_JOB_NAME": "a[1-1000]", "LSB_SUB_NOTIFY_END": "Y"}, expect_exit="abort", stderr="1000 emails"),
           dict(name="large array no mail", parm={"LSB_SUB_JOB_NAME": "a[1-1000]"}, expect_exit=0),
           dict(name="single job", parm={"LSB_SUB_JOB_NAME": "a", "LSB_SUB_NOTIFY_BEGIN": "Y"}, expect_exit=0)],
    caveats=["An array with no -o file also mails its output for every element; pair this with the default output file esub."],
    keywords=["lsf job array email flood", "bsub -N array", "lsf too many emails", "lsf esub notify"],
    related=["restrict-mail-recipients", "default-output-file", "cap-array-size"],
),
dict(
    slug="clear-preload-variables", app="nopreload", kind="esub", language="bash",
    title="Stop LD_PRELOAD leaking from login sessions into LSF jobs",
    description="LSF esub that blanks LD_PRELOAD and similar loader variables in the job's submission environment, or rejects the job, when a login session sets them.",
    category="hygiene",
    summary="bsub copies the whole login environment into the job. Remote desktop and profiling wrappers set LD_PRELOAD to libraries that do not exist on the execution hosts, and every command in the job then prints loader errors or crashes.",
    how=["Checks the submission environment for each variable in BLOCKED_VARS.",
         "In the default mode, writes an empty value for each one found to LSB_SUB_MODIFY_ENVFILE and tells the user.",
         "With REJECT set to 1, rejects the job instead and names the variables."],
    config=[("BLOCKED_VARS", "LD_PRELOAD LD_AUDIT BASH_ENV", "Space-separated variables that must not reach jobs."),
            ("REJECT", 0, "Set to 1 to reject instead of blanking.")],
    body='''
found=""
for var in $BLOCKED_VARS; do
    eval "value=\\${$var:-}"
    # shellcheck disable=SC2154
    [ -n "$value" ] && found="$found $var"
done
[ -z "$found" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Your environment sets$found, which breaks programs on the execution" \\
        "hosts. Unset it before bsub."
fi
for var in $found; do
    echo "$var=" >> "$LSB_SUB_MODIFY_ENVFILE"
done
echo "Note:$found cleared for this job (set in your login session)." >&2
exit 0
''',
    tests=[dict(name="clean env", parm={}, expect_exit=0, check=["emod == {}"]),
           dict(name="cleared", parm={}, env={"LD_PRELOAD": "/opt/vgl/libdlfaker.so"}, expect_exit=0, envmod={"LD_PRELOAD": ""}, stderr="LD_PRELOAD cleared"),
           dict(name="reject mode", cfg={"REJECT": 1}, parm={}, env={"LD_PRELOAD": "/opt/x.so", "BASH_ENV": "/x"}, expect_exit="abort", stderr="LD_PRELOAD BASH_ENV")],
    caveats=["The documentation says an esub changes environment variables through this file but does not say whether an empty value unsets the variable or sets it to an empty string; both stop the preload, but test what your version does.",
             "This is a support aid, not a security control: the job runs as the user either way."],
    keywords=["lsf LD_PRELOAD job error", "lsf environment copied into job", "lsf LSB_SUB_MODIFY_ENVFILE", "lsf esub clear variable"],
    related=["set-thread-count-from-slots", "restrict-output-paths", "module-environment-starter"],
),
# ------------------------------------------------- maintenance / freeze
dict(
    slug="submission-freeze-switch", app="freeze", kind="esub", language="bash",
    title="Freeze LSF job submission with a flag file",
    description="LSF esub that rejects all new submissions while a flag file exists and shows users the message written in it, for outages and upgrades.",
    category="reservations-maintenance",
    summary="During a filesystem outage or an upgrade you want to stop new jobs arriving without shutting down mbatchd or closing every queue. Creating one file turns submissions off, and its first line tells users why.",
    how=["Checks whether FLAG_FILE exists.",
         "If it does, rejects the submission with the first line of the file, or a default message.",
         "Lets exempt users and queues through, and always lets bmod requests pass."],
    config=[("FLAG_FILE", "/shared/lsf/site/NOSUBMIT", "Submissions are refused while this file exists. It must be visible on every submission host."),
            ("DEFAULT_MESSAGE", "Job submission is temporarily disabled for maintenance.", "Message used when the flag file is empty."),
            ("EXEMPT_USERS", "lsfadmin", "Space-separated users who can still submit."),
            ("EXEMPT_QUEUES", "admin", "Space-separated queues that stay open.")],
    body=WHO + '''
[ -e "$FLAG_FILE" ] || exit 0
is_bmod && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
message=$(head -n 1 "$FLAG_FILE" 2>/dev/null)
reject "${message:-$DEFAULT_MESSAGE}"
''',
    tests=[dict(name="open", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, parm={}, expect_exit=0),
           dict(name="frozen with message", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": "Scratch filesystem is down until 14:00.\n"}, parm={}, expect_exit="abort", stderr="Scratch filesystem"),
           dict(name="frozen default", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": ""}, parm={}, expect_exit="abort", stderr="temporarily disabled"),
           dict(name="exempt queue", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": "x"}, parm={"LSB_SUB_QUEUE": "admin"}, expect_exit=0)],
    caveats=["Closing the queues with badmin is the server-side way to stop submissions; the flag file is quicker to flip and carries a message."],
    keywords=["lsf disable job submission", "lsf stop bsub during maintenance", "lsf close all queues", "lsf outage message users"],
    related=["hold-jobs-crossing-maintenance", "block-suspended-users", "restrict-submit-hosts"],
),
dict(
    slug="hold-jobs-crossing-maintenance", app="maint", kind="esub", language="bash",
    title="Keep LSF jobs from running into a maintenance window",
    description="LSF esub that compares a job's run limit with planned maintenance windows from a file and delays its begin time until after a window it would overlap.",
    category="reservations-maintenance",
    summary="Jobs still running when maintenance begins have to be killed. This esub checks each submission against a file of planned windows and makes jobs that could not finish in time start after the window.",
    how=["Reads windows as start and end epoch seconds from a text file.",
         "Computes when the job could end if it started now, using its run limit or an assumed one.",
         "If that crosses a window, sets LSB_SUB_BEGIN_TIME to the window's end and tells the user, or rejects when REJECT is 1."],
    config=[("WINDOWS_FILE", "/shared/lsf/site/maintenance_windows", "Lines of 'start_epoch end_epoch [comment]'."),
            ("ASSUMED_MINUTES", 1440, "Run limit assumed for jobs that have none."),
            ("REJECT", 0, "Set to 1 to reject instead of delaying the job."),
            ("EXEMPT_QUEUES", "admin", "Space-separated queues allowed to run during maintenance.")],
    body='''
is_bmod && exit 0
[ -r "$WINDOWS_FILE" ] || exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in ''|*[!0-9]*) limit_s=$((ASSUMED_MINUTES * 60)) ;; esac
now=$(date +%s)
begin=$(parm LSB_SUB_BEGIN_TIME)
case "$begin" in ''|*[!0-9]*) begin=$now ;; esac
end=$((begin + limit_s))
while read -r start stop _; do
    case "$start$stop" in ''|*[!0-9]*) continue ;; esac
    if [ "$begin" -lt "$stop" ] && [ "$end" -gt "$start" ]; then
        when=$(date -d "@$start" '+%Y-%m-%d %H:%M' 2>/dev/null || echo "epoch $start")
        if [ "$REJECT" = 1 ]; then
            reject "This job could run into maintenance starting $when." \\
                "Shorten the run limit or submit afterwards."
        fi
        modify LSB_SUB_BEGIN_TIME "$stop"
        echo "Job would run into maintenance starting $when; it will start afterwards." >&2
        exit 0
    fi
done < "$WINDOWS_FILE"
exit 0
''',
    tests=[dict(name="no file", cfg={"WINDOWS_FILE": "{tmp}/none"}, parm={"LSB_SUB_RLIMIT_RUN": 36000}, expect_exit=0, no_modify=True),
           dict(name="finishes before", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "1800050000 1800090000 quarterly\n"}, stubs={"date": "echo 1800000000"}, parm={"LSB_SUB_RLIMIT_RUN": 36000}, expect_exit=0, no_modify=True),
           dict(name="delayed", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "# planned\n1800020000 1800090000 quarterly\n"}, stubs={"date": "echo 1800000000"}, parm={"LSB_SUB_RLIMIT_RUN": 36000}, expect_exit=0, modify={"LSB_SUB_BEGIN_TIME": 1800090000}, stderr="start afterwards"),
           dict(name="rejected", cfg={"WINDOWS_FILE": "{tmp}/w", "REJECT": 1}, files={"{tmp}/w": "1800020000 1800090000\n"}, stubs={"date": "echo 1800000000"}, parm={"LSB_SUB_RLIMIT_RUN": 36000}, expect_exit="abort", stderr="maintenance"),
           dict(name="exempt queue", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "1800020000 1800090000\n"}, stubs={"date": "echo 1800000000"}, parm={"LSB_SUB_QUEUE": "admin", "LSB_SUB_RLIMIT_RUN": 36000}, expect_exit=0, no_modify=True)],
    caveats=["The check is made at submission. A job submitted long before the window with a short run limit passes, and may still be pending when the window arrives; a system advance reservation over the window is what stops dispatch.",
             "Uses GNU date to format the message."],
    keywords=["lsf maintenance window jobs", "lsf system reservation maintenance", "lsf esub begin time maintenance", "lsf drain before maintenance"],
    related=["submission-freeze-switch", "defer-large-jobs-to-off-hours", "cap-deferred-start-time"],
),
# --------------------------------------------------------------- licenses
dict(
    slug="require-license-rusage", app="lic", kind="esub", language="python",
    title="Add missing license reservations to LSF jobs",
    description="LSF esub in Python that maps the job's command to a license resource and adds rusage for it when missing, so licensed jobs wait for a free seat.",
    category="licenses",
    summary="A job that starts without a license seat either fails at once or sits on its hosts waiting. If the job reserves the license as a resource, LSF starts it only when a seat is free.",
    how=["Takes the base name of the first word of the job command.",
         "Looks it up in LICENSE_MAP to find the license resource and seats per job.",
         "Adds the resource to the rusage section of the -R string when it is not already there, or rejects when AUTO_ADD is False."],
    config=[("LICENSE_MAP", {"fluent": ["lic_fluent", 1], "abaqus": ["lic_abaqus", 5]}, "Map of command name to [license resource, seats per job]."),
            ("AUTO_ADD", True, "Add the reservation automatically instead of rejecting.")],
    imports="import os;import re",
    body='''
def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    words = parms.get("LSB_SUB_COMMAND_LINE", "").split()
    if not words:
        return
    command = os.path.basename(words[0])
    if command not in LICENSE_MAP:
        return
    resource, seats = LICENSE_MAP[command]
    resreq = parms.get("LSB_SUB_RES_REQ", "")
    if re.search(r"rusage\\[[^\\]]*\\b%s\\s*=" % re.escape(resource), resreq):
        return
    if not AUTO_ADD:
        reject('Jobs running %s must reserve a license: add -R "rusage[%s=%d]"'
               % (command, resource, seats))
    if "||" in resreq or "{" in resreq:
        reject('Cannot add the %s license to an alternative or compound -R '
               'string; add rusage[%s=%d] yourself.' % (command, resource, seats))
    if "rusage[" in resreq:
        new = resreq.replace("rusage[", "rusage[%s=%d:" % (resource, seats), 1)
    else:
        new = (resreq + " " if resreq else "") + "rusage[%s=%d]" % (resource, seats)
    modify("LSB_SUB_RES_REQ", new)


if __name__ == "__main__":
    main()
''',
    tests=[dict(name="unlicensed command", parm={"LSB_SUB_COMMAND_LINE": "./mycode"}, expect_exit=0, no_modify=True),
           dict(name="added", parm={"LSB_SUB_COMMAND_LINE": "/apps/bin/fluent 3d -g"}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "rusage[lic_fluent=1]"}),
           dict(name="merged", parm={"LSB_SUB_COMMAND_LINE": "abaqus job=x", "LSB_SUB_RES_REQ": "rusage[mem=8G] span[hosts=1]"}, expect_exit=0, modify={"LSB_SUB_RES_REQ": "rusage[lic_abaqus=5:mem=8G] span[hosts=1]"}),
           dict(name="already reserved", parm={"LSB_SUB_COMMAND_LINE": "fluent", "LSB_SUB_RES_REQ": "rusage[lic_fluent=2]"}, expect_exit=0, no_modify=True),
           dict(name="reject mode", cfg={"AUTO_ADD": False}, parm={"LSB_SUB_COMMAND_LINE": "fluent"}, expect_exit="abort", stderr="lic_fluent=1")],
    caveats=["The license resource must be defined as a shared numeric resource and fed by an elim or LSF License Scheduler.",
             "Jobs submitted as a script hide the program name, so only direct command submissions are matched."],
    keywords=["lsf license rusage", "lsf flexlm job reservation", "lsf esub add rusage", "lsf job fails no license"],
    related=["flexlm-license-elim", "set-app-profile-from-command", "block-reserved-resources-in-resreq"],
),
# ------------------------------------------------------------- containers
dict(
    slug="validate-container-image", app="ctrimage", kind="esub", language="bash",
    title="Restrict LSF container jobs to approved image locations",
    description="LSF esub that checks the container image named in the submission environment against approved registries and directories and blocks privileged options.",
    category="containers",
    summary="Container jobs that pull arbitrary images from the internet or pass options such as --privileged bypass the controls on the rest of your software stack. This esub accepts only images from places you list.",
    how=["Reads the image reference from the environment variable named in IMAGE_VAR; the esub runs in the user's submission environment.",
         "Accepts image files under ALLOWED_PATHS and registry references that begin with an entry in ALLOWED_REGISTRIES.",
         "Rejects other images, and any word from BLOCKED_OPTIONS found in the options variable."],
    config=[("IMAGE_VAR", "CONTAINER_IMAGE", "Environment variable that names the image."),
            ("OPTIONS_VAR", "CONTAINER_OPTS", "Environment variable with extra runtime options."),
            ("ALLOWED_REGISTRIES", "registry.example.org/ docker://registry.example.org/", "Space-separated registry prefixes."),
            ("ALLOWED_PATHS", "/apps/containers/ /project/", "Space-separated directory prefixes for image files."),
            ("BLOCKED_OPTIONS", "--privileged --cap-add --device --pid=host --net=host --fakeroot", "Space-separated runtime options users may not pass.")],
    body='''
eval "image=\\${$IMAGE_VAR:-}"
eval "opts=\\${$OPTIONS_VAR:-}"
# shellcheck disable=SC2154
[ -z "$image" ] && exit 0
ok=0
case "$image" in
    */../*|*/..) ok=0 ;;
    /*) for prefix in $ALLOWED_PATHS; do
            case "$image" in "$prefix"*) ok=1 ;; esac
        done ;;
    *)  for prefix in $ALLOWED_REGISTRIES; do
            case "$image" in "$prefix"*) ok=1 ;; esac
        done ;;
esac
if [ "$ok" = 0 ]; then
    reject "Container image '$image' is not from an approved location." \\
        "Allowed: $ALLOWED_REGISTRIES $ALLOWED_PATHS"
fi
# shellcheck disable=SC2154
for word in $opts; do
    for blocked in $BLOCKED_OPTIONS; do
        case "$word" in "$blocked"*) reject "Container option '$word' is not allowed." ;; esac
    done
done
exit 0
''',
    tests=[dict(name="not a container job", parm={}, expect_exit=0),
           dict(name="approved registry", parm={}, env={"CONTAINER_IMAGE": "registry.example.org/ml/pytorch:2.3"}, expect_exit=0),
           dict(name="public image", parm={}, env={"CONTAINER_IMAGE": "docker://docker.io/library/ubuntu"}, expect_exit="abort", stderr="approved"),
           dict(name="path traversal", parm={}, env={"CONTAINER_IMAGE": "/project/../etc/x.sif"}, expect_exit="abort"),
           dict(name="privileged", parm={}, env={"CONTAINER_IMAGE": "/apps/containers/a.sif", "CONTAINER_OPTS": "--nv --privileged"}, expect_exit="abort", stderr="--privileged")],
    caveats=["The variable names are a site convention shared with the job starter that launches the container. Users who call the container runtime themselves inside the job script are not covered.",
             "LSF has its own container support configured per application profile, where the administrator fixes the image; prefer that where users do not need to choose images."],
    keywords=["lsf container image policy", "lsf apptainer registry allowlist", "lsf singularity jobs restrict", "lsf block privileged containers"],
    related=["apptainer-job-starter", "remove-leftover-containers", "clear-preload-variables"],
),
]
