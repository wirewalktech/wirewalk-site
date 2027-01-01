LUA_NODE = ["Needs a Lua interpreter (5.1 or later) on every compute node."]
TP = ["TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count."] + LUA_NODE

P("taskprolog-set-tmpdir", "Point TMPDIR at the job's scratch directory", "task-hooks", "TaskProlog",
  """Export TMPDIR for every task so temporary files go to the job's private scratch directory
  instead of the shared /tmp. Works with a Prolog that creates the directory.""",
  """
  local job = os.getenv("SLURM_JOB_ID")
  if job ~= nil and job:match("^%d+$") then
    print(string.format("export TMPDIR=%s/%s", SCRATCH_ROOT, job))
  end
  """,
  cfg='SCRATCH_ROOT = "/local/scratch"',
  tests=[dict(env={"SLURM_JOB_ID": "4242"}, exit=0, stdout="export TMPDIR=/local/scratch/4242"), dict(env={}, exit=0, nstdout="export")],
  caveats=TP)

P("taskprolog-omp-threads", "Export OMP_NUM_THREADS from the task's CPU count", "task-hooks", "TaskProlog",
  """Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has not set it, so
  threaded programs match their allocation by default.""",
  """
  if os.getenv("OMP_NUM_THREADS") == nil then
    local cpus = tonumber(os.getenv("SLURM_CPUS_PER_TASK") or "") or 1
    print(string.format("export OMP_NUM_THREADS=%d", cpus))
  end
  """,
  tests=[dict(env={"SLURM_CPUS_PER_TASK": "8"}, exit=0, stdout="export OMP_NUM_THREADS=8"), dict(env={}, exit=0, stdout="export OMP_NUM_THREADS=1"),
         dict(env={"OMP_NUM_THREADS": "2", "SLURM_CPUS_PER_TASK": "8"}, exit=0, nstdout="export")],
  caveats=TP)

P("taskprolog-cuda-cache-path", "Move the CUDA and framework caches to scratch", "task-hooks", "TaskProlog",
  """For GPU tasks, export cache locations for the CUDA JIT, PyTorch and Hugging Face under the
  user's scratch space, keeping many gigabytes of cache out of home directories.""",
  """
  local user = os.getenv("USER") or os.getenv("SLURM_JOB_USER")
  if os.getenv("CUDA_VISIBLE_DEVICES") == nil or user == nil or not user:match("^[%w_%.%-]+$") then return end
  local root = string.format("%s/%s/.cache", SCRATCH, user)
  for name, sub in pairs(CACHES) do
    if os.getenv(name) == nil then print(string.format("export %s=%s/%s", name, root, sub)) end
  end
  """,
  cfg="""
  SCRATCH = "/scratch"
  CACHES = { CUDA_CACHE_PATH = "nv", TORCH_HOME = "torch", HF_HOME = "huggingface" }
  """,
  tests=[dict(env={"CUDA_VISIBLE_DEVICES": "0", "USER": "alice"}, exit=0, stdout="export HF_HOME=/scratch/alice/.cache/huggingface"),
         dict(env={"CUDA_VISIBLE_DEVICES": "0", "USER": "alice", "HF_HOME": "/x"}, exit=0, nstdout="HF_HOME"), dict(env={"USER": "alice"}, exit=0, nstdout="export")],
  caveats=TP)

P("taskprolog-job-banner", "Print a job banner at the top of the output", "task-hooks", "TaskProlog",
  """Print a short header into the job's output from the first task of the batch step: job id,
  nodes, CPUs and start time. Every log then records where and when it ran.""",
  """
  if os.getenv("SLURM_PROCID") ~= "0" or os.getenv("SLURM_STEP_ID") ~= nil and os.getenv("SLURM_STEP_ID") ~= "0" then return end
  print(string.format("print ==== job %s on %s, %s task(s), started %s ====", os.getenv("SLURM_JOB_ID") or "?",
                      os.getenv("SLURM_JOB_NODELIST") or "?", os.getenv("SLURM_NTASKS") or "1", os.date("%Y-%m-%d %H:%M:%S")))
  """,
  tests=[dict(env={"SLURM_PROCID": "0", "SLURM_JOB_ID": "4242", "SLURM_JOB_NODELIST": "node017", "SLURM_NTASKS": "4"}, exit=0,
              stdout="print ==== job 4242 on node017, 4 task(s), started 2027-01-01 16:00:00 ===="),
         dict(env={"SLURM_PROCID": "3", "SLURM_JOB_ID": "4242"}, exit=0, nstdout="print")],
  caveats=TP + ["Lines that start with 'print ' are written to the task's standard output by slurmstepd."])

P("taskprolog-unset-proxy", "Unset proxy variables inside jobs", "task-hooks", "TaskProlog",
  """Remove http_proxy and related variables from every task's environment on clusters where
  compute nodes reach the network directly and a login-node proxy setting only breaks things.""",
  """
  for _, name in ipairs(VARS) do
    if os.getenv(name) ~= nil then print("unset " .. name) end
  end
  """,
  cfg='VARS = { "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ftp_proxy", "all_proxy" }',
  tests=[dict(env={"http_proxy": "http://p:3128", "HTTPS_PROXY": "http://p:3128"}, exit=0, stdout="unset http_proxy"), dict(env={}, exit=0, nstdout="unset")],
  caveats=TP)

P("taskprolog-scratch-variable", "Export a SCRATCH variable for each job", "task-hooks", "TaskProlog",
  """Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space and a per-job
  subdirectory, so scripts can be written without hard-coded paths.""",
  """
  local user, job = os.getenv("USER") or os.getenv("SLURM_JOB_USER"), os.getenv("SLURM_JOB_ID")
  if user == nil or job == nil or not user:match("^[%w_%.%-]+$") or not job:match("^%d+$") then return end
  print(string.format("export SCRATCH=%s/%s", ROOT, user))
  print(string.format("export JOB_SCRATCH=%s/%s/%s", ROOT, user, job))
  """,
  cfg='ROOT = "/scratch"',
  tests=[dict(env={"USER": "alice", "SLURM_JOB_ID": "4242"}, exit=0, stdout="export JOB_SCRATCH=/scratch/alice/4242"), dict(env={"USER": "alice"}, exit=0, nstdout="export")],
  caveats=TP + ["The script exports the path but does not create it. Create JOB_SCRATCH in a prolog or in the job script."])

P("taskprolog-print-binding", "Show each task's CPU binding in the job output", "task-hooks", "TaskProlog",
  """Print the CPU list each task is bound to at the top of the output when a debug variable is
  set. The quickest way to answer whether binding is doing what the user thinks.""",
  """
  if os.getenv(SWITCH) ~= "1" then return end
  local fh = io.open("/proc/self/status", "r")
  if fh == nil then return end
  for line in fh:lines() do
    local cpus = line:match("^Cpus_allowed_list:%s*(%S+)")
    if cpus then
      print(string.format("print task %s on %s bound to CPUs %s", os.getenv("SLURM_PROCID") or "?", os.getenv("SLURMD_NODENAME") or "?", cpus))
    end
  end
  fh:close()
  """,
  cfg='SWITCH = "SHOW_BINDING" -- users opt in with: export SHOW_BINDING=1',
  tests=[dict(env={"SHOW_BINDING": "1", "SLURM_PROCID": "2", "SLURMD_NODENAME": "node017"}, files={"/proc/self/status": "Name:\tlua\nCpus_allowed_list:\t8-11\n"}, exit=0,
              stdout="print task 2 on node017 bound to CPUs 8-11"), dict(env={}, exit=0, nstdout="print")],
  caveats=TP + ["Reports the affinity of the TaskProlog process itself, which slurmstepd has already bound like the task. Verify on your configuration with a known layout."])

