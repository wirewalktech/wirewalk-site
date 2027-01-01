E = {"SLURM_JOB_ID": "4242", "SLURM_JOB_USER": "alice", "SLURM_JOB_UID": "1000", "SLURM_JOB_GID": "1000", "SLURMD_NODENAME": "node017"}


def env(**kw):
    d = dict(E)
    d.update(kw)
    return d


PRO = ["A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.",
       "Needs a Lua interpreter (5.1 or later) installed on every compute node."]
EPI = ["An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.",
       "Needs a Lua interpreter (5.1 or later) installed on every compute node."]

P("prolog-create-job-scratch", "Create a per-job scratch directory in the Prolog", "prolog", "Prolog",
  """Create a private scratch directory for the job on the node's local disk, owned by the job
  user, before the job starts. Pair it with a TaskProlog that points TMPDIR at it.""",
  """
  local job, uid, gid = env("SLURM_JOB_ID"), env("SLURM_JOB_UID"), env("SLURM_JOB_GID", "")
  if not (safe_id(job) and safe_id(uid)) then
    log("missing or malformed SLURM_JOB_ID/SLURM_JOB_UID")
    os.exit(1)
  end
  local dir = SCRATCH_ROOT .. "/" .. job
  local owner = uid
  if safe_id(gid) then owner = uid .. ":" .. gid end
  if not (run("mkdir -p -m 0700 " .. dir) and run("chown " .. owner .. " " .. dir)) then
    log("could not create %s", dir)
    drain("prolog: cannot create job scratch in " .. SCRATCH_ROOT)
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg='SCRATCH_ROOT = "/local/scratch" -- node-local filesystem',
  tests=[dict(env=env(), exit=0, ran=["mkdir -p -m 0700 /local/scratch/4242", "chown 1000:1000 /local/scratch/4242"]),
         dict(env=env(), exit=1, exec={"mkdir": 1}, ran=["scontrol update NodeName=node017 State=DRAIN"]),
         dict(env=env(SLURM_JOB_ID="1; rm -rf /"), exit=1, nran=["mkdir"])],
  caveats=PRO)

P("prolog-check-gpu-health", "Check GPU health before each job", "prolog", "Prolog",
  """Query nvidia-smi before a GPU job starts and drain the node if a GPU has fallen off the bus or
  reports uncorrected ECC errors, so the job is requeued elsewhere instead of failing.""",
  """
  if env("SLURM_JOB_GPUS") == nil and env("CUDA_VISIBLE_DEVICES") == nil then os.exit(0) end
  local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.volatile.total --format=csv,noheader,nounits")
  if out == "" then
    drain("prolog: nvidia-smi returned nothing (driver or GPU failure)")
    os.exit(1)
  end
  for line in out:gmatch("[^\\n]+") do
    local index, errors = line:match("^(%d+),%s*(%S+)")
    if index == nil or line:lower():find("lost", 1, true) or line:lower():find("error", 1, true) then
      drain("prolog: GPU fault: " .. line)
      os.exit(1)
    end
    if tonumber(errors) and tonumber(errors) > MAX_UNCORRECTED then
      drain(string.format("prolog: GPU %s has %s uncorrected ECC errors", index, errors))
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg="MAX_UNCORRECTED = 0 -- uncorrected ECC errors tolerated since driver load",
  tests=[dict(env=env(SLURM_JOB_GPUS="0,1"), exit=0, popen={"nvidia-smi": "0, 0\n1, 0\n"}),
         dict(env=env(SLURM_JOB_GPUS="0,1"), exit=1, popen={"nvidia-smi": "0, 0\n1, 3\n"}, ran=["Reason='prolog: GPU 1 has 3 uncorrected ECC errors'"]),
         dict(env=env(SLURM_JOB_GPUS="0"), exit=1, popen={"nvidia-smi": ""}, ran=["State=DRAIN"]),
         dict(env=env(), exit=0, nran=["nvidia-smi"])],
  caveats=PRO + ["GPUs without ECC report [N/A], which the script treats as healthy."])

