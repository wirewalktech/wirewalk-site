ELIM_HEAD = '''# LIM sets LSF_RESOURCES to the external resources it expects from this host.
# If none of ours is listed, exit with ELIM_ABORT_VALUE so MELIM does not
# restart this elim here.
if [ -n "${LSF_RESOURCES:-}" ]; then
    wanted=0
    for name in $RESOURCES; do
        case " $LSF_RESOURCES " in *" $name "*) wanted=1 ;; esac
    done
    [ "$wanted" = 1 ] || exit "${ELIM_ABORT_VALUE:-97}"
fi
'''
ELIM_LOOP_END = '''    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
'''


def elim_install_note(extra=None):
    return extra or []


SCRIPTS = [
dict(
    slug="scratch-free-space-elim", app="scratch", kind="elim", language="bash",
    title="Report free local scratch space to LSF with an elim",
    description="LSF elim that reports free megabytes on each host's local scratch filesystem as an external load index, so jobs can select hosts with enough space.",
    category="load-indices",
    summary="The built-in tmp index covers /tmp only. Sites with a separate local scratch filesystem need their own index so that jobs can ask for hosts with space, and hosts full of leftovers stop receiving work.",
    how=["Checks LSF_RESOURCES and exits with ELIM_ABORT_VALUE on hosts where the resource is not expected.",
         "Every INTERVAL seconds reads the free space of SCRATCH_PATH with df.",
         "Writes '1 scratch_free VALUE' to standard output for LIM."],
    config=[("RESOURCES", "scratch_free", "Name of the resource, as defined in lsf.shared."),
            ("SCRATCH_PATH", "/scratch/local", "Filesystem to measure."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("scratch_free", "Numeric", "60", "N", "Free local scratch in MB")],
    body=ELIM_HEAD + '''
while :; do
    free_mb=$(df -Pm "$SCRATCH_PATH" 2>/dev/null | awk 'NR == 2 { print $4 }')
    case "$free_mb" in ''|*[!0-9]*) free_mb=0 ;; esac
    report="1 $RESOURCES $free_mb"
''' + ELIM_LOOP_END,
    tests=[dict(name="reports", cfg={"SCRATCH_PATH": "{tmp}"}, stubs={"df": "echo 'Filesystem 1048576-blocks Used Available Capacity Mounted on'; echo '/dev/sda1 100000 40000 60000 40% /scratch'"}, indices={"scratch_free": 60000}, only=["scratch_free"]),
           dict(name="path missing reports zero", cfg={"SCRATCH_PATH": "{tmp}/none"}, stubs={"df": "exit 1"}, indices={"scratch_free": 0}),
           dict(name="not wanted on this host", env={"LSF_RESOURCES": "other_res"}, expect_exit="abort"),
           dict(name="wanted", cfg={"SCRATCH_PATH": "{tmp}"}, env={"LSF_RESOURCES": "foo scratch_free"}, stubs={"df": "echo h; echo 'd 1 1 777 1% /x'"}, indices={"scratch_free": 777})],
    install_extra=["# use it:  bsub -R \"select[scratch_free>20000] rusage[scratch_free=20000]\" ...",
                   "# check:   lsinfo lists the resource; lsload shows its value after about a minute"],
    caveats=["The index is a measurement, not a reservation, unless jobs also put it in rusage; then LSF subtracts reserved amounts between reports.",
             "An elim runs on every host where its resources are mapped; keep the loop cheap."],
    keywords=["lsf elim example", "lsf external load index disk space", "lsf scratch space resource", "lsf elim bash script"],
    related=["create-job-scratch-dir", "filesystem-mounted-elim", "check-elim-output"],
),
dict(
    slug="gpu-health-elim", app="gpuhealth", kind="elim", language="bash",
    title="Report GPU temperature and ECC errors to LSF with an elim",
    description="LSF elim that reports the hottest GPU temperature and the count of uncorrected ECC errors per host as external load indices from nvidia-smi.",
    category="load-indices",
    summary="GPU faults usually show as rising temperatures or ECC counts before jobs begin to fail. Publishing both as load indices lets you see them in lsload, select against them in queues and alert on them.",
    how=["Exits with ELIM_ABORT_VALUE on hosts where neither resource is expected or nvidia-smi is missing.",
         "Every INTERVAL seconds queries temperature and uncorrected ECC count for each GPU.",
         "Reports the maximum temperature as gpu_maxtemp and the summed error count as gpu_ecc."],
    config=[("RESOURCES", "gpu_maxtemp gpu_ecc", "Names of the two resources, in this order, as defined in lsf.shared."),
            ("NVIDIA_SMI", "nvidia-smi", "nvidia-smi command."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("gpu_maxtemp", "Numeric", "60", "Y", "Hottest GPU in C", "[default]"), ("gpu_ecc", "Numeric", "60", "Y", "Uncorrected GPU ECC errors", "[default]")],
    body=ELIM_HEAD + '''
command -v "$NVIDIA_SMI" > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
temp_name=$1
ecc_name=$2
while :; do
    values=$("$NVIDIA_SMI" --query-gpu=temperature.gpu,ecc.errors.uncorrected.volatile.total \\
        --format=csv,noheader,nounits 2>/dev/null |
        awk -F', *' '$1 ~ /^[0-9]+$/ { if ($1 > t) t = $1 }
                     $2 ~ /^[0-9]+$/ { e += $2 }
                     END { printf "%d %d", t, e }')
    # shellcheck disable=SC2086
    set -- ${values:-0 0}
    report="2 $temp_name ${1:-0} $ecc_name ${2:-0}"
''' + ELIM_LOOP_END,
    tests=[dict(name="two gpus", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '55, 0'; echo '71, 3'"}, indices={"gpu_maxtemp": 71, "gpu_ecc": 3}, only=["gpu_maxtemp", "gpu_ecc"]),
           dict(name="no ecc support", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '60, [N/A]'"}, indices={"gpu_maxtemp": 60, "gpu_ecc": 0}),
           dict(name="no nvidia-smi", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, expect_exit="abort"),
           dict(name="not wanted", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '55, 0'"}, env={"LSF_RESOURCES": "scratch_free"}, expect_exit="abort")],
    install_extra=["# keep jobs off hosts with GPU memory errors, in the GPU queue's lsb.queues entry:",
                   "#   RES_REQ = select[gpu_ecc==0]"],
    caveats=["Recent LSF 10.1 fix packs can collect GPU metrics themselves; check what lsload already shows on your cluster before adding an elim for the same data.",
             "The nvidia-smi query fields were not re-checked against NVIDIA documentation for this collection."],
    keywords=["lsf gpu elim", "lsf gpu temperature load index", "lsf gpu ecc errors resource", "lsf nvidia-smi elim"],
    related=["check-gpus-pre-exec", "kill-leftover-gpu-processes", "cpu-temperature-elim"],
),
dict(
    slug="flexlm-license-elim", app="flexlm", kind="elim", language="bash",
    title="Report free FlexLM license seats to LSF with an elim",
    description="LSF elim that runs lmstat for a list of FlexLM features on the management host and reports free seats for each as shared external load indices.",
    category="licenses",
    summary="Jobs that reserve a license resource only wait correctly if LSF knows how many seats are free. This elim asks the license server on a schedule and reports the free seats per feature as shared resources.",
    how=["Runs only on the management host (LSF_MASTER is Y); exits with ELIM_ABORT_VALUE elsewhere.",
         "For each resource:feature pair runs lmutil lmstat once and parses the issued and in-use totals.",
         "Reports free seats for every resource in one update line; a failed query reports 0 for that feature."],
    config=[("FEATURES", "lic_fluent:fluent lic_abaqus:abaqus", "Space-separated resource:feature pairs. The resource names must be defined in lsf.shared."),
            ("LMUTIL", "/opt/flexlm/bin/lmutil", "Path to lmutil."),
            ("LICENSE_SERVER", "27000@licserver", "port@host of the license server."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("lic_fluent", "Numeric", "60", "N", "Free fluent seats", "[all]"), ("lic_abaqus", "Numeric", "60", "N", "Free abaqus seats", "[all]")],
    body='''
# Shared license counts are reported once for the cluster, from the
# management host.
if [ "${LSF_MASTER:-Y}" != "Y" ]; then
    exit "${ELIM_ABORT_VALUE:-97}"
fi
while :; do
    report=""
    count=0
    for pair in $FEATURES; do
        resource=${pair%%:*}
        feature=${pair#*:}
        free=$("$LMUTIL" lmstat -c "$LICENSE_SERVER" -f "$feature" 2>/dev/null |
            sed -n "s/^Users of $feature: *(Total of \\\\([0-9]*\\\\) licenses\\\\{0,1\\\\} issued; *Total of \\\\([0-9]*\\\\) licenses\\\\{0,1\\\\} in use).*/\\\\1 \\\\2/p" |
            awk 'NR == 1 { f = $1 - $2; if (f < 0) f = 0; print f }')
        report="$report $resource ${free:-0}"
        count=$((count + 1))
    done
    report="$count$report"
''' + ELIM_LOOP_END,
    tests=[dict(name="two features", cfg={"LMUTIL": "{tmp}/bin/lmutil"}, stubs={"lmutil": "case \"$*\" in *fluent*) echo 'Users of fluent:  (Total of 10 licenses issued;  Total of 3 licenses in use)' ;; *) echo 'Users of abaqus:  (Total of 50 licenses issued;  Total of 50 licenses in use)' ;; esac"}, env={"LSF_MASTER": "Y"}, indices={"lic_fluent": 7, "lic_abaqus": 0}, only=["lic_fluent", "lic_abaqus"]),
           dict(name="server down", cfg={"LMUTIL": "{tmp}/bin/lmutil"}, stubs={"lmutil": "echo 'lmgrd is not running'; exit 1"}, env={"LSF_MASTER": "Y"}, indices={"lic_fluent": 0, "lic_abaqus": 0}),
           dict(name="not management host", cfg={"LMUTIL": "{tmp}/bin/lmutil"}, env={"LSF_MASTER": "N"}, expect_exit="abort"),
           dict(name="single seat wording", cfg={"LMUTIL": "{tmp}/bin/lmutil", "FEATURES": "lic_x:x"}, stubs={"lmutil": "echo 'Users of x:  (Total of 1 license issued;  Total of 0 licenses in use)'"}, env={"LSF_MASTER": "Y"}, indices={"lic_x": 1})],
    install_extra=["# jobs then reserve a seat:  bsub -R \"rusage[lic_fluent=1]\" ...",
                   "# check:  lsinfo lists the resources once LIM has been reconfigured"],
    caveats=["Seats taken outside LSF between two reports are not seen until the next report, so a job can occasionally start without a license. Adding a duration to rusage shortens that window.",
             "IBM's License Scheduler product does this with real allocation rules; the elim is the simple alternative."],
    keywords=["lsf flexlm elim", "lsf license resource elim", "lsf lmstat shared resource", "lsf rusage license"],
    related=["require-license-rusage", "check-elim-output", "scratch-free-space-elim"],
),
dict(
    slug="filesystem-mounted-elim", app="fsok", kind="elim", language="bash",
    title="Report missing filesystem mounts to LSF with an elim",
    description="LSF elim that reports 1 or 0 per host depending on whether all required filesystems are mounted, so queues can select only hosts with working mounts.",
    category="load-indices",
    summary="A host that loses a shared filesystem keeps accepting jobs and fails them all. With a load index that turns 0 when a mount is missing, a queue-level select keeps jobs away without anyone closing the host by hand.",
    how=["Exits with ELIM_ABORT_VALUE on hosts where the resource is not expected.",
         "Every INTERVAL seconds tests each path in REQUIRED_MOUNTS with mountpoint, under a timeout so a hung mount cannot stall the elim.",
         "Reports fs_ok as 1 when all are mounted and 0 otherwise."],
    config=[("RESOURCES", "fs_ok", "Name of the resource, as defined in lsf.shared."),
            ("REQUIRED_MOUNTS", "/home /scratch", "Space-separated paths that must be mount points."),
            ("CHECK_TIMEOUT", 10, "Seconds allowed for each mount test."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("fs_ok", "Numeric", "60", "N", "1 if required filesystems are mounted")],
    body=ELIM_HEAD + '''
while :; do
    ok=1
    for path in $REQUIRED_MOUNTS; do
        timeout "$CHECK_TIMEOUT" mountpoint -q "$path" 2>/dev/null || ok=0
    done
    report="1 $RESOURCES $ok"
''' + ELIM_LOOP_END,
    tests=[dict(name="mounted", cfg={"REQUIRED_MOUNTS": "/"}, indices={"fs_ok": 1}, only=["fs_ok"]),
           dict(name="missing", cfg={"REQUIRED_MOUNTS": "/ {tmp}"}, indices={"fs_ok": 0}),
           dict(name="not wanted", env={"LSF_RESOURCES": "x y"}, expect_exit="abort")],
    install_extra=["# lsb.queues, to keep jobs off hosts with a missing mount:",
                   "#   RES_REQ = select[fs_ok==1]"],
    caveats=["Until the first report arrives after a LIM restart the value is unavailable and hosts do not match the select; expect a short gap.",
             "Automounted paths are not mount points until used; list the parent mount instead."],
    keywords=["lsf elim filesystem check", "lsf host missing mount", "lsf black hole host elim", "lsf select healthy hosts"],
    related=["check-filesystems-pre-exec", "filesystem-latency-elim", "close-hosts-on-failed-health"],
),
dict(
    slug="infiniband-link-elim", app="iblink", kind="elim", language="bash",
    title="Report InfiniBand link state to LSF with an elim",
    description="LSF elim that reports the number of InfiniBand ports in the ACTIVE state on each host as an external load index read from sysfs.",
    category="load-indices",
    summary="A host with a dead fabric port runs serial jobs normally but hangs every MPI job that includes it. Reporting the active port count lets parallel queues select only hosts with a working link.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected or the host has no InfiniBand devices.",
         "Every INTERVAL seconds reads the state file of each port under sysfs.",
         "Reports the number of ports whose state contains ACTIVE as ib_active."],
    config=[("RESOURCES", "ib_active", "Name of the resource, as defined in lsf.shared."),
            ("PORT_GLOB", "/sys/class/infiniband/*/ports/*/state", "sysfs files holding the port state, for example '4: ACTIVE'."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("ib_active", "Numeric", "60", "N", "InfiniBand ports in ACTIVE state")],
    body=ELIM_HEAD + '''
has_ports() {
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -e "$f" ] && return 0
    done
    return 1
}
has_ports || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    active=0
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -r "$f" ] || continue
        grep -q ACTIVE "$f" 2>/dev/null && active=$((active + 1))
    done
    report="1 $RESOURCES $active"
''' + ELIM_LOOP_END,
    tests=[dict(name="one active", cfg={"PORT_GLOB": "{tmp}/ib/*/ports/*/state"}, files={"{tmp}/ib/mlx5_0/ports/1/state": "4: ACTIVE\n", "{tmp}/ib/mlx5_1/ports/1/state": "1: DOWN\n"}, indices={"ib_active": 1}, only=["ib_active"]),
           dict(name="all down", cfg={"PORT_GLOB": "{tmp}/ib/*/ports/*/state"}, files={"{tmp}/ib/mlx5_0/ports/1/state": "1: DOWN\n"}, indices={"ib_active": 0}),
           dict(name="no hardware", cfg={"PORT_GLOB": "{tmp}/none/*/state"}, expect_exit="abort")],
    install_extra=["# lsb.queues for the MPI queue:  RES_REQ = select[ib_active>=1]"],
    caveats=["An ACTIVE port can still run at reduced width or speed; check rate and error counters separately if that matters."],
    keywords=["lsf infiniband elim", "lsf mpi job hangs bad host", "lsf ib link state resource", "lsf fabric health load index"],
    related=["filesystem-mounted-elim", "memory-errors-elim", "check-elim-output"],
),
dict(
    slug="memory-errors-elim", app="memerr", kind="elim", language="bash",
    title="Report memory error counts to LSF with an elim",
    description="LSF elim that reports uncorrectable and correctable memory error counts from the kernel EDAC counters as external load indices for each host.",
    category="load-indices",
    summary="A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results. Publishing the EDAC counters lets queues avoid such hosts and lets you alert on the trend.",
    how=["Exits with ELIM_ABORT_VALUE where the resources are not expected or the host has no EDAC counters.",
         "Every INTERVAL seconds sums ue_count and ce_count over all memory controllers.",
         "Reports them as mem_ue and mem_ce."],
    config=[("RESOURCES", "mem_ue mem_ce", "Names of the two resources, in this order, as defined in lsf.shared."),
            ("EDAC_DIR", "/sys/devices/system/edac/mc", "Directory holding the mc* memory controller directories."),
            ("INTERVAL", 300, "Seconds between reports (not less than 15).")],
    resources=[("mem_ue", "Numeric", "300", "Y", "Uncorrectable memory errors since boot"), ("mem_ce", "Numeric", "300", "Y", "Correctable memory errors since boot")],
    body=ELIM_HEAD + '''
ls "$EDAC_DIR"/mc*/ue_count > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
ue_name=$1
ce_name=$2
total() {
    cat "$EDAC_DIR"/mc*/"$1" 2>/dev/null | awk '{ s += $1 } END { printf "%d", s }'
}
while :; do
    report="2 $ue_name $(total ue_count) $ce_name $(total ce_count)"
''' + ELIM_LOOP_END,
    tests=[dict(name="counts", cfg={"EDAC_DIR": "{tmp}/mc"}, files={"{tmp}/mc/mc0/ue_count": "0\n", "{tmp}/mc/mc0/ce_count": "3\n", "{tmp}/mc/mc1/ue_count": "2\n", "{tmp}/mc/mc1/ce_count": "40\n"}, indices={"mem_ue": 2, "mem_ce": 43}, only=["mem_ue", "mem_ce"]),
           dict(name="no edac", cfg={"EDAC_DIR": "{tmp}/none"}, expect_exit="abort"),
           dict(name="not wanted", cfg={"EDAC_DIR": "{tmp}/mc"}, files={"{tmp}/mc/mc0/ue_count": "0\n"}, env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    install_extra=["# lsb.queues:  RES_REQ = select[mem_ue==0]"],
    caveats=["EDAC counters exist only when the platform's EDAC driver is loaded, and they reset at boot."],
    keywords=["lsf memory errors elim", "lsf edac load index", "lsf ecc dimm failure host", "lsf host health memory"],
    related=["gpu-health-elim", "oom-kill-count-elim", "close-hosts-on-failed-health"],
),
dict(
    slug="filesystem-latency-elim", app="fslat", kind="elim", language="bash",
    title="Report shared filesystem latency to LSF with an elim",
    description="LSF elim that times a small metadata operation on a shared filesystem from each host and reports the latency in milliseconds as an external load index.",
    category="load-indices",
    summary="A mount can be present and still unusably slow from one host, because of a bad link or a stuck client. Timing a real operation from each host exposes that, and the index can steer I/O-heavy jobs away.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected.",
         "Every INTERVAL seconds times a stat of PROBE_PATH under a timeout.",
         "Reports the elapsed milliseconds as fs_lat_ms, or TIMEOUT_MS when the operation did not finish."],
    config=[("RESOURCES", "fs_lat_ms", "Name of the resource, as defined in lsf.shared."),
            ("PROBE_PATH", "/scratch", "Directory on the filesystem to probe."),
            ("TIMEOUT_S", 10, "Seconds before the probe is abandoned."),
            ("TIMEOUT_MS", 99999, "Value reported when the probe times out or fails."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("fs_lat_ms", "Numeric", "60", "Y", "Latency of a stat on the shared filesystem in ms")],
    body=ELIM_HEAD + '''
while :; do
    start=$(date +%s%N)
    if timeout "$TIMEOUT_S" stat "$PROBE_PATH" > /dev/null 2>&1; then
        end=$(date +%s%N)
        latency=$(( (end - start) / 1000000 ))
    else
        latency=$TIMEOUT_MS
    fi
    report="1 $RESOURCES $latency"
''' + ELIM_LOOP_END,
    tests=[dict(name="fast", cfg={"PROBE_PATH": "{tmp}"}, stubs={"date": "if [ -e {tmp}/second ]; then echo 1000000042000000; else touch {tmp}/second; echo 1000000000000000; fi"}, indices={"fs_lat_ms": 42}, only=["fs_lat_ms"]),
           dict(name="missing path", cfg={"PROBE_PATH": "{tmp}/none"}, indices={"fs_lat_ms": 99999}),
           dict(name="not wanted", env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    caveats=["A stat of a directory is usually answered from the client cache after the first call, so this mostly detects hung or very slow mounts. Probe a file that another host rewrites if you need to see server latency.",
             "Uses GNU date for nanosecond timestamps."],
    keywords=["lsf filesystem latency elim", "lsf slow nfs host detect", "lsf lustre latency load index", "lsf io aware host selection"],
    related=["filesystem-mounted-elim", "scratch-free-space-elim", "check-filesystems-pre-exec"],
),
dict(
    slug="clock-offset-elim", app="clock", kind="elim", language="bash",
    title="Report each host's clock offset to LSF with an elim",
    description="LSF elim that reads the system time offset from chronyc tracking on each host and reports it in milliseconds as an external load index.",
    category="load-indices",
    summary="Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything. With the offset as a load index, drifting hosts are visible in lsload and can be excluded by a select.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected.",
         "Every INTERVAL seconds runs chronyc tracking and parses the System time line.",
         "Reports the absolute offset in milliseconds as clock_off_ms, or UNKNOWN_MS when chronyd does not answer."],
    config=[("RESOURCES", "clock_off_ms", "Name of the resource, as defined in lsf.shared."),
            ("CHRONYC", "chronyc", "chronyc command."),
            ("UNKNOWN_MS", 99999, "Value reported when the offset cannot be read."),
            ("INTERVAL", 300, "Seconds between reports (not less than 15).")],
    resources=[("clock_off_ms", "Numeric", "300", "Y", "Absolute clock offset from NTP in ms")],
    body=ELIM_HEAD + '''
while :; do
    offset=$("$CHRONYC" tracking 2>/dev/null |
        awk '/^System time/ { printf "%d", $4 * 1000; found = 1 } END { if (!found) exit 1 }') ||
        offset=$UNKNOWN_MS
    report="1 $RESOURCES ${offset:-$UNKNOWN_MS}"
''' + ELIM_LOOP_END,
    tests=[dict(name="in sync", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo 'Reference ID    : 0A000001 (ntp1)'; echo 'System time     : 0.000412345 seconds fast of NTP time'"}, indices={"clock_off_ms": 0}, only=["clock_off_ms"]),
           dict(name="drifted", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo 'System time     : 37.412000000 seconds slow of NTP time'"}, indices={"clock_off_ms": 37412}),
           dict(name="chronyd down", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo '506 Cannot talk to daemon'; exit 1"}, indices={"clock_off_ms": 99999}),
           dict(name="not wanted", env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    install_extra=["# lsb.queues:  RES_REQ = select[clock_off_ms<1000]"],
    keywords=["lsf clock drift elim", "lsf chrony load index", "lsf time sync host health", "lsf kerberos clock skew jobs fail"],
    related=["filesystem-mounted-elim", "memory-errors-elim", "close-hosts-on-failed-health"],
),
dict(
    slug="oom-kill-count-elim", app="oom", kind="elim", language="bash",
    title="Report recent OOM kills per host to LSF with an elim",
    description="LSF elim that reads the kernel's oom_kill counter from /proc/vmstat and reports how many OOM kills happened on each host in the last reporting window.",
    category="load-indices",
    summary="When the kernel OOM killer fires, jobs die with a bare exit code and users assume the host crashed. An index that shows which hosts are killing processes right now points straight at memory overcommit.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected or the kernel has no oom_kill counter.",
         "Every INTERVAL seconds reads the cumulative counter and subtracts the previous reading.",
         "Reports the difference as oom_kills."],
    config=[("RESOURCES", "oom_kills", "Name of the resource, as defined in lsf.shared."),
            ("VMSTAT", "/proc/vmstat", "File holding the oom_kill counter."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("oom_kills", "Numeric", "60", "Y", "OOM kills in the last interval")],
    body=ELIM_HEAD + '''
read_count() {
    awk '$1 == "oom_kill" { print $2; found = 1 } END { if (!found) exit 1 }' "$VMSTAT" 2>/dev/null
}
previous=$(read_count) || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    current=$(read_count) || current=$previous
    delta=$((current - previous))
    [ "$delta" -lt 0 ] && delta=0
    previous=$current
    report="1 $RESOURCES $delta"
''' + ELIM_LOOP_END,
    tests=[dict(name="first report is zero", cfg={"VMSTAT": "{tmp}/vmstat"}, files={"{tmp}/vmstat": "nr_free_pages 100\noom_kill 12\n"}, indices={"oom_kills": 0}, only=["oom_kills"]),
           dict(name="no counter", cfg={"VMSTAT": "{tmp}/vmstat"}, files={"{tmp}/vmstat": "nr_free_pages 100\n"}, expect_exit="abort"),
           dict(name="not wanted", cfg={"VMSTAT": "{tmp}/vmstat"}, files={"{tmp}/vmstat": "oom_kill 1\n"}, env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    caveats=["The oom_kill line in /proc/vmstat exists on Linux 4.13 and later.",
             "With cgroup memory limits, kills inside a job's cgroup are counted too; that is usually what you want to see."],
    keywords=["lsf oom kill elim", "lsf host out of memory detect", "lsf memory overcommit load index", "lsf jobs killed exit 137"],
    related=["memory-errors-elim", "require-memory-request", "cpu-temperature-elim"],
),
dict(
    slug="cpu-temperature-elim", app="cputemp", kind="elim", language="bash",
    title="Report CPU temperature to LSF with an elim",
    description="LSF elim that reads the hottest CPU package temperature from hwmon sysfs files on each host and reports it in degrees Celsius as a load index.",
    category="load-indices",
    summary="A failed fan or a blocked air path shows as one host running far hotter than its neighbours before it throttles or shuts down. Publishing CPU temperature as a load index makes such hosts stand out in lsload.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected or no temperature sensors are found.",
         "Every INTERVAL seconds reads every file matched by TEMP_GLOB, which hold millidegrees.",
         "Reports the highest value, in whole degrees, as cpu_temp."],
    config=[("RESOURCES", "cpu_temp", "Name of the resource, as defined in lsf.shared."),
            ("TEMP_GLOB", "/sys/class/hwmon/hwmon*/temp*_input", "sysfs temperature files in millidegrees Celsius."),
            ("INTERVAL", 60, "Seconds between reports (not less than 15).")],
    resources=[("cpu_temp", "Numeric", "60", "Y", "Hottest CPU sensor in C")],
    body=ELIM_HEAD + '''
hottest() {
    # shellcheck disable=SC2086
    cat $TEMP_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { if ($1 > m) m = $1; n++ }
                                      END { if (!n) exit 1; printf "%d", m / 1000 }'
}
hottest > /dev/null || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    temp=$(hottest) || temp=0
    report="1 $RESOURCES $temp"
''' + ELIM_LOOP_END,
    tests=[dict(name="hottest reported", cfg={"TEMP_GLOB": "{tmp}/hwmon*/temp*_input"}, files={"{tmp}/hwmon0/temp1_input": "54000\n", "{tmp}/hwmon0/temp2_input": "71500\n", "{tmp}/hwmon1/temp1_input": "48000\n"}, indices={"cpu_temp": 71}, only=["cpu_temp"]),
           dict(name="no sensors", cfg={"TEMP_GLOB": "{tmp}/none*/temp*_input"}, expect_exit="abort"),
           dict(name="not wanted", cfg={"TEMP_GLOB": "{tmp}/hwmon*/temp*_input"}, files={"{tmp}/hwmon0/temp1_input": "54000\n"}, env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    caveats=["hwmon also exposes board, NVMe and other sensors. Narrow TEMP_GLOB to the coretemp or k10temp device on your hardware if you want CPU packages only."],
    keywords=["lsf cpu temperature elim", "lsf host overheating detect", "lsf hwmon load index", "lsf thermal monitoring"],
    related=["gpu-health-elim", "node-power-elim", "oom-kill-count-elim"],
),
dict(
    slug="node-power-elim", app="power", kind="elim", language="bash",
    title="Report host power draw to LSF with an elim",
    description="LSF elim that derives average CPU package power in watts from RAPL energy counters between reports and publishes it as an external load index.",
    category="energy-power",
    summary="To manage a power budget you first need to see power next to the scheduler's view of each host. This elim turns the RAPL energy counters into watts and reports them where lsload and resource requirements can use them.",
    how=["Exits with ELIM_ABORT_VALUE where the resource is not expected or the host has no RAPL counters.",
         "Every INTERVAL seconds sums the package energy counters and divides the increase by the elapsed time.",
         "Reports the result as power_w; a counter wrap repeats the previous value instead of a negative number."],
    config=[("RESOURCES", "power_w", "Name of the resource, as defined in lsf.shared."),
            ("RAPL_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/energy_uj", "Package energy counters in microjoules."),
            ("INTERVAL", 30, "Seconds between reports (not less than 15).")],
    resources=[("power_w", "Numeric", "30", "Y", "CPU package power in W")],
    body=ELIM_HEAD + '''
energy_uj() {
    # shellcheck disable=SC2086
    cat $RAPL_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { s += $1; n++ }
                                      END { if (!n) exit 1; printf "%.0f", s }'
}
last_e=$(energy_uj) || exit "${ELIM_ABORT_VALUE:-97}"
last_t=$(date +%s)
watts=0
while :; do
    now_e=$(energy_uj) || now_e=$last_e
    now_t=$(date +%s)
    if [ "$now_t" -gt "$last_t" ] && [ "$now_e" -ge "$last_e" ]; then
        watts=$(( (now_e - last_e) / 1000000 / (now_t - last_t) ))
    fi
    last_e=$now_e
    last_t=$now_t
    report="1 $RESOURCES $watts"
''' + ELIM_LOOP_END,
    tests=[dict(name="first report", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj"}, files={"{tmp}/rapl0/energy_uj": "5000000000\n"}, indices={"power_w": 0}, only=["power_w"]),
           dict(name="no rapl", cfg={"RAPL_GLOB": "{tmp}/none*/energy_uj"}, expect_exit="abort"),
           dict(name="not wanted", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj"}, files={"{tmp}/rapl0/energy_uj": "1\n"}, env={"LSF_RESOURCES": "x"}, expect_exit="abort")],
    caveats=["This is CPU package power, not whole-host power. For the latter read the BMC and report that value instead.",
             "energy_uj is readable only by root on recent kernels; an elim is started by LIM, which normally runs as root.",
             "Only the first report (0 W, before a second sample exists) is covered by the tests."],
    keywords=["lsf power draw elim", "lsf rapl watts load index", "lsf power monitoring", "lsf energy aware scheduling elim"],
    related=["record-job-energy", "set-cpu-governor-pre-post", "cpu-temperature-elim"],
),
# ------------------------------------------------------------ job starters
dict(
    slug="module-environment-starter", kind="job starter", language="bash",
    title="LSF job starter that gives jobs a clean module environment",
    description="LSF queue-level job starter that initializes environment modules, purges modules inherited from the login session and loads site defaults before the job.",
    category="job-starters",
    summary="LSF copies the submission environment into the job, including whatever modules the user had loaded at the time. Jobs then depend on the state of a login shell nobody remembers. This starter gives every job the same known starting point.",
    how=["Sources the modules initialization script if it exists.",
         "Purges inherited modules and loads the modules in DEFAULT_MODULES.",
         "Replaces itself with the user's command, so exit status and signals pass through unchanged."],
    config=[("MODULES_INIT", "/etc/profile.d/modules.sh", "Script that defines the module command."),
            ("DEFAULT_MODULES", "", "Space-separated modules to load for every job."),
            ("PURGE", 1, "Set to 0 to keep modules inherited from the submission environment.")],
    body='''
if [ -r "$MODULES_INIT" ]; then
    # shellcheck disable=SC1090
    . "$MODULES_INIT"
    if command -v module > /dev/null 2>&1; then
        [ "$PURGE" = 1 ] && module purge > /dev/null 2>&1
        for m in $DEFAULT_MODULES; do
            module load "$m" > /dev/null 2>&1 || echo "job starter: cannot load module $m" >&2
        done
    fi
fi
# LSF passes the user's command either as separate words or, when the starter
# is configured with "%USRCMD", as one string.
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
''',
    install='''cp module-environment-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/module-environment-starter.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/module-environment-starter.sh "%USRCMD"
badmin reconfig''',
    tests=[dict(name="runs command words", cfg={"MODULES_INIT": "{tmp}/none"}, args=["echo", "hello", "world"], stdout=r"^hello world\n$"),
           dict(name="runs command string", cfg={"MODULES_INIT": "{tmp}/none"}, args=["echo one; echo two"], stdout=r"^one\ntwo\n$"),
           dict(name="loads modules", cfg={"MODULES_INIT": "{tmp}/mod.sh", "DEFAULT_MODULES": "gcc openmpi"}, files={"{tmp}/mod.sh": "module() { echo \"module $*\" >> {tmp}/calls; }\n"}, args=["true"], check=["read(tmp + '/calls') == 'module purge\\nmodule load gcc\\nmodule load openmpi\\n'"]),
           dict(name="exit status passes through", cfg={"MODULES_INIT": "{tmp}/none"}, args=["exit 7"], expect_exit=7)],
    caveats=["Jobs that rely on modules loaded before bsub will break when PURGE is on; announce the change and have users load modules in the job script.",
             "With \"%USRCMD\" in the starter line the whole command arrives as one string and is run by /bin/sh."],
    keywords=["lsf job starter example", "lsf JOB_STARTER modules", "lsf clean environment for jobs", "lsf module purge job"],
    related=["limit-core-and-umask-starter", "low-priority-nice-starter", "clear-preload-variables"],
),
dict(
    slug="limit-core-and-umask-starter", kind="job starter", language="bash",
    title="LSF job starter that sets umask and resource limits",
    description="LSF queue-level job starter that applies a site umask, disables core dumps and raises the open-file and stack limits before running the user's command.",
    category="job-starters",
    summary="Jobs inherit limits and umask from the daemon that starts them, not from the user's login shell, so output files come out with surprising permissions and codes fail on a low stack or file limit. This starter sets them explicitly for every job in the queue.",
    how=["Sets the umask to UMASK.",
         "Applies each configured ulimit and reports, without failing, any the host does not allow.",
         "Replaces itself with the user's command."],
    config=[("UMASK", "027", "umask for job processes."),
            ("CORE_LIMIT", "0", "ulimit -c value; empty leaves it unchanged."),
            ("NOFILE_LIMIT", "65536", "ulimit -n value; empty leaves it unchanged."),
            ("STACK_LIMIT", "unlimited", "ulimit -s value; empty leaves it unchanged.")],
    body='''
umask "$UMASK"
set_limit() {
    [ -n "$2" ] || return 0
    ulimit "$1" "$2" 2>/dev/null || echo "job starter: cannot set ulimit $1 $2 on $(hostname)" >&2
}
set_limit -c "$CORE_LIMIT"
set_limit -n "$NOFILE_LIMIT"
set_limit -s "$STACK_LIMIT"
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
''',
    install='''cp limit-core-and-umask-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/limit-core-and-umask-starter.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/limit-core-and-umask-starter.sh "%USRCMD"
badmin reconfig''',
    tests=[dict(name="umask and core", cfg={"NOFILE_LIMIT": "", "STACK_LIMIT": ""}, args=["umask; ulimit -c"], stdout=r"^0027\n0\n$"),
           dict(name="words form", cfg={"NOFILE_LIMIT": "", "STACK_LIMIT": ""}, args=["echo", "ok"], stdout=r"^ok\n$"),
           dict(name="bad limit reported not fatal", cfg={"NOFILE_LIMIT": "notanumber", "STACK_LIMIT": ""}, args=["echo ran"], stdout="ran", stderr="cannot set ulimit -n")],
    caveats=["Limits given with bsub options (for example -C or -S) are applied by LSF before the starter runs; the starter then overrides them. Leave a knob empty if users should keep control of that limit.",
             "A starter cannot raise a hard limit above what the daemon's own limits allow."],
    keywords=["lsf job starter ulimit", "lsf umask for jobs", "lsf stack size unlimited jobs", "lsf JOB_STARTER limits"],
    related=["module-environment-starter", "default-core-limit-zero", "low-priority-nice-starter"],
),
dict(
    slug="low-priority-nice-starter", kind="job starter", language="bash",
    title="LSF job starter that runs scavenger jobs at low priority",
    description="LSF queue-level job starter for scavenger queues that runs the user's command under nice and idle I/O priority, so it yields to other work on the host.",
    category="job-starters",
    summary="Jobs in an opportunistic queue should not slow down the paying work they share a host with. Running them niced and in the idle I/O class lets them use spare cycles and disk time without competing.",
    how=["Builds a command prefix from nice and, when available, ionice.",
         "Runs the user's command under that prefix.",
         "Falls back to running the command unchanged if neither tool is present."],
    config=[("NICE_LEVEL", 19, "nice value for the job."),
            ("IONICE_CLASS", 3, "ionice class: 3 is idle, 2 is best effort. Empty disables ionice.")],
    body='''
prefix=""
if command -v nice > /dev/null 2>&1; then
    prefix="nice -n $NICE_LEVEL"
fi
if [ -n "$IONICE_CLASS" ] && command -v ionice > /dev/null 2>&1; then
    prefix="$prefix ionice -c $IONICE_CLASS"
fi
# shellcheck disable=SC2086
if [ $# -eq 1 ]; then
    exec $prefix /bin/sh -c "$1"
fi
# shellcheck disable=SC2086
exec $prefix "$@"
''',
    install='''cp low-priority-nice-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/low-priority-nice-starter.sh
# lsb.queues, inside the scavenger queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/low-priority-nice-starter.sh "%USRCMD"
badmin reconfig''',
    tests=[dict(name="niced", cfg={"IONICE_CLASS": ""}, args=["nice"], stdout=r"^19\n$"),
           dict(name="ionice used", stubs={"ionice": "echo \"ionice $1 $2\" >> {tmp}/calls; shift 2; exec \"$@\""}, args=["echo", "ran"], stdout="ran", check=["read(tmp + '/calls') == 'ionice -c 3\\n'"]),
           dict(name="exit status", cfg={"IONICE_CLASS": ""}, args=["exit 3"], expect_exit=3)],
    caveats=["A queue can also be given a nice value in its lsb.queues definition; the starter adds the I/O class.",
             "The idle I/O class only has an effect with I/O schedulers that support priorities (BFQ, or CFQ on older kernels)."],
    keywords=["lsf nice jobs", "lsf scavenger queue low priority", "lsf ionice job starter", "lsf opportunistic jobs"],
    related=["module-environment-starter", "limit-core-and-umask-starter", "require-rerunnable-in-preemptable-queue"],
),
dict(
    slug="apptainer-job-starter", kind="job starter", language="bash",
    title="LSF job starter that runs jobs inside an Apptainer image",
    description="LSF queue-level job starter that runs the user's command inside the Apptainer image named in the job environment, binding the site's shared filesystems.",
    category="containers",
    summary="Users want to run their command in a container without wrapping every job script in the runtime's syntax. With this starter on a queue, setting one environment variable at submission is enough.",
    how=["Reads the image path from the environment variable named in IMAGE_VAR; without it the command runs natively.",
         "Checks that the image is readable and fails the job with a clear message if not.",
         "Runs the command with apptainer exec, binding BIND_PATHS and adding --nv when the job has GPUs."],
    config=[("IMAGE_VAR", "CONTAINER_IMAGE", "Environment variable that names the image."),
            ("APPTAINER", "apptainer", "Runtime command: apptainer or singularity."),
            ("BIND_PATHS", "/home,/scratch,/project", "Comma-separated paths to bind into the container."),
            ("GPU_FLAG", "--nv", "Flag added when the job has GPUs assigned.")],
    body='''
eval "image=\\${$IMAGE_VAR:-}"
run_native() {
    if [ $# -eq 1 ]; then
        exec /bin/sh -c "$1"
    fi
    exec "$@"
}
# shellcheck disable=SC2154
[ -n "$image" ] || run_native "$@"
case "$image" in
    /*) if [ ! -r "$image" ]; then
            echo "job starter: container image $image is not readable on $(hostname)" >&2
            exit 1
        fi ;;
esac
flags="--bind $BIND_PATHS"
[ -n "${CUDA_VISIBLE_DEVICES:-}" ] && flags="$flags $GPU_FLAG"
# shellcheck disable=SC2086
if [ $# -eq 1 ]; then
    exec "$APPTAINER" exec $flags "$image" /bin/sh -c "$1"
fi
# shellcheck disable=SC2086
exec "$APPTAINER" exec $flags "$image" "$@"
''',
    install='''cp apptainer-job-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/apptainer-job-starter.sh
# lsb.queues, inside the container queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/apptainer-job-starter.sh "%USRCMD"
badmin reconfig
# users:  CONTAINER_IMAGE=/apps/containers/pytorch.sif bsub -q containers python train.py''',
    tests=[dict(name="native when no image", args=["echo native"], stdout=r"^native\n$"),
           dict(name="in container", cfg={"APPTAINER": "{tmp}/bin/apptainer"}, files={"{tmp}/a.sif": "x"}, stubs={"apptainer": "echo \"apptainer $*\""}, env={"CONTAINER_IMAGE": "{tmp}/a.sif"}, args=["python train.py"], stdout=r"apptainer exec --bind /home,/scratch,/project \S+/a\.sif /bin/sh -c python train\.py"),
           dict(name="gpu flag", cfg={"APPTAINER": "{tmp}/bin/apptainer"}, files={"{tmp}/a.sif": "x"}, stubs={"apptainer": "echo \"apptainer $*\""}, env={"CONTAINER_IMAGE": "{tmp}/a.sif", "CUDA_VISIBLE_DEVICES": "0"}, args=["nvidia-smi"], stdout="--nv"),
           dict(name="missing image", env={"CONTAINER_IMAGE": "/nonexistent/x.sif"}, args=["true"], expect_exit=1, stderr="not readable")],
    caveats=["The starter trusts the image variable; pair it with the image validation esub, or fix the image in the starter for queues where users must not choose.",
             "CUDA_VISIBLE_DEVICES as the sign of a GPU job assumes LSF sets it for GPU jobs on your cluster, which depends on your GPU configuration.",
             "LSF's built-in container support through application profiles is the supported route for Docker and for site-fixed images."],
    keywords=["lsf apptainer job starter", "lsf singularity jobs", "lsf run job in container", "lsf JOB_STARTER container"],
    related=["validate-container-image", "remove-leftover-containers", "module-environment-starter"],
),
# -------------------------------------------------------- admin utilities
dict(
    slug="close-hosts-on-failed-health", kind="admin utility", language="bash",
    title="Close LSF hosts that fail a health check and reopen them",
    description="LSF admin utility for cron on each host: runs a health script, closes the host with badmin hclose and a comment when it fails, and reopens it on recovery.",
    category="health-checks",
    summary="Most sites have a host health script; the missing piece is the link to LSF. This tool runs the script, closes the host with the failure reason as the comment, and reopens only hosts that it closed itself.",
    how=["Runs HEALTH_SCRIPT and also treats marker files left by the pre-exec checks as failures.",
         "On failure runs badmin hclose with the first line of the script's output as the comment and records a state file.",
         "On success, if the state file exists, runs badmin hopen and removes it; hosts closed by an administrator are left alone."],
    config=[("HEALTH_SCRIPT", "/opt/site/bin/node_health", "Executable that exits 0 when the host is healthy and prints a reason otherwise."),
            ("MARKER_DIR", "/var/tmp/lsf_health", "Directory where pre-exec checks leave failure markers."),
            ("STATE_FILE", "/var/run/lsf_health_closed", "Remembers that this tool closed the host."),
            ("BADMIN", "badmin", "badmin command (source the LSF profile in the cron entry, or give a full path)."),
            ("TIMEOUT", 60, "Seconds before the health script counts as hung.")],
    body='''
host=$(hostname)
reason=""
if [ -x "$HEALTH_SCRIPT" ]; then
    out=$(timeout "$TIMEOUT" "$HEALTH_SCRIPT" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        reason=$(printf '%s\\n' "$out" | head -n 1)
        reason=${reason:-health script exit $rc}
    fi
fi
if [ -z "$reason" ] && [ -d "$MARKER_DIR" ]; then
    for marker in "$MARKER_DIR"/*_failed; do
        [ -e "$marker" ] || continue
        reason="pre-exec check: $(head -n 1 "$marker" | cut -d' ' -f2-)"
        break
    done
fi
if [ -n "$reason" ]; then
    if [ ! -e "$STATE_FILE" ]; then
        "$BADMIN" hclose -C "health: $reason" "$host" && echo "$reason" > "$STATE_FILE"
    fi
    exit 1
fi
if [ -e "$STATE_FILE" ]; then
    "$BADMIN" hopen -C "health: recovered" "$host" && rm -f -- "$STATE_FILE"
fi
exit 0
''',
    install='''cp close-hosts-on-failed-health.sh /usr/local/sbin/lsf-health-close && chmod 755 /usr/local/sbin/lsf-health-close
mkdir -p -m 1777 /var/tmp/lsf_health
# /etc/cron.d/lsf-health on every execution host (root, or an LSF administrator account):
*/5 * * * * root . /shared/lsf/conf/profile.lsf && /usr/local/sbin/lsf-health-close
# after repairing a host, remove the pre-exec markers so it can reopen:
rm -f /var/tmp/lsf_health/*_failed''',
    tests=[dict(name="healthy nothing to do", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER_DIR": "{tmp}/m", "STATE_FILE": "{tmp}/state", "BADMIN": "{tmp}/bin/badmin"}, stubs={"health": "exit 0", "badmin": "echo \"$@\" >> {tmp}/calls", "hostname": "echo node001"}, expect_exit=0, check=["read(tmp + '/calls') == ''"]),
           dict(name="fails and closes", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER_DIR": "{tmp}/m", "STATE_FILE": "{tmp}/state", "BADMIN": "{tmp}/bin/badmin"}, stubs={"health": "echo 'scratch not mounted'; exit 2", "badmin": "echo \"$@\" >> {tmp}/calls", "hostname": "echo node001"}, expect_exit=1, check=["read(tmp + '/calls') == 'hclose -C health: scratch not mounted node001\\n'", "os.path.exists(tmp + '/state')"]),
           dict(name="already closed not repeated", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER_DIR": "{tmp}/m", "STATE_FILE": "{tmp}/state", "BADMIN": "{tmp}/bin/badmin"}, files={"{tmp}/state": "x"}, stubs={"health": "exit 2", "badmin": "echo \"$@\" >> {tmp}/calls", "hostname": "echo node001"}, expect_exit=1, check=["read(tmp + '/calls') == ''"]),
           dict(name="recovers and reopens", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER_DIR": "{tmp}/m", "STATE_FILE": "{tmp}/state", "BADMIN": "{tmp}/bin/badmin"}, files={"{tmp}/state": "x"}, stubs={"health": "exit 0", "badmin": "echo \"$@\" >> {tmp}/calls", "hostname": "echo node001"}, expect_exit=0, check=["'hopen' in read(tmp + '/calls')", "not os.path.exists(tmp + '/state')"]),
           dict(name="pre-exec marker closes", cfg={"HEALTH_SCRIPT": "{tmp}/bin/none", "MARKER_DIR": "{tmp}/m", "STATE_FILE": "{tmp}/state", "BADMIN": "{tmp}/bin/badmin"}, files={"{tmp}/m/gpu_check_failed": "1800000000 job 4711: nvidia-smi failed\n"}, stubs={"badmin": "echo \"$@\" >> {tmp}/calls", "hostname": "echo node001"}, expect_exit=1, check=["'pre-exec check: job 4711: nvidia-smi failed' in read(tmp + '/calls')"])],
    caveats=["badmin hclose must be run by root or an LSF administrator, and the comment shows under ADMIN ACTION COMMENT in bhosts -l.",
             "Closing a host stops new jobs being dispatched there; check on your version how it treats jobs already running.",
             "A marker file keeps the host closed until someone removes it, which is deliberate: a human should look at a host that failed a pre-exec."],
    keywords=["lsf close host automatically", "lsf badmin hclose script", "lsf node health check cron", "lsf host health integration"],
    related=["check-filesystems-pre-exec", "check-gpus-pre-exec", "filesystem-mounted-elim"],
),
dict(
    slug="run-esub-locally", kind="admin utility", language="python",
    title="Test an LSF esub from the command line without bsub",
    description="LSF admin utility in Python that builds a bsub parameter file from NAME=value arguments, runs an esub against it and prints the verdict and any changes.",
    category="admin-utilities",
    summary="Debugging an esub by submitting real jobs is slow and fills the queue with test jobs. This tool fakes what bsub gives an esub, a parameter file and the three environment variables, and shows what the esub decided.",
    how=["Writes the NAME=value arguments to a temporary parameter file in the format bsub uses.",
         "Runs the esub with LSB_SUB_PARM_FILE, LSB_SUB_MODIFY_FILE, LSB_SUB_MODIFY_ENVFILE and LSB_SUB_ABORT_VALUE set.",
         "Prints whether the job would be accepted or rejected, the esub's messages, and the contents of both modify files."],
    config=[("ABORT_VALUE", 97, "Value passed as LSB_SUB_ABORT_VALUE.")],
    imports="import os;import subprocess;import sys;import tempfile",
    body='''
def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ESUB [NAME=value ...]\\n"
                         "example: %s ./esub.maxrun LSB_SUB_QUEUE=short "
                         "LSB_SUB_RLIMIT_RUN=36000\\n" % (argv[0], argv[0]))
        return 2
    esub = argv[1]
    work = tempfile.mkdtemp(prefix="esubtest_")
    parm = os.path.join(work, "parm")
    modify = os.path.join(work, "modify")
    envfile = os.path.join(work, "modify_env")
    with open(parm, "w") as fh:
        for arg in argv[2:]:
            if "=" not in arg:
                sys.stderr.write("ignoring argument without '=': %s\\n" % arg)
                continue
            name, value = arg.split("=", 1)
            bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
            fh.write(("%s=%s\\n" if bare else '%s="%s"\\n') % (name, value))
    env = dict(os.environ, LSB_SUB_PARM_FILE=parm, LSB_SUB_MODIFY_FILE=modify,
               LSB_SUB_MODIFY_ENVFILE=envfile,
               LSB_SUB_ABORT_VALUE=str(ABORT_VALUE))
    try:
        proc = subprocess.run([esub], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)
    except OSError as exc:
        sys.stderr.write("cannot run %s: %s\\n" % (esub, exc))
        return 2
    rejected = proc.returncode == ABORT_VALUE
    print("verdict : %s (exit %d)" % ("REJECT" if rejected else "accept",
                                      proc.returncode))
    if proc.stderr.strip():
        print("message : " + proc.stderr.strip().replace("\\n", "\\n          "))
    if proc.stdout.strip():
        print("stdout  : (passed to eexec) " + proc.stdout.strip())
    for label, path in (("options ", modify), ("env     ", envfile)):
        if os.path.exists(path) and os.path.getsize(path):
            with open(path) as fh:
                for line in fh:
                    print("%s: %s" % (label, line.rstrip("\\n")))
            if rejected:
                print("WARNING : the esub rejected the job but wrote to a modify file")
    for path in (parm, modify, envfile):
        if os.path.exists(path):
            os.unlink(path)
    os.rmdir(work)
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
''',
    install='''cp run-esub-locally.py /usr/local/bin/lsf-esub-test && chmod 755 /usr/local/bin/lsf-esub-test
lsf-esub-test $LSF_SERVERDIR/esub.maxrun LSB_SUB_QUEUE=short LSB_SUB_RLIMIT_RUN=36000''',
    tests=[dict(name="esub not executable", files={"{tmp}/esub.x": "#!/bin/sh\nexit 0\n"}, args=["{tmp}/esub.x", "LSB_SUB_NUM_PROCESSORS=4"], expect_exit=2, stderr="cannot run"),
           dict(name="rejecting esub", stubs={"esub.r": "grep -q 'LSB_SUB_QUEUE=\"short\"' \"$LSB_SUB_PARM_FILE\" && { echo 'too long' >&2; exit \"$LSB_SUB_ABORT_VALUE\"; }; exit 0"}, args=["{tmp}/bin/esub.r", "LSB_SUB_QUEUE=short", "LSB_SUB_RLIMIT_RUN=36000"], expect_exit=1, stdout=r"verdict : REJECT \(exit 97\)\nmessage : too long"),
           dict(name="accept with modifications", stubs={"esub.m": "echo 'LSB_SUB_QUEUE=\"gpu\"' >> \"$LSB_SUB_MODIFY_FILE\"; echo 'OMP_NUM_THREADS=4' >> \"$LSB_SUB_MODIFY_ENVFILE\""}, args=["{tmp}/bin/esub.m", "LSB_SUB_NUM_PROCESSORS=4"], expect_exit=0, stdout=r"verdict : accept \(exit 0\)\noptions : LSB_SUB_QUEUE=\"gpu\"\nenv     : OMP_NUM_THREADS=4"),
           dict(name="usage", args=[], expect_exit=2, stderr="usage")],
    caveats=["It reproduces the documented interface only. Behaviour that depends on mbatchd, such as whether a modified value is then accepted, still needs a real submission.",
             "The esub under test runs as you, with your environment, just as it would under bsub."],
    keywords=["test lsf esub", "debug esub script", "lsf LSB_SUB_PARM_FILE example", "lsf esub development"],
    related=["check-elim-output", "require-run-limit", "cap-run-limit-by-queue"],
),
dict(
    slug="check-elim-output", kind="admin utility", language="python",
    title="Validate the output of an LSF elim before installing it",
    description="LSF admin utility in Python that runs an elim for a few reports and checks each line against the load update format LIM expects, flagging common mistakes.",
    category="admin-utilities",
    summary="An elim with a malformed report line is ignored without much explanation, and the resource simply never appears in lsload. This tool runs the elim the way MELIM does and checks every line it prints.",
    how=["Starts the elim with LSF_RESOURCES and LSF_MASTER set as given on the command line.",
         "Reads the requested number of report lines with a timeout and checks each: a count followed by that many name and numeric value pairs.",
         "Prints each line with a verdict, warns about reports less than 15 seconds apart, and stops the elim."],
    config=[("LINE_TIMEOUT", 120, "Seconds to wait for each report line."),
            ("MIN_INTERVAL", 15, "Reports closer together than this many seconds draw a warning.")],
    imports="import os;import re;import select;import signal;import subprocess;import sys;import time",
    body='''
LINE = re.compile(r"^(\\d+)((?: \\S+ \\S+)*) ?$")


def check(line):
    if not line.endswith("\\n"):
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
    while b"\\n" not in buf[0]:
        left = deadline - time.time()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            return None
        chunk = os.read(fd, 4096)
        if not chunk:
            rest, buf[0] = buf[0], b""
            return rest.decode("ascii", "replace")
        buf[0] += chunk
    line, _, buf[0] = buf[0].partition(b"\\n")
    return line.decode("ascii", "replace") + "\\n"


def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ELIM [reports=2] [LSF_RESOURCES='a b'] "
                         "[LSF_MASTER=Y|N]\\n" % argv[0])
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
        sys.stderr.write("cannot run %s: %s\\n" % (argv[1], exc))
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
            print("%s %s%s" % ("FAIL" if problem else "ok  ", line.rstrip("\\n"),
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
''',
    install='''cp check-elim-output.py /usr/local/bin/lsf-elim-check && chmod 755 /usr/local/bin/lsf-elim-check
lsf-elim-check $LSF_SERVERDIR/elim.scratch reports=2 LSF_RESOURCES="scratch_free"''',
    tests=[dict(name="good elim", stubs={"elim.good": "echo '2 a 1 b 2.5'; sleep 30"}, args=["{tmp}/bin/elim.good", "reports=1"], expect_exit=0, stdout=r"^ok   2 a 1 b 2\.5\n$"),
           dict(name="wrong count", stubs={"elim.bad": "echo '3 a 1 b 2'; sleep 30"}, args=["{tmp}/bin/elim.bad", "reports=1"], expect_exit=1, stdout="FAIL 3 a 1 b 2   <- count says 3 indices but 2"),
           dict(name="non numeric", stubs={"elim.str": "echo '1 a hello'; sleep 30"}, args=["{tmp}/bin/elim.str", "reports=1"], expect_exit=1, stdout="not numeric"),
           dict(name="abort value", stubs={"elim.abort": "exit 97"}, args=["{tmp}/bin/elim.abort"], expect_exit=0, stdout="not needed on this host"),
           dict(name="too fast", cfg={"MIN_INTERVAL": 15}, stubs={"elim.fast": "echo '1 a 1'; echo '1 a 2'; sleep 30"}, args=["{tmp}/bin/elim.fast", "reports=2"], expect_exit=0, stdout="warn reports 0 s apart"),
           dict(name="usage", args=[], expect_exit=2, stderr="usage")],
    caveats=["String and Boolean external resources are not reported by an elim loop in this form, so only numeric values are accepted here.",
             "The value 97 for ELIM_ABORT_VALUE is the documented default; if your LIM sets another value, an aborting elim is reported as a failure."],
    keywords=["test lsf elim", "lsf elim output format", "lsf elim not showing in lsload", "debug elim script"],
    related=["run-esub-locally", "scratch-free-space-elim", "flexlm-license-elim"],
),
]