P("taskepilog-clean-task-files", "Remove per-task temporary files after each task", "task-hooks", "TaskEpilog",
  """Delete temporary files a task created under a per-task name in the job's scratch directory
  when the task ends, so long multi-step jobs do not accumulate them.""",
  """
  local tmp, job, task = os.getenv("TMPDIR"), os.getenv("SLURM_JOB_ID"), os.getenv("SLURM_PROCID")
  if tmp == nil or job == nil or task == nil or not task:match("^%d+$") then return end
  if tmp:sub(1, #SCRATCH_ROOT + 1) ~= SCRATCH_ROOT .. "/" or tmp:find("..", 1, true) or tmp:find("'", 1, true) then return end
  os.execute(string.format("rm -rf -- '%s/task.%s'", tmp, task))
  """,
  cfg='SCRATCH_ROOT = "/local/scratch" -- only paths under this are ever removed',
  tests=[dict(env={"TMPDIR": "/local/scratch/4242", "SLURM_JOB_ID": "4242", "SLURM_PROCID": "3"}, exit=0, ran=["rm -rf -- '/local/scratch/4242/task.3'"]),
         dict(env={"TMPDIR": "/home/alice", "SLURM_JOB_ID": "4242", "SLURM_PROCID": "3"}, exit=0, nran=["rm -rf"])],
  caveats=["Runs as the job user, so it can only remove what the user could."] + LUA_NODE)

P("srunprolog-log-step", "Log each srun step launch on the submit host", "task-hooks", "SrunProlog",
  """Write a syslog line on the host where srun runs each time a step is launched, with job and
  step ids. Shows how a workflow actually drives the scheduler.""",
  """
  os.execute(string.format("logger -t srun-prolog 'user=%s job=%s step=%s'", (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""),
                           (os.getenv("SLURM_JOB_ID") or "?"):gsub("[^%d]", ""), (os.getenv("SLURM_STEP_ID") or "?"):gsub("[^%d]", "")))
  """,
  tests=[dict(env={"USER": "alice", "SLURM_JOB_ID": "4242", "SLURM_STEP_ID": "1"}, exit=0, ran=["logger -t srun-prolog 'user=alice job=4242 step=1'"])],
  caveats=["Runs in the user's own process, so a determined user can avoid it."])

# -------------------------------------------------------------- health checks
HC = ["HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.",
      "The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME"] + LUA_NODE

P("healthcheck-filesystems", "Health check: required filesystems are mounted", "health-checks", "HealthCheckProgram",
  """Drain the node when a required filesystem is missing from /proc/mounts or is mounted read-only
  when it should be writable.""",
  """
  local mounts = read_file("/proc/mounts") or ""
  for path, want_rw in pairs(REQUIRED) do
    local options = mounts:match("%S+ " .. path:gsub("%p", "%%%0") .. " %S+ (%S+)")
    if options == nil then
      drain("health: " .. path .. " not mounted")
      os.exit(1)
    elseif want_rw and ("," .. options .. ","):find(",ro,", 1, true) then
      drain("health: " .. path .. " is read-only")
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg='REQUIRED = { ["/home"] = true, ["/scratch"] = true, ["/apps"] = false } -- path -> must be writable',
  tests=[dict(env={"SLURMD_NODENAME": "node017"}, exit=0, files={"/proc/mounts": "a /home nfs rw,x 0 0\nb /scratch lustre rw 0 0\nc /apps nfs ro 0 0\n"}),
         dict(env={"SLURMD_NODENAME": "node017"}, exit=1, files={"/proc/mounts": "a /home nfs rw 0 0\nb /scratch lustre ro,x 0 0\nc /apps nfs ro 0 0\n"}, ran=["Reason='health: /scratch is read-only'"]),
         dict(env={"SLURMD_NODENAME": "node017"}, exit=1, files={"/proc/mounts": "a /home nfs rw 0 0\n"}, ran=["not mounted"])],
  caveats=HC)

P("healthcheck-disk-space", "Health check: local disk space and inodes", "health-checks", "HealthCheckProgram",
  """Drain the node when any listed local filesystem is above its usage threshold, by space or by
  inodes. A full /var or /tmp breaks slurmd in ways that look like job failures.""",
  """
  for path, limit in pairs(LIMITS) do
    local space = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\\"%%\\", \\"\\", $5); print $5}'", path)))
    local inodes = tonumber(sh(string.format("df -Pi %s | awk 'NR==2 {gsub(\\"%%\\", \\"\\", $5); print $5}'", path)))
    if (space and space >= limit) or (inodes and inodes >= limit) then
      drain(string.format("health: %s at %d%% space, %d%% inodes", path, space or 0, inodes or 0))
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg='LIMITS = { ["/"] = 95, ["/var"] = 90, ["/tmp"] = 95 } -- path -> percent used that drains the node',
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, popen={"df -P ": "40\n", "df -Pi ": "3\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, popen={"df -P ": "40\n", "df -Pi ": "100\n"}, ran=["100% inodes"])],
  caveats=HC)

P("healthcheck-memory-size", "Health check: installed memory matches expectation", "health-checks", "HealthCheckProgram",
  """Drain the node when MemTotal is below what the node should have. A failed DIMM usually shows up
  as a machine that boots happily with less memory.""",
  """
  local total_kb = tonumber((read_file("/proc/meminfo") or ""):match("MemTotal:%s+(%d+)"))
  if total_kb == nil then os.exit(0) end
  local total_gb = total_kb / 1024 / 1024
  if total_gb < EXPECTED_GB * TOLERANCE then
    drain(string.format("health: %d GB memory, expected %d GB (DIMM failure?)", math.floor(total_gb), EXPECTED_GB))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  EXPECTED_GB = 256
  TOLERANCE = 0.95 -- kernel reserves a little; drain below this share
  """,
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/proc/meminfo": "MemTotal:       263000000 kB\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/proc/meminfo": "MemTotal:       230000000 kB\n"}, ran=["219 GB memory, expected 256 GB"])],
  caveats=HC + ["Clusters with several node sizes need a table keyed by hostname instead of one constant."])

P("healthcheck-gpu-count", "Health check: all GPUs are visible", "health-checks", "HealthCheckProgram",
  """Drain the node when nvidia-smi sees fewer GPUs than the node has. A GPU that has fallen off the
  bus leaves Slurm handing out a device that no longer exists.""",
  """
  local seen = 0
  for _ in sh("nvidia-smi --query-gpu=index --format=csv,noheader"):gmatch("%d+") do seen = seen + 1 end
  if seen < EXPECTED_GPUS then
    drain(string.format("health: %d of %d GPUs visible", seen, EXPECTED_GPUS))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="EXPECTED_GPUS = 4",
  tests=[dict(env={"SLURMD_NODENAME": "g1"}, exit=0, popen={"nvidia-smi": "0\n1\n2\n3\n"}), dict(env={"SLURMD_NODENAME": "g1"}, exit=1, popen={"nvidia-smi": "0\n1\n2\n"}, ran=["3 of 4 GPUs visible"])],
  caveats=HC)

P("healthcheck-gpu-errors", "Health check: GPU ECC and retired pages", "health-checks", "HealthCheckProgram",
  """Drain the node when a GPU reports uncorrected ECC errors or has pages pending retirement, both
  signs that the card needs a reset or replacement before it corrupts a job.""",
  """
  local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.aggregate.total,retired_pages.pending --format=csv,noheader,nounits")
  for line in out:gmatch("[^\\n]+") do
    local index, ecc, pending = line:match("^(%d+),%s*([^,]+),%s*(%S+)")
    if index and ((tonumber(ecc) or 0) > MAX_UNCORRECTED or pending == "Yes") then
      drain(string.format("health: GPU %s uncorrected_ecc=%s retire_pending=%s", index, ecc, pending))
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg="MAX_UNCORRECTED = 0",
  tests=[dict(env={"SLURMD_NODENAME": "g1"}, exit=0, popen={"nvidia-smi": "0, 0, No\n1, [N/A], [N/A]\n"}),
         dict(env={"SLURMD_NODENAME": "g1"}, exit=1, popen={"nvidia-smi": "0, 0, No\n1, 0, Yes\n"}, ran=["GPU 1 uncorrected_ecc=0 retire_pending=Yes"])],
  caveats=HC)