P("prolog-check-mounts", "Verify required filesystems before each job", "prolog", "Prolog",
  """Check that the shared filesystems a job needs are mounted on the node before it starts. A node
  that lost its scratch mount otherwise fails every job sent to it within seconds.""",
  """
  local mounts = read_file("/proc/mounts") or ""
  for _, path in ipairs(REQUIRED) do
    if not mounts:find(" " .. path .. " ", 1, true) then
      log("%s is not mounted", path)
      drain("prolog: " .. path .. " not mounted")
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg='REQUIRED = { "/home", "/scratch", "/apps" } -- mount points every job needs',
  tests=[dict(env=env(), exit=0, files={"/proc/mounts": "nfs:/home /home nfs rw 0 0\nlustre /scratch lustre rw 0 0\nnfs:/apps /apps nfs ro 0 0\n"}),
         dict(env=env(), exit=1, files={"/proc/mounts": "nfs:/home /home nfs rw 0 0\nnfs:/apps /apps nfs ro 0 0\n"}, ran=["Reason='prolog: /scratch not mounted'"])],
  caveats=PRO)

P("prolog-drop-caches", "Drop the page cache before each job", "prolog", "Prolog",
  """Flush the page cache, dentries and inodes before a job starts on a whole-node allocation, so
  timings do not depend on what the previous job left in memory.""",
  """
  if env("SLURM_JOB_EXCLUSIVE") == nil and ONLY_EXCLUSIVE then os.exit(0) end
  run("sync")
  local fh = io.open("/proc/sys/vm/drop_caches", "w")
  if fh ~= nil then
    fh:write("3\\n")
    fh:close()
  end
  os.exit(0)
  """,
  cfg="ONLY_EXCLUSIVE = true -- skip nodes that other jobs are sharing",
  tests=[dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=0, ran=["sync"], wrote={"/proc/sys/vm/drop_caches": "3"}),
         dict(env=env(), exit=0, nran=["sync"])],
  caveats=PRO + ["Dropping caches on a shared node slows the jobs already running there, which is why the default only acts on exclusive jobs."])

P("prolog-check-free-memory", "Check available memory before each job", "prolog", "Prolog",
  """Compare MemAvailable with a floor before starting a job. Catches nodes where a leaked tmpfs or
  runaway daemon has eaten the memory Slurm believes is free.""",
  """
  local meminfo = read_file("/proc/meminfo") or ""
  local total = tonumber(meminfo:match("MemTotal:%s+(%d+)")) or 0
  local avail = tonumber(meminfo:match("MemAvailable:%s+(%d+)")) or 0
  if env("SLURM_JOB_EXCLUSIVE") ~= nil and total > 0 and avail / total < MIN_FRACTION then
    log("only %d%% of memory available before exclusive job", math.floor(100 * avail / total))
    drain(string.format("prolog: %d%% memory available on idle node", math.floor(100 * avail / total)))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MIN_FRACTION = 0.8 -- an idle node should have at least this share of memory available",
  tests=[dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=0, files={"/proc/meminfo": "MemTotal: 1000000 kB\nMemAvailable: 950000 kB\n"}),
         dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=1, files={"/proc/meminfo": "MemTotal: 1000000 kB\nMemAvailable: 300000 kB\n"}, ran=["30% memory available"]),
         dict(env=env(), exit=0, files={"/proc/meminfo": "MemTotal: 1000000 kB\nMemAvailable: 300000 kB\n"})],
  caveats=PRO)

P("prolog-check-foreign-processes", "Refuse to start on nodes with stray user processes", "prolog", "Prolog",
  """Before an exclusive job starts, look for processes owned by ordinary users other than the job
  owner. Leftovers from a crashed job would steal cores and distort results.""",
  """
  if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
  local owner = env("SLURM_JOB_UID", "")
  local strays = {}
  for line in sh("ps -eo uid=,pid=,comm="):gmatch("[^\\n]+") do
    local uid, pid, comm = line:match("^%s*(%d+)%s+(%d+)%s+(%S+)")
    if uid and tonumber(uid) >= MIN_USER_UID and uid ~= owner then
      strays[#strays + 1] = pid .. ":" .. comm
    end
  end
  if #strays > 0 then
    log("stray processes before job %s: %s", env("SLURM_JOB_ID", "?"), table.concat(strays, " "))
    drain("prolog: stray user processes (" .. #strays .. ")")
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MIN_USER_UID = 1000 -- uids below this are system accounts",
  tests=[dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=0, popen={"ps -eo": "    0     1 systemd\n 1000  2000 python\n"}),
         dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=1, popen={"ps -eo": "    0     1 systemd\n 1003  2000 vasp_std\n"}, ran=["stray user processes (1)"]),
         dict(env=env(), exit=0, nran=["ps -eo"])],
  caveats=PRO)

P("prolog-set-cpu-governor", "Set the CPU governor to performance for each job", "prolog", "Prolog",
  """Switch the CPU frequency governor to performance when a job starts on a node, for clusters
  that let idle nodes drop to powersave. The matching Epilog switches it back.""",
  """
  if not run("cpupower frequency-set -g " .. GOVERNOR .. " >/dev/null") then
    log("cpupower failed to set governor %s", GOVERNOR)
  end
  os.exit(0)
  """,
  cfg='GOVERNOR = "performance"',
  tests=[dict(env=env(), exit=0, ran=["cpupower frequency-set -g performance"]), dict(env=env(), exit=0, exec={"cpupower": 1}, ran=["logger -t"])],
  caveats=["A failure here is logged and ignored on purpose; a missing cpupower binary should not drain the node."] + PRO[1:])

P("prolog-gpu-exclusive-process-mode", "Put a job's GPUs in exclusive-process mode", "prolog", "Prolog",
  """Set the compute mode of the GPUs allocated to the job to EXCLUSIVE_PROCESS, so a second process
  cannot silently share a GPU and halve everyone's throughput.""",
  """
  local gpus = env("SLURM_JOB_GPUS")
  if gpus == nil then os.exit(0) end
  for index in gpus:gmatch("%d+") do
    if not run(string.format("nvidia-smi -i %s -c EXCLUSIVE_PROCESS >/dev/null", index)) then
      log("could not set compute mode on GPU %s", index)
    end
  end
  os.exit(0)
  """,
  tests=[dict(env=env(SLURM_JOB_GPUS="0,3"), exit=0, ran=["nvidia-smi -i 0 -c EXCLUSIVE_PROCESS", "nvidia-smi -i 3 -c EXCLUSIVE_PROCESS"]),
         dict(env=env(), exit=0, nran=["nvidia-smi"])],
  caveats=["Breaks workflows that deliberately run several processes per GPU without MPS. Reset the mode in the Epilog."] + PRO[1:])

P("prolog-log-job-start", "Log job starts on the compute node", "prolog", "Prolog",
  """Write a syslog line on the node when a job starts there, with user, job id and allocated GPUs.
  Lines up node-side events such as OOM kills and hardware errors with the job that was running.""",
  """
  log("job_start job=%s user=%s uid=%s gpus=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"),
      env("SLURM_JOB_UID", "?"), env("SLURM_JOB_GPUS", "none"), env("SLURMD_NODENAME", "?"))
  os.exit(0)
  """,
  tests=[dict(env=env(SLURM_JOB_GPUS="0"), exit=0, ran=["logger -t prolog-log-job-start -- 'job_start job=4242 user=alice uid=1000 gpus=0 node=node017'"])],
  caveats=PRO[1:])

P("prolog-check-local-disk", "Check local disk space before each job", "prolog", "Prolog",
  """Make sure the node's local scratch filesystem has free space before a job starts, and drain
  the node if it is nearly full.""",
  """
  local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\\"%%\\", \\"\\", $5); print $5}'", PATH)))
  if used == nil then
    log("cannot read disk usage of %s", PATH)
    os.exit(0)
  end
  if used >= MAX_USED_PERCENT then
    drain(string.format("prolog: %s is %d%% full", PATH, used))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  PATH = "/local/scratch"
  MAX_USED_PERCENT = 90
  """,
  tests=[dict(env=env(), exit=0, popen={"df -P /local/scratch": "41\n"}), dict(env=env(), exit=1, popen={"df -P /local/scratch": "97\n"}, ran=["/local/scratch is 97% full"]),
         dict(env=env(), exit=0, popen={})],
  caveats=PRO)

P("prolog-check-time-sync", "Check clock synchronization before each job", "prolog", "Prolog",
  """Verify with chronyc that the node's clock is synchronized before running a job. Clock skew
  breaks munge authentication, make-based builds and distributed training checkpoints.""",
  """
  local tracking = sh("chronyc -n tracking")
  local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds"))
  local leap = tracking:match("Leap status%s*:%s*([^\\n]+)") or ""
  if offset == nil then os.exit(0) end
  if offset > MAX_OFFSET_SECONDS or leap:find("Not synchronised", 1, true) then
    drain(string.format("prolog: clock offset %.3f s, leap status %s", offset, leap))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="MAX_OFFSET_SECONDS = 1.0",
  tests=[dict(env=env(), exit=0, popen={"chronyc": "System time     : 0.000012345 seconds fast of NTP time\nLeap status     : Normal\n"}),
         dict(env=env(), exit=1, popen={"chronyc": "System time     : 4.200000000 seconds slow of NTP time\nLeap status     : Normal\n"}, ran=["clock offset 4.200 s"]),
         dict(env=env(), exit=0)],
  caveats=PRO + ["Nodes without chrony are skipped rather than drained."])

P("prolog-check-ib-link", "Check the InfiniBand link before each job", "prolog", "Prolog",
  """Confirm the node's InfiniBand port is Active and at the expected rate before a job starts. A
  port that renegotiated to a lower speed makes every MPI job on the node mysteriously slow.""",
  """
  local state = (read_file(PORT .. "/state") or ""):gsub("%s+$", "")
  local rate = tonumber((read_file(PORT .. "/rate") or ""):match("^(%d+)"))
  if state == "" then os.exit(0) end
  if not state:find("ACTIVE", 1, true) then
    drain("prolog: InfiniBand port state " .. state)
    os.exit(1)
  end
  if rate ~= nil and rate < MIN_RATE_GBPS then
    drain(string.format("prolog: InfiniBand link at %d Gb/s, expected %d", rate, MIN_RATE_GBPS))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg="""
  PORT = "/sys/class/infiniband/mlx5_0/ports/1"
  MIN_RATE_GBPS = 100
  """,
  tests=[dict(env=env(), exit=0, files={"/sys/class/infiniband/mlx5_0/ports/1/state": "4: ACTIVE\n", "/sys/class/infiniband/mlx5_0/ports/1/rate": "100 Gb/sec (4X EDR)\n"}),
         dict(env=env(), exit=1, files={"/sys/class/infiniband/mlx5_0/ports/1/state": "4: ACTIVE\n", "/sys/class/infiniband/mlx5_0/ports/1/rate": "40 Gb/sec (4X QDR)\n"}, ran=["link at 40 Gb/s, expected 100"]),
         dict(env=env(), exit=1, files={"/sys/class/infiniband/mlx5_0/ports/1/state": "1: DOWN\n"}, ran=["port state 1: DOWN"]), dict(env=env(), exit=0)],
  caveats=PRO)