P("healthcheck-ib-link", "Health check: InfiniBand port state and rate", "health-checks", "HealthCheckProgram",
  """Drain the node when its InfiniBand port is not Active or has negotiated below the expected
  rate, reading the values from sysfs so no extra tools are needed.""",
  """
  local state = (read_file(PORT .. "/state") or ""):gsub("%s+$", "")
  local rate = tonumber((read_file(PORT .. "/rate") or ""):match("^(%d+)"))
  if state == "" then
    drain("health: InfiniBand device missing (" .. PORT .. ")")
    os.exit(1)
  end
  if not state:find("ACTIVE", 1, true) or (rate ~= nil and rate < MIN_RATE_GBPS) then
    drain(string.format("health: InfiniBand state %s, rate %s Gb/s", state, tostring(rate)))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  PORT = "/sys/class/infiniband/mlx5_0/ports/1"
  MIN_RATE_GBPS = 100
  """,
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/sys/class/infiniband/mlx5_0/ports/1/state": "4: ACTIVE\n", "/sys/class/infiniband/mlx5_0/ports/1/rate": "200 Gb/sec (4X HDR)\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/sys/class/infiniband/mlx5_0/ports/1/state": "2: INIT\n"}, ran=["InfiniBand state 2: INIT"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, ran=["InfiniBand device missing"])],
  caveats=HC)

P("healthcheck-time-sync", "Health check: clock is synchronized", "health-checks", "HealthCheckProgram",
  """Drain the node when chrony reports the clock unsynchronized or off by more than a threshold.
  Munge rejects credentials from nodes whose clocks have drifted.""",
  """
  local tracking = sh("chronyc -n tracking")
  if tracking == "" then
    drain("health: chronyd not answering")
    os.exit(1)
  end
  local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds")) or 0
  if offset > MAX_OFFSET_SECONDS or tracking:find("Not synchronised", 1, true) then
    drain(string.format("health: clock offset %.3f s", offset))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MAX_OFFSET_SECONDS = 0.5",
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, popen={"chronyc": "System time     : 0.000100 seconds fast of NTP time\nLeap status     : Normal\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, popen={"chronyc": "System time     : 2.500000 seconds fast of NTP time\n"}, ran=["clock offset 2.500 s"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, ran=["chronyd not answering"])],
  caveats=HC)

P("healthcheck-idle-load", "Health check: high load on a node with no jobs", "health-checks", "HealthCheckProgram",
  """Drain a node that shows a high load average while Slurm has no job running on it. Something is
  consuming the node outside the scheduler: a stuck process, a user's ssh session, a runaway daemon.""",
  """
  local load = tonumber((read_file("/proc/loadavg") or ""):match("^%S+ (%S+)")) or 0
  if load < MAX_IDLE_LOAD then os.exit(0) end
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  if sh("squeue -h -o %A -w " .. node .. " -t running") == "" then
    drain(string.format("health: load %.1f with no jobs running", load))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MAX_IDLE_LOAD = 4.0 -- five-minute load average",
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/proc/loadavg": "9.10 8.50 7.00 3/900 1234\n"}, popen={"squeue": ""}, ran=["load 8.5 with no jobs running"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/proc/loadavg": "9.10 8.50 7.00 3/900 1234\n"}, popen={"squeue": "4242\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/proc/loadavg": "0.10 0.20 0.10 1/900 1234\n"}, nran=["squeue"])],
  caveats=HC)

P("healthcheck-swap-usage", "Health check: swap usage", "health-checks", "HealthCheckProgram",
  """Drain the node when swap usage is above a threshold. A compute node that is swapping runs
  every job on it many times slower than normal.""",
  """
  local meminfo = read_file("/proc/meminfo") or ""
  local total = tonumber(meminfo:match("SwapTotal:%s+(%d+)")) or 0
  local free = tonumber(meminfo:match("SwapFree:%s+(%d+)")) or 0
  if total > 0 and (total - free) / total > MAX_FRACTION then
    drain(string.format("health: %d%% of swap in use", math.floor(100 * (total - free) / total)))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MAX_FRACTION = 0.5",
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/proc/meminfo": "SwapTotal: 8000000 kB\nSwapFree: 1000000 kB\n"}, ran=["87% of swap in use"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/proc/meminfo": "SwapTotal: 0 kB\nSwapFree: 0 kB\n"})],
  caveats=HC)

P("healthcheck-cpu-count", "Health check: all CPUs are online", "health-checks", "HealthCheckProgram",
  """Drain the node when the number of online CPUs is lower than expected. Catches cores taken
  offline by hardware errors and nodes that booted with the wrong SMT setting.""",
  """
  local online = tonumber(sh("getconf _NPROCESSORS_ONLN"))
  if online ~= nil and online ~= EXPECTED_CPUS then
    drain(string.format("health: %d CPUs online, expected %d", online, EXPECTED_CPUS))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="EXPECTED_CPUS = 128 -- logical CPUs, as in the node's slurm.conf definition",
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, popen={"getconf": "128\n"}), dict(env={"SLURMD_NODENAME": "n1"}, exit=1, popen={"getconf": "64\n"}, ran=["64 CPUs online, expected 128"])],
  caveats=HC)

P("healthcheck-temperature", "Health check: CPU temperature", "health-checks", "HealthCheckProgram",
  """Drain the node when any thermal zone reports a temperature above a threshold, before thermal
  throttling silently halves the node's performance or the BMC powers it off.""",
  """
  local hottest = 0
  for zone = 0, MAX_ZONES - 1 do
    local raw = tonumber(read_file(string.format("/sys/class/thermal/thermal_zone%d/temp", zone)) or "")
    if raw and raw / 1000 > hottest then hottest = raw / 1000 end
  end
  if hottest > MAX_CELSIUS then
    drain(string.format("health: temperature %d C", math.floor(hottest)))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  MAX_CELSIUS = 90
  MAX_ZONES = 16 -- thermal zones to scan
  """,
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/sys/class/thermal/thermal_zone0/temp": "45000\n", "/sys/class/thermal/thermal_zone1/temp": "97000\n"}, ran=["temperature 97 C"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/sys/class/thermal/thermal_zone0/temp": "45000\n"})],
  caveats=HC)