# --------------------------------------------------------------------- epilog
P("epilog-remove-job-scratch", "Remove the per-job scratch directory in the Epilog", "epilog", "Epilog",
  """Delete the job's private directory on node-local scratch when the job ends. The counterpart of
  the Prolog that creates it.""",
  """
  local job = env("SLURM_JOB_ID")
  if not safe_id(job) then os.exit(0) end
  run(string.format("rm -rf --one-file-system %s/%s", SCRATCH_ROOT, job))
  os.exit(0)
  """,
  cfg='SCRATCH_ROOT = "/local/scratch"',
  tests=[dict(env=env(), exit=0, ran=["rm -rf --one-file-system /local/scratch/4242"]), dict(env=env(SLURM_JOB_ID="../.."), exit=0, nran=["rm -rf"]),
         dict(env={}, exit=0, nran=["rm -rf"])],
  caveats=EPI)

P("epilog-kill-user-processes", "Kill leftover processes when a user's last job ends", "epilog", "Epilog",
  """When a job ends, kill any processes the user still has on the node, but only if they have no
  other job running there. Cleans up daemons and orphans that escaped the job's cgroup.""",
  """
  local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  if not (safe_id(user) and safe_id(uid)) or tonumber(uid) == nil or tonumber(uid) < MIN_USER_UID then os.exit(0) end
  for other in sh(string.format("squeue -h -o %%A -u %s -w %s -t running", user, node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  run("pkill -KILL -u " .. uid)
  os.exit(0)
  """,
  cfg="MIN_USER_UID = 1000 -- never touch system accounts",
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n"}, ran=["pkill -KILL -u 1000"]),
         dict(env=env(), exit=0, popen={"squeue -h": "4242\n4300\n"}, nran=["pkill"]),
         dict(env=env(SLURM_JOB_UID="0", SLURM_JOB_USER="root"), exit=0, nran=["pkill"])],
  caveats=EPI + ["Calls squeue from every node at job end. On large clusters prefer pam_slurm_adopt and cgroups, which remove the need."])

P("epilog-clean-tmp", "Remove a user's files from /tmp after their last job", "epilog", "Epilog",
  """Delete files owned by the job user from /tmp and /var/tmp once they have no other job on the
  node. Keeps shared temporary directories from filling up over weeks.""",
  """
  local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  if not (safe_id(user) and safe_id(uid)) or (tonumber(uid) or 0) < MIN_USER_UID then os.exit(0) end
  for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  for _, dir in ipairs(DIRECTORIES) do
    run(string.format("find %s -xdev -mindepth 1 -user %s -delete", dir, uid))
  end
  os.exit(0)
  """,
  cfg="""
  DIRECTORIES = { "/tmp", "/var/tmp" }
  MIN_USER_UID = 1000
  """,
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n"}, ran=["find /tmp -xdev -mindepth 1 -user 1000 -delete", "find /var/tmp -xdev"]),
         dict(env=env(), exit=0, popen={"squeue -h": "4242\n5000\n"}, nran=["find"])],
  caveats=EPI)

P("epilog-clean-dev-shm", "Clear a user's /dev/shm files after their last job", "epilog", "Epilog",
  """Remove the user's files from /dev/shm when their last job on the node ends. Files left there
  occupy RAM until reboot and quietly reduce what later jobs can use.""",
  """
  local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  if not (safe_id(user) and safe_id(uid)) or (tonumber(uid) or 0) < MIN_USER_UID then os.exit(0) end
  for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  run(string.format("find /dev/shm -xdev -mindepth 1 -user %s -delete", uid))
  os.exit(0)
  """,
  cfg="MIN_USER_UID = 1000",
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n"}, ran=["find /dev/shm -xdev -mindepth 1 -user 1000 -delete"]),
         dict(env=env(SLURM_JOB_UID="48"), exit=0, nran=["find"])],
  caveats=EPI)