P("healthcheck-services", "Health check: required system services are running", "health-checks", "HealthCheckProgram",
  """Drain the node when a service jobs depend on is not active: munge, the identity daemon, the
  parallel filesystem client or anything else you list.""",
  """
  for _, unit in ipairs(SERVICES) do
    if not run("systemctl is-active --quiet " .. unit) then
      drain("health: service " .. unit .. " is not active")
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg='SERVICES = { "munge", "sssd", "chronyd" }',
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, ran=["systemctl is-active --quiet munge"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, exec={"is-active --quiet sssd": 3}, ran=["service sssd is not active"])],
  caveats=HC)

P("healthcheck-edac-errors", "Health check: uncorrectable memory errors", "health-checks", "HealthCheckProgram",
  """Drain the node when the kernel's EDAC counters show uncorrectable memory errors, or correctable
  errors above a threshold that usually precedes a DIMM failure.""",
  """
  local ue, ce = 0, 0
  for controller = 0, MAX_CONTROLLERS - 1 do
    ue = ue + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ue_count", controller)) or "") or 0)
    ce = ce + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ce_count", controller)) or "") or 0)
  end
  if ue > 0 or ce > MAX_CORRECTABLE then
    drain(string.format("health: memory errors uncorrectable=%d correctable=%d", ue, ce))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  MAX_CORRECTABLE = 1000 -- since boot
  MAX_CONTROLLERS = 8
  """,
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/sys/devices/system/edac/mc/mc0/ue_count": "1\n", "/sys/devices/system/edac/mc/mc0/ce_count": "4\n"}, ran=["uncorrectable=1 correctable=4"]),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/sys/devices/system/edac/mc/mc0/ue_count": "0\n", "/sys/devices/system/edac/mc/mc0/ce_count": "12\n"}), dict(env={"SLURMD_NODENAME": "n1"}, exit=0)],
  caveats=HC)

P("healthcheck-kernel-version", "Health check: node runs the expected kernel", "health-checks", "HealthCheckProgram",
  """Drain nodes that are not running the expected kernel release, for example after a rolling
  update where a few nodes missed their reboot.""",
  """
  local running = (read_file("/proc/sys/kernel/osrelease") or ""):gsub("%s+$", "")
  if running ~= "" and not running:match(EXPECTED_PATTERN) then
    drain("health: kernel " .. running .. " is not the expected release")
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg='EXPECTED_PATTERN = "^5%.14%.0%-570%." -- Lua pattern for the kernel release',
  tests=[dict(env={"SLURMD_NODENAME": "n1"}, exit=0, files={"/proc/sys/kernel/osrelease": "5.14.0-570.12.1.el9_6.x86_64\n"}),
         dict(env={"SLURMD_NODENAME": "n1"}, exit=1, files={"/proc/sys/kernel/osrelease": "5.14.0-503.11.1.el9_5.x86_64\n"}, ran=["kernel 5.14.0-503.11.1.el9_5.x86_64 is not the expected release"])],
  caveats=HC)

# ------------------------------------------------------------------ power, boot
PW = ["Runs on the controller as SlurmUser. The BMC credentials it needs should come from a root-owned file or a restricted sudo rule, never from the script itself.",
      "Needs a Lua interpreter on the controller host."]

P("resumeprogram-ipmi-power-on", "ResumeProgram: power nodes on with IPMI", "power-boot", "ResumeProgram",
  """Expand the hostlist Slurm passes in and power each node on through its BMC. The basic
  ResumeProgram for on-premises power saving.""",
  """
  local hostlist = arg[1]
  if hostlist == nil or hostlist:find("[^%w%[%]%-,_%.]") then os.exit(1) end
  local failed = 0
  for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\\n]+") do
    if not run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s on", node, BMC_SUFFIX)) then
      failed = failed + 1
      run(string.format("logger -t resume 'power on failed for %s'", node))
    end
  end
  os.exit(failed == 0 and 0 or 1)
  """,
  cfg='BMC_SUFFIX = "-bmc" -- BMC hostname is the node name plus this',
  tests=[dict(arg=["node[001-002]"], exit=0, popen={"scontrol show hostnames": "node001\nnode002\n"}, ran=["bmc-power node001-bmc on", "bmc-power node002-bmc on"]),
         dict(arg=["node001"], exit=1, popen={"scontrol show hostnames": "node001\n"}, exec={"bmc-power": 1}, ran=["power on failed for node001"]),
         dict(arg=["node001; reboot"], exit=1, nran=["scontrol"])],
  caveats=PW + ["/usr/local/sbin/bmc-power stands for your own wrapper around ipmitool or Redfish that holds the credentials."])

P("suspendprogram-ipmi-power-off", "SuspendProgram: power idle nodes off with IPMI", "power-boot", "SuspendProgram",
  """Power down the nodes Slurm hands over for suspension, skipping any that are on a keep-alive
  list or still have someone logged in.""",
  """
  local hostlist = arg[1]
  if hostlist == nil or hostlist:find("[^%w%[%]%-,_%.]") then os.exit(1) end
  local keep = {}
  local fh = io.open(KEEP_FILE, "r")
  if fh ~= nil then
    for line in fh:lines() do keep[(line:gsub("%s", ""))] = true end
    fh:close()
  end
  for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\\n]+") do
    if keep[node] then
      run(string.format("logger -t suspend 'skipping %s (keep-alive list)'", node))
    else
      run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s soft", node, BMC_SUFFIX))
    end
  end
  os.exit(0)
  """,
  cfg="""
  BMC_SUFFIX = "-bmc"
  KEEP_FILE = "/etc/slurm/never_suspend" -- one node name per line
  """,
  tests=[dict(arg=["node[001-002]"], exit=0, popen={"scontrol show hostnames": "node001\nnode002\n"}, files={"/etc/slurm/never_suspend": "node002\n"},
              ran=["bmc-power node001-bmc soft", "skipping node002"], nran=["bmc-power node002-bmc"])],
  caveats=PW)

P("rebootprogram-safe-reboot", "RebootProgram: reboot a node cleanly", "power-boot", "RebootProgram",
  """Reboot a node on scontrol reboot after syncing disks and logging who asked. Refuses to reboot
  while user processes are still present, leaving the node for an operator to look at.""",
  """
  local strays = 0
  for line in sh("ps -eo uid="):gmatch("%d+") do
    if tonumber(line) >= MIN_USER_UID then strays = strays + 1 end
  end
  if strays > 0 then
    log("reboot refused: %d user processes still running", strays)
    os.exit(1)
  end
  log("rebooting on request from slurmctld")
  run("sync")
  run("systemctl reboot")
  os.exit(0)
  """,
  cfg="MIN_USER_UID = 1000",
  tests=[dict(env={}, exit=0, popen={"ps -eo uid=": "0\n0\n81\n"}, ran=["sync", "systemctl reboot"]),
         dict(env={}, exit=1, popen={"ps -eo uid=": "0\n1000\n"}, ran=["reboot refused: 1 user processes"], nran=["systemctl reboot"])],
  caveats=LUA_NODE)

P("node-features-helper-smt", "node_features/helpers script: switch SMT on or off", "power-boot", "NodeFeaturesHelper",
  """A helper for the node_features/helpers plugin that reports whether SMT is active and switches
  it when a job asks for the other setting with --constraint=smt_on or smt_off.""",
  """
  local control = "/sys/devices/system/cpu/smt/control"
  local wanted = arg[1]
  if wanted == nil then
    local state = (read_file(control) or ""):gsub("%s+$", "")
    print(state == "on" and "smt_on" or "smt_off")
    os.exit(0)
  end
  local value = ({ smt_on = "on", smt_off = "off" })[wanted]
  if value == nil then os.exit(1) end
  local fh = io.open(control, "w")
  if fh == nil then os.exit(1) end
  fh:write(value, "\\n")
  fh:close()
  os.exit(0)
  """,
  tests=[dict(arg=[], files={"/sys/devices/system/cpu/smt/control": "on\n"}, exit=0, stdout="smt_on"),
         dict(arg=["smt_off"], exit=0, wrote={"/sys/devices/system/cpu/smt/control": "off"}), dict(arg=["turbo"], exit=1)],
  caveats=["helpers.conf decides whether a feature change also reboots the node. SMT can be switched at run time, so no reboot is needed for this one.",
           "slurmd must be restarted or reconfigured after the CPU count changes, or the node will be marked invalid."] + LUA_NODE)

P("unkillablestepprogram-collect-evidence", "UnkillableStepProgram: capture why a step would not die", "power-boot", "UnkillableStepProgram",
  """When slurmd gives up killing a step, save the process table and stack state of the stuck
  processes to a file before the node is drained. Otherwise the evidence is gone at reboot.""",
  """
  local job = env("SLURM_JOB_ID", "unknown")
  if not safe_id(job) then job = "unknown" end
  local path = string.format("%s/unkillable-%s-%d.txt", DIRECTORY, job, os.time())
  run("mkdir -p " .. DIRECTORY)
  run(string.format("(date; ps -eo pid,ppid,stat,wchan:32,etime,user,args; echo; dmesg | tail -n 100) > %s 2>&1", path))
  log("unkillable step for job %s; evidence in %s", job, path)
  os.exit(0)
  """,
  cfg='DIRECTORY = "/var/log/slurm/unkillable"',
  tests=[dict(env={"SLURM_JOB_ID": "4242"}, exit=0, ran=["ps -eo pid,ppid,stat,wchan:32,etime,user,args", "/var/log/slurm/unkillable/unkillable-4242-1798819200.txt"])],
  caveats=LUA_NODE)

# -------------------------------------------------------------- notifications
MP = ["slurmctld runs MailProg as SlurmUser once per notification, with the arguments of /bin/mail: -s <subject> <recipient>.",
      "Needs a Lua interpreter on the controller host."]
SUBJ = "Slurm Job_id=4242 Name=relax Failed, Run time 00:10:00, FAILED, ExitCode 1"

P("mailprog-log-only", "MailProg: log notifications instead of mailing", "notifications", "MailProg",
  """A MailProg replacement that appends each notification to a log file and sends nothing. For
  clusters with no mail relay, it keeps --mail-type harmless and leaves a record.""",
  """
  local subject, recipient = arg[2] or "", arg[3] or ""
  local fh = io.open(LOG_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s to=%s %s\\n", os.date("%Y-%m-%dT%H:%M:%S"), recipient, subject))
    fh:close()
  end
  os.exit(0)
  """,
  cfg='LOG_FILE = "/var/log/slurm/job_mail.log"',
  tests=[dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, wrote={"/var/log/slurm/job_mail.log": "to=alice@example.org Slurm Job_id=4242 Name=relax Failed"})],
  caveats=MP)

P("mailprog-webhook", "MailProg: send job notifications to a chat webhook", "notifications", "MailProg",
  """Post each job notification to a chat webhook instead of email, naming the recipient in the
  message. The request is backgrounded with a timeout.""",
  """
  local subject, recipient = arg[2] or "", arg[3] or ""
  local text = (recipient .. ": " .. subject):gsub("[^%w%s%.,:=@_%-]", "")
  os.execute(string.format("curl -m 5 -s -X POST -H 'Content-Type: application/json' -d '{\\"text\\":\\"%s\\"}' '%s' >/dev/null 2>&1 &", text, WEBHOOK_URL))
  os.exit(0)
  """,
  cfg='WEBHOOK_URL = "https://chat.example.org/hooks/REPLACE_ME"',
  tests=[dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, ran=['{"text":"alice@example.org: Slurm Job_id=4242 Name=relax Failed, Run time 00:10:00, FAILED, ExitCode 1"}'])],
  caveats=MP + ["The webhook URL is a secret; restrict read access to the script."])

P("mailprog-rate-limit", "MailProg: rate-limit mail per recipient", "notifications", "MailProg",
  """Forward notifications to the real mailer but cap how many each recipient gets per hour,
  counting in small state files. Protects the mail relay from array-job floods.""",
  """
  local subject, recipient = arg[2] or "", arg[3] or ""
  if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") then os.exit(0) end
  local state = string.format("%s/%s.%s", STATE_DIR, recipient, os.date("%Y%m%d%H"))
  local count = tonumber(read_file(state) or "") or 0
  local fh = io.open(state, "w")
  if fh ~= nil then
    fh:write(string.format("%d\\n", count + 1))
    fh:close()
  end
  if count >= MAX_PER_HOUR then os.exit(0) end
  if count == MAX_PER_HOUR - 1 then subject = subject .. " (further job mail this hour is suppressed)" end
  os.execute(string.format("%s -s '%s' '%s' </dev/null", MAILER, subject:gsub("'", ""), recipient))
  os.exit(0)
  """,
  cfg="""
  MAILER = "/bin/mail"
  STATE_DIR = "/var/spool/slurm/mail_state" -- must exist and be writable by SlurmUser
  MAX_PER_HOUR = 20
  """,
  tests=[dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, ran=["/bin/mail -s 'Slurm Job_id=4242"], wrote={"/var/spool/slurm/mail_state/alice@example.org.2027010116": "1"}),
         dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, files={"/var/spool/slurm/mail_state/alice@example.org.2027010116": "20\n"}, nran=["/bin/mail"]),
         dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, files={"/var/spool/slurm/mail_state/alice@example.org.2027010116": "19\n"}, ran=["further job mail this hour is suppressed"]),
         dict(arg=["-s", SUBJ, "a'; rm -rf /"], exit=0, nran=["/bin/mail"])],
  caveats=MP + ["Old state files accumulate. Clean the directory from cron, for example with tmpwatch."])

P("mailprog-with-seff", "MailProg: add a job efficiency summary to end-of-job mail", "notifications", "MailProg",
  """Send end-of-job notifications with the output of seff in the body, so users see CPU and memory
  efficiency without having to look it up.""",
  """
  local subject, recipient = arg[2] or "", arg[3] or ""
  local job = subject:match("Job_id=(%d+)")
  if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") then os.exit(0) end
  local body = ""
  if job ~= nil and (subject:find("Ended", 1, true) or subject:find("Failed", 1, true)) then
    body = sh(SEFF .. " " .. job)
  end
  local mail = io.popen(string.format("%s -s '%s' '%s'", MAILER, subject:gsub("'", ""), recipient), "w")
  if mail ~= nil then
    mail:write(body, "\\n")
    mail:close()
  end
  os.exit(0)
  """,
  cfg="""
  MAILER = "/bin/mail"
  SEFF = "/usr/bin/seff" -- from the Slurm contribs package
  """,
  tests=[dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, popen={"seff 4242": "CPU Efficiency: 12%\n"}, ran=["/usr/bin/seff 4242", "/bin/mail -s 'Slurm Job_id=4242"]),
         dict(arg=["-s", "Slurm Job_id=4242 Name=relax Began, Queued time 00:00:05", "alice@example.org"], exit=0, nran=["seff"], ran=["/bin/mail"])],
  caveats=MP + ["seff queries accounting. Right at job end the numbers can still be incomplete."])

P("mailprog-domain-filter", "MailProg: deliver only to approved mail domains", "notifications", "MailProg",
  """Pass notifications to the real mailer only when the recipient is in an approved domain, and
  log the rest. The last line of defense against the scheduler relaying mail outside.""",
  """
  local subject, recipient = arg[2] or "", arg[3] or ""
  local domain = recipient:match("@([%w%.%-]+)$")
  if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") or (domain ~= nil and not DOMAINS[domain:lower()]) then
    os.execute(string.format("logger -t mailprog 'dropped job mail to %s'", recipient:gsub("[^%w@%._%-]", "")))
    os.exit(0)
  end
  if domain == nil then recipient = recipient .. "@" .. DEFAULT_DOMAIN end
  os.execute(string.format("%s -s '%s' '%s' </dev/null", MAILER, subject:gsub("'", ""), recipient))
  os.exit(0)
  """,
  cfg="""
  MAILER = "/bin/mail"
  DOMAINS = { ["example.org"] = true }
  DEFAULT_DOMAIN = "example.org" -- added to bare user names
  """,
  tests=[dict(arg=["-s", SUBJ, "alice@example.org"], exit=0, ran=["/bin/mail -s"]), dict(arg=["-s", SUBJ, "alice"], exit=0, ran=["'alice@example.org'"]),
         dict(arg=["-s", SUBJ, "x@evil.test"], exit=0, ran=["dropped job mail to x@evil.test"], nran=["/bin/mail"])],
  caveats=MP)