P("epilog-clean-sysv-ipc", "Remove leftover SysV IPC objects after a job", "epilog", "Epilog",
  """Delete System V shared memory segments and semaphores still owned by the user after their last
  job on the node. Old MPI and commercial codes leak them and eventually exhaust kernel limits.""",
  """
  local user, job = env("SLURM_JOB_USER"), env("SLURM_JOB_ID", "")
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  if not safe_id(user) or user == "root" then os.exit(0) end
  for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  for kind, flag in pairs({ ["-m"] = "-m", ["-s"] = "-s" }) do
    for line in sh("ipcs " .. kind):gmatch("[^\\n]+") do
      local id, owner = line:match("^%S+%s+(%d+)%s+(%S+)")
      if id and owner == user then run(string.format("ipcrm %s %s", flag, id)) end
    end
  end
  os.exit(0)
  """,
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n", "ipcs -m": "key shmid owner perms bytes\n0x0 98304 alice 600 4096 0\n0x0 98305 bob 600 4096 0\n", "ipcs -s": ""},
              ran=["ipcrm -m 98304"], nran=["ipcrm -m 98305"]),
         dict(env=env(), exit=0, popen={"squeue -h": "4242\n7\n"}, nran=["ipcrm"])],
  caveats=EPI)

P("epilog-drop-caches", "Drop the page cache after each exclusive job", "epilog", "Epilog",
  """Flush the page cache after a whole-node job ends, so the next job starts with memory and NUMA
  balance in a known state.""",
  """
  if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
  run("sync")
  local fh = io.open("/proc/sys/vm/drop_caches", "w")
  if fh ~= nil then
    fh:write("3\\n")
    fh:close()
  end
  os.exit(0)
  """,
  tests=[dict(env=env(SLURM_JOB_EXCLUSIVE="1"), exit=0, wrote={"/proc/sys/vm/drop_caches": "3"}), dict(env=env(), exit=0, nran=["sync"])],
  caveats=EPI)

P("epilog-gpu-leftover-check", "Find GPU processes left behind after a job", "epilog", "Epilog",
  """After a GPU job ends, check that nothing is still running on its GPUs. Leftover processes are
  killed; if they will not die the node is drained before the next job inherits a busy GPU.""",
  """
  local gpus = env("SLURM_JOB_GPUS")
  if gpus == nil then os.exit(0) end
  local query = "nvidia-smi --query-compute-apps=pid --format=csv,noheader -i " .. gpus
  local pids = sh(query)
  if pids == "" then os.exit(0) end
  for pid in pids:gmatch("%d+") do run("kill -KILL " .. pid) end
  run("sleep 2")
  if sh(query):match("%d+") then
    drain("epilog: GPU processes survived job " .. env("SLURM_JOB_ID", "?"))
    os.exit(1)
  end
  os.exit(0)
  """,
  tests=[dict(env=env(SLURM_JOB_GPUS="0,1"), exit=0, popen={"nvidia-smi": ""}, nran=["kill"]),
         dict(env=env(SLURM_JOB_GPUS="0"), exit=1, popen={"nvidia-smi": "31337\n"}, ran=["kill -KILL 31337", "GPU processes survived job 4242"]),
         dict(env=env(), exit=0, nran=["nvidia-smi"])],
  caveats=EPI + ["On shared GPU nodes another job may legitimately be using a different GPU; the query is limited to this job's indexes for that reason."])

P("epilog-log-oom-kills", "Record kernel OOM kills that happened during a job", "epilog", "Epilog",
  """Scan the kernel log for out-of-memory kills since the job started and write them to syslog
  with the job id, so support can tell a user exactly which process was killed.""",
  """
  local started = tonumber(env("SLURM_JOB_START_TIME", "")) or (os.time() - 86400)
  local out = sh(string.format("journalctl -k --since @%d --no-pager -g 'Out of memory|oom-kill'", started))
  local count = 0
  for line in out:gmatch("[^\\n]+") do
    if line:find("Out of memory", 1, true) then
      count = count + 1
      if count <= MAX_LINES then log("job=%s %s", env("SLURM_JOB_ID", "?"), line:gsub("[%c']", " ")) end
    end
  end
  os.exit(0)
  """,
  cfg="MAX_LINES = 5",
  tests=[dict(env=env(SLURM_JOB_START_TIME="1798815600"), exit=0, popen={"journalctl -k --since @1798815600": "Jan 01 kernel: Out of memory: Killed process 991 (python) total-vm:9kB\n"},
              ran=["job=4242 Jan 01 kernel: Out of memory: Killed process 991 (python)"]),
         dict(env=env(), exit=0, popen={}, nran=["logger"])],
  caveats=EPI[1:])

P("epilog-log-job-end", "Log job ends on the compute node", "epilog", "Epilog",
  """Write a syslog line on the node when a job ends there. Together with the matching Prolog it
  brackets the job in the node's own log.""",
  """
  log("job_end job=%s user=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURMD_NODENAME", "?"))
  os.exit(0)
  """,
  tests=[dict(env=env(), exit=0, ran=["logger -t epilog-log-job-end -- 'job_end job=4242 user=alice node=node017'"])],
  caveats=EPI[1:])

P("epilog-reset-gpu-settings", "Reset GPU compute mode and power limits after a job", "epilog", "Epilog",
  """Return the job's GPUs to default compute mode and clear any application clock settings when
  the job ends, undoing what a Prolog or the user changed.""",
  """
  local gpus = env("SLURM_JOB_GPUS")
  if gpus == nil then os.exit(0) end
  for index in gpus:gmatch("%d+") do
    run(string.format("nvidia-smi -i %s -c DEFAULT >/dev/null", index))
    run(string.format("nvidia-smi -i %s -rac >/dev/null", index))
  end
  os.exit(0)
  """,
  tests=[dict(env=env(SLURM_JOB_GPUS="2"), exit=0, ran=["nvidia-smi -i 2 -c DEFAULT", "nvidia-smi -i 2 -rac"]), dict(env=env(), exit=0, nran=["nvidia-smi"])],
  caveats=EPI[1:])

P("epilog-unmount-fuse", "Unmount FUSE filesystems a job left behind", "epilog", "Epilog",
  """Lazily unmount FUSE mounts owned by the job user, such as sshfs or container overlays, when
  their last job on the node ends. Stale FUSE mounts hang anything that walks the directory tree.""",
  """
  local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  if not (safe_id(user) and safe_id(uid)) then os.exit(0) end
  for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  for line in (read_file("/proc/mounts") or ""):gmatch("[^\\n]+") do
    local target, fstype, options = line:match("^%S+%s+(%S+)%s+(%S+)%s+(%S+)")
    if fstype and fstype:match("^fuse") and options:find("user_id=" .. uid .. ",", 1, true) and not target:find("'", 1, true) then
      run("umount -l '" .. target .. "'")
    end
  end
  os.exit(0)
  """,
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n"},
              files={"/proc/mounts": "alice@h:/d /tmp/mnt fuse.sshfs rw,nosuid,user_id=1000,group_id=1000 0 0\nx /run/user/0/gvfs fuse.gvfsd rw,user_id=0,group_id=0 0 0\n"},
              ran=["umount -l '/tmp/mnt'"], nran=["gvfs"])],
  caveats=EPI)

P("epilog-drain-on-full-disk", "Drain the node if local disk is full after a job", "epilog", "Epilog",
  """Check local scratch after each job and drain the node when it is nearly full, so the next job
  is not started on a node that cannot write temporary files.""",
  """
  local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\\"%%\\", \\"\\", $5); print $5}'", PATH)))
  if used ~= nil and used >= MAX_USED_PERCENT then
    drain(string.format("epilog: %s is %d%% full after job %s", PATH, used, env("SLURM_JOB_ID", "?")))
  end
  os.exit(0)
  """,
  cfg="""
  PATH = "/tmp"
  MAX_USED_PERCENT = 95
  """,
  tests=[dict(env=env(), exit=0, popen={"df -P /tmp": "99\n"}, ran=["/tmp is 99% full after job 4242"]), dict(env=env(), exit=0, popen={"df -P /tmp": "12\n"}, nran=["scontrol"])],
  caveats=["Exits 0 after draining: the drain reason says what is wrong, and a second automatic drain from a failed Epilog would overwrite it."] + EPI[1:])

P("epilog-restore-cpu-governor", "Return the CPU governor to powersave after a job", "epilog", "Epilog",
  """Switch the CPU governor back to an energy-saving setting when the last job leaves the node.
  The counterpart of a Prolog that sets performance.""",
  """
  local node = env("SLURMD_NODENAME") or sh("hostname -s")
  local job = env("SLURM_JOB_ID", "")
  for other in sh(string.format("squeue -h -o %%A -w %s -t running", node)):gmatch("%d+") do
    if other ~= job then os.exit(0) end
  end
  run("cpupower frequency-set -g " .. IDLE_GOVERNOR .. " >/dev/null")
  os.exit(0)
  """,
  cfg='IDLE_GOVERNOR = "powersave"',
  tests=[dict(env=env(), exit=0, popen={"squeue -h": "4242\n"}, ran=["cpupower frequency-set -g powersave"]), dict(env=env(), exit=0, popen={"squeue -h": "4242\n4243\n"}, nran=["cpupower"])],
  caveats=EPI[1:])