P("strigger-node-down-notify", "strigger program: alert when nodes go down", "notifications", "strigger",
  """A trigger program that records nodes going down, with the reason Slurm holds for each, and
  sends one summary message. Register it once with strigger --down --flags=perm.""",
  """
  local nodes = arg[1] or ""
  if nodes == "" or nodes:find("[^%w%[%]%-,_%.]") then os.exit(0) end
  local lines = {}
  for line in sh("sinfo -h -N -n " .. nodes .. " -o '%N %T %E'"):gmatch("[^\\n]+") do lines[#lines + 1] = line end
  local fh = io.open(LOG_FILE, "a")
  if fh ~= nil then
    for _, line in ipairs(lines) do fh:write(os.date("%Y-%m-%dT%H:%M:%S "), "DOWN ", line, "\\n") end
    fh:close()
  end
  local mail = io.popen(string.format("/bin/mail -s 'Slurm: nodes down: %s' %s", nodes, ADMIN_ADDRESS), "w")
  if mail ~= nil then
    mail:write(table.concat(lines, "\\n"), "\\n")
    mail:close()
  end
  os.exit(0)
  """,
  cfg="""
  ADMIN_ADDRESS = "hpc-ops@example.org"
  LOG_FILE = "/var/log/slurm/node_down.log"
  """,
  tests=[dict(arg=["node[017-018]"], exit=0, popen={"sinfo -h -N -n node[017-018]": "node017 down* Not responding\nnode018 down* Not responding\n"},
              wrote={"/var/log/slurm/node_down.log": "DOWN node017 down* Not responding"}, ran=["/bin/mail -s 'Slurm: nodes down: node[017-018]' hpc-ops@example.org"]),
         dict(arg=["node1; id"], exit=0, nran=["sinfo"])],
  caveats=["Register as SlurmUser: strigger --set --node --down --flags=perm --program=/path/to/this/script",
           "Needs a Lua interpreter on the controller host."])

P("strigger-ctld-failover-notify", "strigger program: alert on controller failover", "notifications", "strigger",
  """A trigger program that sends an alert when the backup controller takes over, or the primary
  resumes. Failovers are quiet by design, and people should still hear about them.""",
  """
  local what = arg[1] or "controller event"
  local host = sh("hostname -s")
  local text = string.format("Slurm controller event on %s at %s: %s", host, os.date("%Y-%m-%d %H:%M:%S"), what:gsub("[^%w%s_%-]", ""))
  os.execute(string.format("logger -p daemon.crit -t slurm-trigger '%s'", text))
  local mail = io.popen(string.format("/bin/mail -s '%s' %s", text, ADMIN_ADDRESS), "w")
  if mail ~= nil then
    mail:write(sh("scontrol ping"), "\\n")
    mail:close()
  end
  os.exit(0)
  """,
  cfg='ADMIN_ADDRESS = "hpc-ops@example.org"',
  tests=[dict(arg=["backup_assumed_control"], exit=0, popen={"hostname -s": "ctl2\n", "scontrol ping": "Slurmctld(primary) at ctl1 is DOWN\n"},
              ran=["Slurm controller event on ctl2 at 2027-01-01 16:00:00: backup_assumed_control", "scontrol ping"])],
  caveats=["Register one trigger per event and pass a label as the argument, for example: strigger --set --backup_slurmctld_assumed_control --flags=perm --program='/path/script backup_assumed_control'",
           "Needs a Lua interpreter on both controller hosts."])

# ------------------------------------------------------------------ admin tools
AT = ["Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing."]

P("queue-summary-by-user", "Summarize the queue by user", "admin-tools", "cron",
  """Print running and pending job counts and CPUs for each user, busiest first. The one-screen
  answer to who is using the cluster right now.""",
  """
  local users = {}
  for line in sh("squeue -h -o '%u %t %C'"):gmatch("[^\\n]+") do
    local user, state, cpus = line:match("^(%S+) (%S+) (%d+)")
    if user then
      local u = users[user] or { name = user, run = 0, pend = 0, run_cpus = 0, pend_cpus = 0 }
      users[user] = u
      if state == "R" then u.run = u.run + 1; u.run_cpus = u.run_cpus + tonumber(cpus)
      elseif state == "PD" then u.pend = u.pend + 1; u.pend_cpus = u.pend_cpus + tonumber(cpus) end
    end
  end
  local rows = {}
  for _, u in pairs(users) do rows[#rows + 1] = u end
  table.sort(rows, function(a, b) if a.run_cpus ~= b.run_cpus then return a.run_cpus > b.run_cpus end return a.name < b.name end)
  print(string.format("%-14s %8s %10s %8s %10s", "USER", "RUNNING", "RUN_CPUS", "PENDING", "PEND_CPUS"))
  for _, u in ipairs(rows) do
    print(string.format("%-14s %8d %10d %8d %10d", u.name, u.run, u.run_cpus, u.pend, u.pend_cpus))
  end
  """,
  tests=[dict(popen={"squeue -h": "alice R 64\nalice PD 128\nbob R 8\nalice R 64\n"}, exit=0, stdout="alice                 2        128        1        128")],
  caveats=AT)

P("pending-reasons-summary", "Count pending jobs by reason", "admin-tools", "cron",
  """Tabulate the reasons jobs are pending, most common first. Shows in seconds whether the queue is
  waiting on priority, resources, limits or something misconfigured.""",
  """
  local counts, total = {}, 0
  for reason in sh("squeue -h -t PD -o '%r'"):gmatch("[^\\n]+") do
    counts[reason] = (counts[reason] or 0) + 1
    total = total + 1
  end
  local rows = {}
  for reason, n in pairs(counts) do rows[#rows + 1] = { reason = reason, n = n } end
  table.sort(rows, function(a, b) if a.n ~= b.n then return a.n > b.n end return a.reason < b.reason end)
  for _, row in ipairs(rows) do
    print(string.format("%7d  %5.1f%%  %s", row.n, 100 * row.n / total, row.reason))
  end
  if total == 0 then print("No pending jobs.") end
  """,
  tests=[dict(popen={"squeue -h": "Priority\nPriority\nResources\nQOSMaxCpuPerUserLimit\nPriority\n"}, exit=0, stdout="      3   60.0%  Priority"),
         dict(popen={"squeue -h": ""}, exit=0, stdout="No pending jobs.")],
  caveats=AT)

P("drained-nodes-report", "List drained and down nodes with reason and age", "admin-tools", "cron",
  """Print every drained or down node with its reason, who set it and how many days ago, oldest
  first. Nodes that have been out for weeks tend to be forgotten.""",
  """
  local now, rows = os.time(), {}
  for line in sh("sinfo -h -R -N -o '%N|%T|%H|%u|%E'"):gmatch("[^\\n]+") do
    local node, state, stamp, who, reason = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
    local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
    if node and y then
      local since = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
      rows[#rows + 1] = { node = node, state = state, days = math.floor((now - since) / 86400), who = who, reason = reason }
    end
  end
  table.sort(rows, function(a, b) if a.days ~= b.days then return a.days > b.days end return a.node < b.node end)
  for _, r in ipairs(rows) do
    local flag = r.days >= STALE_DAYS and " !" or ""
    print(string.format("%-12s %-10s %4d d  %-10s %s%s", r.node, r.state, r.days, r.who, r.reason, flag))
  end
  """,
  cfg="STALE_DAYS = 14 -- nodes out longer than this are flagged with !",
  tests=[dict(popen={"sinfo -h -R": "node017|drained|2026-12-01T09:00:00|root|bad DIMM\nnode020|down*|2026-12-31T16:00:00|slurm|Not responding\n"}, exit=0,
              stdout="node017      drained      31 d  root       bad DIMM !")],
  caveats=AT)