# --------------------------------------------------------- controller hooks
CE = {"SLURM_JOB_ID": "4242", "SLURM_JOB_USER": "alice", "SLURM_JOB_UID": "1000", "SLURM_JOB_ACCOUNT": "physics",
      "SLURM_JOB_PARTITION": "batch", "SLURM_JOB_NODELIST": "node[001-002]", "SLURM_JOB_NAME": "relax", "SLURM_JOB_WORK_DIR": "/scratch/alice/r1"}


def cenv(**kw):
    d = dict(CE)
    d.update(kw)
    return d


CTL = ["Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.",
       "Needs a Lua interpreter on the controller host."]

P("prologslurmctld-log-start", "Log every job start from the controller", "controller-hooks", "PrologSlurmctld",
  """Append a line to a controller-side log each time a job is about to start, with its nodes,
  partition and account. One file to tail for a live view of what the cluster is launching.""",
  """
  local fh = io.open(LOG_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s START job=%s user=%s account=%s partition=%s nodes=%s name=%s\\n", os.date("%Y-%m-%dT%H:%M:%S"),
                           env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURM_JOB_ACCOUNT", "?"),
                           env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_NODELIST", "?"), env("SLURM_JOB_NAME", "?")))
    fh:close()
  end
  os.exit(0)
  """,
  cfg='LOG_FILE = "/var/log/slurm/job_starts.log"',
  tests=[dict(env=cenv(), exit=0, wrote={"/var/log/slurm/job_starts.log": "START job=4242 user=alice account=physics partition=batch nodes=node[001-002] name=relax"})],
  caveats=["A PrologSlurmctld that exits non-zero requeues the job in held state. This script always exits 0."] + CTL)

P("prologslurmctld-create-shared-scratch", "Create a per-job directory on shared scratch", "controller-hooks", "PrologSlurmctld",
  """Create a job directory on the shared scratch filesystem from the controller before the job
  starts, so a multi-node job sees the same path on every node from its first line.""",
  """
  local job, user = env("SLURM_JOB_ID"), env("SLURM_JOB_USER")
  if not (safe_id(job) and safe_id(user)) then os.exit(0) end
  local dir = string.format("%s/%s/%s", ROOT, user, job)
  if not run("mkdir -p -m 0700 " .. dir) then
    run(string.format("logger -t prologslurmctld 'cannot create %s'", dir))
    os.exit(1)
  end
  os.exit(0)
  """,
  cfg='ROOT = "/scratch/jobs" -- per-user directories here must already exist and belong to the users',
  tests=[dict(env=cenv(), exit=0, ran=["mkdir -p -m 0700 /scratch/jobs/alice/4242"]), dict(env=cenv(), exit=1, exec={"mkdir": 1}),
         dict(env=cenv(SLURM_JOB_USER="a b"), exit=0, nran=["mkdir"])],
  caveats=["Exits non-zero when the directory cannot be made, which requeues the job held. That is the safe outcome when scratch is down.",
           "SlurmUser creates the directory. Use a setgid parent or default ACLs so the job owner can write to it."] + CTL)

P("prologslurmctld-check-license-server", "Check the license server before starting licensed jobs", "controller-hooks", "PrologSlurmctld",
  """For jobs that hold a Slurm license, confirm the real license server answers before the job
  starts. If it does not, the job is requeued and held instead of crashing at launch.""",
  """
  local licenses = env("SLURM_JOB_LICENSES", "")
  for name, check in pairs(CHECKS) do
    if licenses:find(name, 1, true) and not run(check .. " >/dev/null 2>&1") then
      run(string.format("logger -t prologslurmctld 'license server check failed for %s, job %s requeued'", name, env("SLURM_JOB_ID", "?")))
      os.exit(1)
    end
  end
  os.exit(0)
  """,
  cfg="""
  CHECKS = {                                   -- license name -> command that exits 0 when the server is healthy
    matlab = "/apps/flexlm/lmstat -c 27000@lic1 -a",
  }
  """,
  tests=[dict(env=cenv(SLURM_JOB_LICENSES="matlab:1"), exit=0, ran=["lmstat -c 27000@lic1"]),
         dict(env=cenv(SLURM_JOB_LICENSES="matlab:1"), exit=1, exec={"lmstat": 1}, ran=["license server check failed for matlab, job 4242 requeued"]),
         dict(env=cenv(), exit=0, nran=["lmstat"])],
  caveats=CTL)