P("long-pending-jobs", "Find jobs that have been pending for a long time", "admin-tools", "cron",
  """List jobs that have waited longer than a threshold, with their reason. Old pending jobs are
  usually asking for something that can never be satisfied and nobody has told the user.""",
  """
  local now, found = os.time(), 0
  for line in sh("squeue -h -t PD -o '%i|%u|%V|%r|%P'"):gmatch("[^\\n]+") do
    local id, user, stamp, reason, part = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
    local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
    if y then
      local days = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })) / 86400
      if days >= MIN_DAYS then
        print(string.format("%-12s %-12s %-10s %5.1f days  %s", id, user, part, days, reason))
        found = found + 1
      end
    end
  end
  if found == 0 then print(string.format("No jobs pending longer than %d days.", MIN_DAYS)) end
  """,
  cfg="MIN_DAYS = 7",
  tests=[dict(popen={"squeue -h": "900|alice|2026-12-20T16:00:00|PartitionTimeLimit|batch\n901|bob|2027-01-01T10:00:00|Priority|gpu\n"}, exit=0,
              stdout="900          alice        batch       12.0 days  PartitionTimeLimit", nstdout="901"),
         dict(popen={"squeue -h": ""}, exit=0, stdout="No jobs pending longer than 7 days.")],
  caveats=AT)

P("partition-utilization", "Show CPU utilization per partition", "admin-tools", "cron",
  """Print allocated, idle and unavailable CPUs for each partition with a percentage and a small
  bar. A quick capacity view for a terminal or a message-of-the-day.""",
  """
  print(string.format("%-12s %8s %8s %8s %6s", "PARTITION", "ALLOC", "IDLE", "OTHER", "USED"))
  for line in sh("sinfo -h -o '%R %C'"):gmatch("[^\\n]+") do
    local part, alloc, idle, other, total = line:match("^(%S+) (%d+)/(%d+)/(%d+)/(%d+)")
    if part and tonumber(total) > 0 then
      local used = tonumber(alloc) / tonumber(total)
      print(string.format("%-12s %8s %8s %8s %5.0f%% %s", part, alloc, idle, other, used * 100, string.rep("#", math.floor(used * BAR_WIDTH + 0.5))))
    end
  end
  """,
  cfg="BAR_WIDTH = 20",
  tests=[dict(popen={"sinfo -h": "batch 3072/1024/0/4096\ngpu 100/900/24/1024\n"}, exit=0, stdout="batch            3072     1024        0    75% ###############")],
  caveats=AT)

P("idle-gpu-report", "Report GPU nodes that are idle", "admin-tools", "cron",
  """List nodes that have GPUs and are currently idle, with their GPU type and count. Useful for
  pointing waiting users at free hardware, or for spotting GPUs nobody can reach.""",
  """
  local found = 0
  for line in sh("sinfo -h -N -t idle -o '%N|%G|%P'"):gmatch("[^\\n]+") do
    local node, gres, part = line:match("^([^|]*)|([^|]*)|(.*)$")
    local gpus = gres and gres:match("gpu:[^,]*")
    if gpus and not seen[node] then
      seen[node] = true
      print(string.format("%-12s %-20s %s", node, gpus:gsub("%(.*$", ""), part))
      found = found + 1
    end
  end
  print(string.format("%d idle GPU node(s)", found))
  """,
  pre="local seen = {}",
  tests=[dict(popen={"sinfo -h -N -t idle": "g01|gpu:a100:4(S:0-1)|gpu\ng01|gpu:a100:4(S:0-1)|long\nn05|(null)|batch\n"}, exit=0, stdout="g01          gpu:a100:4           gpu\n1 idle GPU node(s)")],
  caveats=AT + ["Counts whole idle nodes only. A node with some GPUs in use shows as mixed and is not listed."])

P("user-time-limit-accuracy", "Report how well users estimate walltime", "admin-tools", "cron",
  """For each user, compare elapsed time with requested time over recently completed jobs and print
  the average percentage used. Shows who would benefit most from tighter time limits.""",
  """
  local users = {}
  local cmd = string.format("sacct -a -X -n -P -S now-%ddays -s CD -o User,ElapsedRaw,TimelimitRaw", DAYS)
  for line in sh(cmd):gmatch("[^\\n]+") do
    local user, elapsed, limit = line:match("^([^|]+)|(%d+)|(%d+)$")
    if user and tonumber(limit) > 0 then
      local u = users[user] or { name = user, jobs = 0, elapsed = 0, limit = 0 }
      users[user] = u
      u.jobs, u.elapsed, u.limit = u.jobs + 1, u.elapsed + tonumber(elapsed), u.limit + tonumber(limit) * 60
    end
  end
  local rows = {}
  for _, u in pairs(users) do if u.jobs >= MIN_JOBS then rows[#rows + 1] = u end end
  table.sort(rows, function(a, b) return a.elapsed / a.limit < b.elapsed / b.limit end)
  print(string.format("%-14s %6s %12s", "USER", "JOBS", "TIME_USED"))
  for _, u in ipairs(rows) do print(string.format("%-14s %6d %11.0f%%", u.name, u.jobs, 100 * u.elapsed / u.limit)) end
  """,
  cfg="""
  DAYS = 7
  MIN_JOBS = 2 -- ignore users with fewer completed jobs
  """,
  tests=[dict(popen={"sacct -a -X": "alice|360|60\nalice|360|60\nbob|3000|60\nbob|3300|60\ncarol|10|60\n"}, exit=0, stdout="alice               2          10%\nbob                 2          88%", nstdout="carol")],
  caveats=AT + ["Needs accounting (slurmdbd) and permission to see other users' jobs."])

P("completing-jobs-report", "Find jobs stuck in the completing state", "admin-tools", "cron",
  """List jobs that have been in CG (completing) state longer than a few minutes, with their nodes.
  A stuck epilog or an unreachable node is nearly always behind them.""",
  """
  local now, found = os.time(), 0
  for line in sh("squeue -h -t CG -o '%i|%u|%e|%N'"):gmatch("[^\\n]+") do
    local id, user, stamp, nodes = line:match("^([^|]*)|([^|]*)|([^|]*)|(.*)$")
    local y, mo, d, h, mi, s = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+):(%d+)")
    if y then
      local minutes = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi), sec = tonumber(s) })) / 60
      if minutes >= MIN_MINUTES then
        print(string.format("job %s (%s) completing for %d min on %s", id, user, math.floor(minutes), nodes))
        found = found + 1
      end
    end
  end
  os.exit(found > 0 and 1 or 0)
  """,
  cfg="MIN_MINUTES = 10",
  tests=[dict(popen={"squeue -h -t CG": "77|alice|2027-01-01T15:00:00|node017\n78|bob|2027-01-01T15:58:00|node018\n"}, exit=1, stdout="job 77 (alice) completing for 60 min on node017", nstdout="job 78"),
         dict(popen={"squeue -h -t CG": ""}, exit=0)],
  caveats=AT + ["Exits 1 when it finds something, so it can be used directly as a monitoring check."])

P("expand-hostlist", "Expand a Slurm hostlist expression in pure Lua", "admin-tools", "cron",
  """Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one name per line without
  calling scontrol. A small building block for other Lua tools.""",
  """
  local function expand(expr)
    local names = {}
    local depth, start = 0, 1
    local parts = {}
    for i = 1, #expr do
      local c = expr:sub(i, i)
      if c == "[" then depth = depth + 1 elseif c == "]" then depth = depth - 1
      elseif c == "," and depth == 0 then parts[#parts + 1] = expr:sub(start, i - 1); start = i + 1 end
    end
    parts[#parts + 1] = expr:sub(start)
    for _, part in ipairs(parts) do
      local prefix, ranges, suffix = part:match("^([^%[]*)%[([^%]]+)%](.*)$")
      if not prefix then
        if part ~= "" then names[#names + 1] = part end
      else
        for range in ranges:gmatch("[^,]+") do
          local lo, hi = range:match("^(%d+)%-(%d+)$")
          if not lo then lo, hi = range, range end
          for n = tonumber(lo), tonumber(hi) do
            names[#names + 1] = prefix .. string.format("%0" .. #lo .. "d", n) .. suffix
          end
        end
      end
    end
    return names
  end

  if arg[1] == nil then
    io.stderr:write("usage: expand-hostlist 'node[001-003,007],gpu[1-2]'\\n")
    os.exit(2)
  end
  for _, name in ipairs(expand(arg[1])) do print(name) end
  """,
  tests=[dict(arg=["node[001-003,007],gpu[1-2],login"], exit=0, stdout="node001\nnode002\nnode003\nnode007\ngpu1\ngpu2\nlogin\n"),
         dict(arg=["n[08-10]-ib"], exit=0, stdout="n08-ib\nn09-ib\nn10-ib\n"), dict(arg=[], exit=2, stderr="usage")],
  caveats=["Handles one bracket group per name. Multi-dimensional expressions such as r[1-2]n[1-4] are not expanded."])

P("sbatch-script-lint", "Lint a batch script before submitting it", "admin-tools", "cron",
  """Check a batch script for the mistakes that waste the most queue time: Windows line endings, a
  missing shebang, directives after the first command, no time limit and mistyped #SBATCH lines.""",
  """
  local path = arg[1]
  local fh = path and io.open(path, "r")
  if fh == nil then
    io.stderr:write("usage: sbatch-script-lint <script>\\n")
    os.exit(2)
  end
  local problems, n, seen_command, has_time = {}, 0, false, false
  local function problem(line_no, text) problems[#problems + 1] = string.format("line %d: %s", line_no, text) end
  for line in fh:lines() do
    n = n + 1
    if line:find("\\r", 1, true) then problem(n, "Windows line ending (run dos2unix)") end
    if n == 1 and not line:match("^#!") then problem(n, "first line should be an interpreter line such as #!/bin/bash") end
    if line:match("^#SBATCH") then
      if seen_command then problem(n, "#SBATCH after the first command is ignored") end
      if line:match("%-%-time") or line:match("%s%-t%s") or line:match("%s%-t%d") then has_time = true end
      if line:match("^#SBATCH%-") then problem(n, "missing space after #SBATCH") end
      if line:match("=%s") then problem(n, "space after '=' breaks the option") end
    elseif line:match("^#%s+SBATCH") or line:match("^#sbatch") then
      problem(n, "not read as a directive; must start with exactly #SBATCH")
    elseif line:match("%S") and not line:match("^%s*#") then
      seen_command = true
    end
  end
  fh:close()
  if not has_time then problems[#problems + 1] = "no --time directive; the job will get the partition default" end
  for _, p in ipairs(problems) do print(p) end
  if #problems == 0 then print("No problems found.") end
  os.exit(#problems > 0 and 1 or 0)
  """,
  tests=[dict(arg=["job.sh"], files={"job.sh": "#!/bin/bash\n#SBATCH --time=10\n#SBATCH -n 4\nsrun ./a\n"}, exit=0, stdout="No problems found."),
         dict(arg=["job.sh"], files={"job.sh": "#!/bin/bash\r\nmodule load x\n#SBATCH --mem= 4G\n# SBATCH -n 2\n"}, exit=1,
              stdout="line 1: Windows line ending (run dos2unix)\nline 3: #SBATCH after the first command is ignored\nline 3: space after '=' breaks the option\nline 4: not read as a directive"),
         dict(arg=[], exit=2, stderr="usage")],
  caveats=["A helper for users; it needs only Lua, not Slurm."])

P("slurm-conf-lint", "Check slurm.conf for common omissions", "admin-tools", "cron",
  """Read slurm.conf and report settings that are commonly forgotten or left at risky defaults, such
  as missing health checks, no task plugin or unlimited job arrays.""",
  """
  local path = arg[1] or "/etc/slurm/slurm.conf"
  local fh = io.open(path, "r")
  if fh == nil then
    io.stderr:write("cannot read " .. path .. "\\n")
    os.exit(2)
  end
  local conf = {}
  for line in fh:lines() do
    local key, value = line:match("^%s*([%a_]+)%s*=%s*([^#]-)%s*$")
    if key then conf[key:lower()] = value end
  end
  fh:close()
  local findings = {}
  local function check(ok, text) if not ok then findings[#findings + 1] = text end end
  check(conf.healthcheckprogram ~= nil, "HealthCheckProgram is not set: bad nodes keep accepting jobs")
  check((conf.taskplugin or ""):find("cgroup", 1, true) ~= nil, "TaskPlugin has no task/cgroup: jobs are not confined to their cores")
  check((conf.proctracktype or ""):find("cgroup", 1, true) ~= nil, "ProctrackType is not proctrack/cgroup: stray processes can escape job cleanup")
  check(conf.jobacctgathertype ~= nil and conf.jobacctgathertype ~= "jobacct_gather/none", "JobAcctGatherType is none: no per-job usage data")
  check(conf.returntoservice ~= nil, "ReturnToService is not set: nodes stay down after every reboot until resumed by hand")
  check((conf.selecttypeparameters or ""):find("Memory", 1, true) ~= nil, "SelectTypeParameters does not track Memory: memory is not a scheduled resource")
  check(conf.accountingstorageenforce ~= nil, "AccountingStorageEnforce is not set: limits and associations are not enforced")
  check(conf.epilog ~= nil, "No Epilog: nothing cleans up after jobs")
  check(tonumber(conf.maxarraysize or "1001") <= 100001, "MaxArraySize is very large: one user can create enormous arrays")
  for _, text in ipairs(findings) do print("WARN  " .. text) end
  print(string.format("%d finding(s) in %s", #findings, path))
  os.exit(#findings > 0 and 1 or 0)
  """,
  tests=[dict(arg=["/etc/slurm/slurm.conf"], files={"/etc/slurm/slurm.conf": "ClusterName=hpc1\nTaskPlugin=task/affinity,task/cgroup\nProctrackType=proctrack/cgroup\nSelectTypeParameters=CR_Core_Memory\nReturnToService=2\n"},
              exit=1, stdout="WARN  HealthCheckProgram is not set", nstdout="TaskPlugin has no"),
         dict(arg=["/nope"], exit=2, stderr="cannot read /nope")],
  caveats=["The checks are opinions that fit most clusters, not rules. Included files are not followed."])

P("reservation-calendar", "Print upcoming reservations as a calendar", "admin-tools", "cron",
  """List reservations starting in the next days in time order with their nodes and duration. Easy
  to drop into a login message so users see maintenance coming.""",
  """
  local now, rows = os.time(), {}
  for line in sh("scontrol show reservation -o"):gmatch("[^\\n]+") do
    local name = line:match("ReservationName=(%S+)")
    local y, mo, d, h, mi = line:match("StartTime=(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
    if name and y then
      local start = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
      if start >= now and start <= now + DAYS_AHEAD * 86400 then
        rows[#rows + 1] = { start = start, name = name, duration = line:match("Duration=(%S+)") or "?", nodes = line:match(" Nodes=(%S+)") or "?" }
      end
    end
  end
  table.sort(rows, function(a, b) return a.start < b.start end)
  for _, r in ipairs(rows) do
    print(string.format("%s  %-20s %-12s %s", os.date("%a %Y-%m-%d %H:%M", r.start), r.name, r.duration, r.nodes))
  end
  if #rows == 0 then print(string.format("No reservations start in the next %d days.", DAYS_AHEAD)) end
  """,
  cfg="DAYS_AHEAD = 14",
  tests=[dict(popen={"scontrol show reservation": "ReservationName=maint-jan StartTime=2027-01-05T08:00:00 EndTime=2027-01-05T18:00:00 Duration=10:00:00 Nodes=node[001-064] NodeCnt=64\nReservationName=old StartTime=2026-12-01T08:00:00 EndTime=2026-12-01T18:00:00 Duration=10:00:00 Nodes=node001\n"},
              exit=0, stdout="Tue 2027-01-05 08:00  maint-jan            10:00:00     node[001-064]", nstdout="old"),
         dict(popen={}, exit=0, stdout="No reservations start in the next 14 days.")],
  caveats=AT)