P("epilogslurmctld-log-end", "Log every job end from the controller", "controller-hooks", "EpilogSlurmctld",
  """Append a line per finished job to a controller-side log with its exit code. Completes the pair
  with the start log for a simple timeline of the cluster.""",
  """
  local fh = io.open(LOG_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s END job=%s user=%s partition=%s exit=%s nodes=%s\\n", os.date("%Y-%m-%dT%H:%M:%S"), env("SLURM_JOB_ID", "?"),
                           env("SLURM_JOB_USER", "?"), env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_EXIT_CODE2", "?"), env("SLURM_JOB_NODELIST", "?")))
    fh:close()
  end
  os.exit(0)
  """,
  cfg='LOG_FILE = "/var/log/slurm/job_ends.log"',
  tests=[dict(env=cenv(SLURM_JOB_EXIT_CODE2="1:0"), exit=0, wrote={"/var/log/slurm/job_ends.log": "END job=4242 user=alice partition=batch exit=1:0 nodes=node[001-002]"})],
  caveats=CTL)

P("epilogslurmctld-remove-shared-scratch", "Remove the per-job shared scratch directory", "controller-hooks", "EpilogSlurmctld",
  """Delete the job's directory on shared scratch from the controller once the job has ended. Runs
  once per job no matter how many nodes it used.""",
  """
  local job, user = env("SLURM_JOB_ID"), env("SLURM_JOB_USER")
  if not (safe_id(job) and safe_id(user)) then os.exit(0) end
  run(string.format("rm -rf --one-file-system %s/%s/%s &", ROOT, user, job))
  os.exit(0)
  """,
  cfg='ROOT = "/scratch/jobs"',
  tests=[dict(env=cenv(), exit=0, ran=["rm -rf --one-file-system /scratch/jobs/alice/4242 &"]), dict(env=cenv(SLURM_JOB_ID=".."), exit=0, nran=["rm -rf"])],
  caveats=["The removal runs in the background so a large directory does not hold up the controller."] + CTL)

P("epilogslurmctld-notify-webhook", "Post failed jobs to a chat webhook", "controller-hooks", "EpilogSlurmctld",
  """Send a short message to a chat webhook when a job in a watched partition ends with a non-zero
  exit code. The request runs in the background with a timeout so the controller never waits.""",
  """
  local code = env("SLURM_JOB_EXIT_CODE2", "0:0")
  if code == "0:0" or not WATCHED[env("SLURM_JOB_PARTITION", "")] then os.exit(0) end
  local text = string.format("Job %s (%s, user %s) failed with exit code %s on %s", env("SLURM_JOB_ID", "?"),
                             env("SLURM_JOB_NAME", "?"), env("SLURM_JOB_USER", "?"), code, env("SLURM_JOB_NODELIST", "?"))
  text = text:gsub("[^%w%s%.,:%(%)%[%]%-_]", "")
  run(string.format("curl -m 5 -s -X POST -H 'Content-Type: application/json' -d '{\\"text\\":\\"%s\\"}' '%s' >/dev/null 2>&1 &", text, WEBHOOK_URL))
  os.exit(0)
  """,
  cfg="""
  WEBHOOK_URL = "https://chat.example.org/hooks/REPLACE_ME"
  WATCHED = { gpu = true, long = true } -- partitions worth an alert
  """,
  tests=[dict(env=cenv(SLURM_JOB_EXIT_CODE2="1:0", SLURM_JOB_PARTITION="gpu"), exit=0, ran=['{"text":"Job 4242 (relax, user alice) failed with exit code 1:0 on node[001-002]"}']),
         dict(env=cenv(SLURM_JOB_EXIT_CODE2="0:0", SLURM_JOB_PARTITION="gpu"), exit=0, nran=["curl"]), dict(env=cenv(SLURM_JOB_EXIT_CODE2="1:0"), exit=0, nran=["curl"])],
  caveats=["The webhook URL is a secret. Keep the script readable only by SlurmUser."] + CTL)

P("epilogslurmctld-archive-job-script", "Archive each batch script when the job ends", "controller-hooks", "EpilogSlurmctld",
  """Save the batch script of every finished job into a dated archive directory using scontrol
  write batch_script. Support staff can then read exactly what a user ran.""",
  """
  local job = env("SLURM_JOB_ID")
  if not safe_id(job) then os.exit(0) end
  local dir = ARCHIVE .. "/" .. os.date("%Y-%m-%d")
  run("mkdir -p -m 0750 " .. dir)
  run(string.format("scontrol write batch_script %s %s/%s.sh >/dev/null 2>&1", job, dir, job))
  os.exit(0)
  """,
  cfg='ARCHIVE = "/var/spool/slurm/job_scripts"',
  tests=[dict(env=cenv(), exit=0, ran=["mkdir -p -m 0750 /var/spool/slurm/job_scripts/2027-01-01", "scontrol write batch_script 4242 /var/spool/slurm/job_scripts/2027-01-01/4242.sh"])],
  caveats=["Scripts can contain credentials. Restrict the archive directory and set a retention period.",
           "AccountingStoreFlags=job_script stores scripts in the database instead, if you run slurmdbd."] + CTL)
