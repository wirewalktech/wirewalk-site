NV16 = "@slurm.NO_VAL16"
INF = "@slurm.INFINITE"

J("cap-cpus-per-task", "Cap CPUs per task at the node core count", "cpu-tasks",
  """Reject --cpus-per-task values larger than the cores on the biggest node. A single task cannot span
  nodes, so such a job can never start and would pend forever.""",
  """
  local cpt = job_desc.cpus_per_task
  if cpt ~= slurm.NO_VAL16 and cpt > MAX_CORES then
    return reject("--cpus-per-task=%d is more than the %d cores on one node. A task cannot span nodes.", cpt, MAX_CORES)
  end
  """,
  cfg="MAX_CORES = 128 -- cores on the largest node",
  mod="same",
  tests=[({"cpus_per_task": 256}, "ERROR"), ({"cpus_per_task": 128}, "OK"), ({}, "OK")])

J("cap-total-cpus", "Cap total CPUs per Slurm job", "cpu-tasks",
  """Reject jobs whose task count times CPUs per task is above a per-job ceiling. A plain per-job size
  limit for sites that do not want to manage MaxTRES on every QOS.""",
  """
  local cpus = cpu_count(job_desc)
  if cpus > MAX_CPUS then
    return reject("This job asks for %d CPUs; the per-job limit is %d.", cpus, MAX_CPUS)
  end
  """,
  cfg="MAX_CPUS = 2048 -- per job",
  tests=[({"num_tasks": 4096}, "ERROR"), ({"num_tasks": 512, "cpus_per_task": 8}, "ERROR"), ({"min_cpus": 3000}, "ERROR"),
         ({"num_tasks": 2048}, "OK"), ({}, "OK")])

J("cap-node-count", "Cap the number of nodes per Slurm job", "cpu-tasks",
  """Reject jobs that ask for more nodes than a site-wide ceiling, checking the minimum node count on
  submit and on update.""",
  """
  local n = job_desc.min_nodes
  if n ~= slurm.NO_VAL and n > MAX_NODES then
    return reject("Jobs may use at most %d nodes; you asked for %d.", MAX_NODES, n)
  end
  """,
  cfg="MAX_NODES = 32 -- per job",
  mod="same",
  tests=[({"min_nodes": 64}, "ERROR"), ({"min_nodes": 32}, "OK"), ({}, "OK")])

J("default-no-hyperthreads", "Default jobs to one thread per core", "cpu-tasks",
  """Set threads-per-core to 1 when the user did not choose, so each task gets a physical core. Users
  who want both hardware threads can still pass --threads-per-core=2.""",
  """
  if job_desc.threads_per_core == slurm.NO_VAL16 then
    job_desc.threads_per_core = 1
  end
  """,
  tests=[({}, "OK", {"threads_per_core": 1}), ({"threads_per_core": 2}, "OK", {"threads_per_core": 2})],
  caveats=["Only changes placement on nodes defined with ThreadsPerCore=2 and a cons_tres core-level select type."])

J("require-fixed-node-count", "Reject node ranges such as -N 2-8", "cpu-tasks",
  """Refuse jobs whose minimum and maximum node counts differ. Applications that size their MPI layout
  from the script break when Slurm picks a different count each time.""",
  """
  local lo, hi = job_desc.min_nodes, job_desc.max_nodes
  if lo ~= slurm.NO_VAL and hi ~= slurm.NO_VAL and hi ~= 0 and lo ~= hi then
    return reject("Node ranges (-N %d-%d) are not accepted here. Ask for one node count.", lo, hi)
  end
  """,
  tests=[({"min_nodes": 2, "max_nodes": 8}, "ERROR"), ({"min_nodes": 4, "max_nodes": 4}, "OK"), ({"min_nodes": 4}, "OK"), ({}, "OK")])

J("reject-fewer-tasks-than-nodes", "Reject jobs with fewer tasks than nodes", "cpu-tasks",
  """Catch -N larger than -n. At least one node would have nothing to run, which is nearly always a
  mix-up between nodes and tasks.""",
  """
  local tasks, nodes = job_desc.num_tasks, job_desc.min_nodes
  if tasks ~= slurm.NO_VAL and nodes ~= slurm.NO_VAL and tasks > 0 and tasks < nodes then
    return reject("%d nodes requested for only %d tasks. Check -N and -n.", nodes, tasks)
  end
  """,
  tests=[({"num_tasks": 2, "min_nodes": 4}, "ERROR"), ({"num_tasks": 4, "min_nodes": 4}, "OK"), ({"min_nodes": 4}, "OK")])

J("single-node-partition-guard", "Keep multi-node jobs out of serial partitions", "cpu-tasks",
  """Reject jobs asking for more than one node in partitions meant for single-node work, with a
  message that names the partition to use instead.""",
  """
  if node_count(job_desc) <= 1 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if SERIAL[name] then
      return reject("Partition %s is for single-node jobs. Use %s for multi-node work.", name, MULTI_NODE_PARTITION)
    end
  end
  """,
  cfg="""
  SERIAL = { debug = true, bigmem = true } -- single-node partitions
  MULTI_NODE_PARTITION = "batch" -- where to send people
  """,
  tests=[({"partition": "bigmem", "min_nodes": 2}, "ERROR"), ({"partition": "bigmem", "min_nodes": 1}, "OK"),
         ({"partition": "batch", "min_nodes": 8}, "OK")])

J("require-tasks-on-multi-node-jobs", "Require a task count on multi-node jobs", "cpu-tasks",
  """Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node. Slurm would give them one
  task per node, which is rarely what an MPI user meant.""",
  """
  if node_count(job_desc) > 1 and job_desc.num_tasks == slurm.NO_VAL and
     job_desc.ntasks_per_node == slurm.NO_VAL16 then
    return reject("Multi-node jobs must set --ntasks or --ntasks-per-node.")
  end
  """,
  tests=[({"min_nodes": 4}, "ERROR"), ({"min_nodes": 4, "num_tasks": 64}, "OK"), ({"min_nodes": 4, "ntasks_per_node": 16}, "OK"), ({}, "OK")])

J("cap-ntasks-per-node", "Cap --ntasks-per-node at the node core count", "cpu-tasks",
  """Reject --ntasks-per-node above the core count of a node, taking CPUs per task into account,
  before the scheduler has to work out that no node fits.""",
  """
  local tpn = job_desc.ntasks_per_node
  if tpn == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if tpn * cpt > CORES_PER_NODE then
    return reject("%d tasks per node x %d CPUs per task needs %d cores; nodes have %d.", tpn, cpt, tpn * cpt, CORES_PER_NODE)
  end
  """,
  cfg="CORES_PER_NODE = 64 -- cores on a standard node",
  tests=[({"ntasks_per_node": 128}, "ERROR"), ({"ntasks_per_node": 32, "cpus_per_task": 4}, "ERROR"),
         ({"ntasks_per_node": 32, "cpus_per_task": 2}, "OK"), ({}, "OK")])

J("round-cpus-to-whole-cores", "Round CPUs per task up to whole cores", "cpu-tasks",
  """On hyperthreaded nodes, round an odd --cpus-per-task up to the next even number so a task never
  shares a physical core with another job's thread.""",
  """
  local cpt = job_desc.cpus_per_task
  if cpt ~= slurm.NO_VAL16 and cpt > 1 and cpt % THREADS_PER_CORE ~= 0 then
    job_desc.cpus_per_task = cpt + THREADS_PER_CORE - (cpt % THREADS_PER_CORE)
  end
  """,
  cfg="THREADS_PER_CORE = 2 -- hardware threads per core on your nodes",
  tests=[({"cpus_per_task": 3}, "OK", {"cpus_per_task": 4}), ({"cpus_per_task": 4}, "OK", {"cpus_per_task": 4}),
         ({"cpus_per_task": 1}, "OK", {"cpus_per_task": 1})])

J("block-cpu-freq-requests", "Block user --cpu-freq requests", "cpu-tasks",
  """Refuse --cpu-freq on submission. On clusters where the governor is managed centrally, user
  frequency requests either fail at launch or fight the power policy.""",
  """
  if job_desc.cpu_freq_min ~= slurm.NO_VAL or job_desc.cpu_freq_max ~= slurm.NO_VAL or
     job_desc.cpu_freq_gov ~= slurm.NO_VAL then
    return reject("--cpu-freq is managed by the site and cannot be set per job.")
  end
  """,
  tests=[({"cpu_freq_max": 2400000}, "ERROR"), ({"cpu_freq_gov": 4}, "ERROR"), ({}, "OK")])

J("prefer-min-node-count", "Pack jobs onto the fewest nodes", "cpu-tasks",
  """Set the --use-min-nodes flag on every job so that a request with a node range is placed on the
  smallest node count that satisfies it, leaving whole nodes free for larger work.""",
  """
  job_desc.bitflags = set_bit(job_desc.bitflags, slurm.USE_MIN_NODES)
  """,
  tests=[({}, "OK", {"bitflags": 512}), ({"bitflags": 512}, "OK", {"bitflags": 512}), ({"bitflags": 256}, "OK", {"bitflags": 768})])

J("block-spread-job", "Remove --spread-job from submissions", "cpu-tasks",
  """Clear the --spread-job flag, which spreads a job over as many nodes as possible. On a shared
  cluster it fragments every node it touches for little benefit.""",
  """
  if has_bit(job_desc.bitflags, slurm.SPREAD_JOB) then
    job_desc.bitflags = clear_bit(job_desc.bitflags, slurm.SPREAD_JOB)
    note("--spread-job is not available on this cluster and was ignored.")
  end
  """,
  tests=[({"bitflags": 256}, "OK", {"bitflags": 0}), ({"bitflags": 768}, "OK", {"bitflags": 512}), ({}, "OK")])

J("reject-small-jobs-in-large-partition", "Keep small jobs out of the large-job partition", "cpu-tasks",
  """Reject jobs below a minimum node count in a partition reserved for large runs, so that partition
  is not filled node by node with serial work.""",
  """
  for _, name in ipairs(partitions_of(job_desc)) do
    local least = MIN_NODES[name]
    if least and node_count(job_desc) < least then
      return reject("Partition %s is for jobs of %d nodes or more.", name, least)
    end
  end
  """,
  cfg="MIN_NODES = { long = 4 } -- smallest job accepted, by partition",
  tests=[({"partition": "long", "min_nodes": 2}, "ERROR"), ({"partition": "long", "min_nodes": 4}, "OK"), ({"partition": "batch"}, "OK")])

J("strip-socket-core-constraints", "Remove socket and core layout constraints", "cpu-tasks",
  """Clear --sockets-per-node and --cores-per-socket from requests. Copied from old scripts, they
  silently restrict a job to one node type and make it wait for no reason.""",
  """
  local changed = false
  if job_desc.sockets_per_node ~= slurm.NO_VAL16 then job_desc.sockets_per_node = slurm.NO_VAL16; changed = true end
  if job_desc.cores_per_socket ~= slurm.NO_VAL16 then job_desc.cores_per_socket = slurm.NO_VAL16; changed = true end
  if changed then note("Socket and core layout options were removed; use --cpus-per-task and --constraint instead.") end
  """,
  tests=[({"sockets_per_node": 2, "cores_per_socket": 16}, "OK", {"sockets_per_node": NV16, "cores_per_socket": NV16}), ({}, "OK")])

J("reject-contiguous", "Reject --contiguous node requests", "cpu-tasks",
  """Refuse --contiguous. Node name order seldom matches network topology on modern fabrics, so the
  option only lengthens queue time; topology-aware placement does the real work.""",
  """
  if job_desc.contiguous == 1 then
    return reject("--contiguous is not supported here. The topology plugin already places jobs on nearby nodes.")
  end
  """,
  tests=[({"contiguous": 1}, "ERROR"), ({"contiguous": 0}, "OK"), ({}, "OK")])

J("block-core-spec", "Block --core-spec and --thread-spec", "cpu-tasks",
  """Refuse user requests for specialized cores or threads. Those options change how system cores are
  reserved on the node and should be an administrator decision.""",
  """
  if job_desc.core_spec ~= slurm.NO_VAL16 or job_desc.thread_spec ~= slurm.NO_VAL16 then
    return reject("--core-spec and --thread-spec are not available to users.")
  end
  """,
  tests=[({"core_spec": 2}, "ERROR"), ({"thread_spec": 2}, "ERROR"), ({}, "OK")])

J("require-whole-node-cpu-multiples", "Require whole-node CPU counts on exclusive partitions", "cpu-tasks",
  """On partitions that allocate whole nodes, reject task counts that are not a multiple of the node's
  core count, so users see what they will be charged for.""",
  """
  local tasks = job_desc.num_tasks
  if tasks == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    local cores = WHOLE_NODE[name]
    if cores and cpu_count(job_desc) % cores ~= 0 then
      return reject("Partition %s allocates whole nodes of %d cores. Ask for a multiple of %d CPUs.", name, cores, cores)
    end
  end
  """,
  cfg="WHOLE_NODE = { long = 64 } -- cores per node on whole-node partitions",
  tests=[({"partition": "long", "num_tasks": 100}, "ERROR"), ({"partition": "long", "num_tasks": 128}, "OK"),
         ({"partition": "long", "num_tasks": 16, "cpus_per_task": 4}, "OK"), ({"partition": "batch", "num_tasks": 7}, "OK")])

J("cap-task-count", "Cap the number of tasks per job", "cpu-tasks",
  """Reject jobs with more tasks than a set ceiling. Protects slurmd and the launch tree from runaway
  --ntasks values typed by mistake.""",
  """
  local tasks = job_desc.num_tasks
  if tasks ~= slurm.NO_VAL and tasks > MAX_TASKS then
    return reject("--ntasks=%d is above the limit of %d tasks per job.", tasks, MAX_TASKS)
  end
  """,
  cfg="MAX_TASKS = 8192 -- per job",
  tests=[({"num_tasks": 100000}, "ERROR"), ({"num_tasks": 8192}, "OK"), ({}, "OK")])

J("warn-one-task-many-nodes", "Warn about multi-node jobs with a single task", "cpu-tasks",
  """Accept but flag a job that asks for several nodes and exactly one task. The extra nodes sit idle
  unless the script launches work on them itself.""",
  """
  if node_count(job_desc) > 1 and job_desc.num_tasks == 1 then
    note("You asked for %d nodes but one task. Only the first node will be used unless your script starts more work with srun.",
         node_count(job_desc))
  end
  """,
  tests=[({"min_nodes": 4, "num_tasks": 1}, "OK", None, {"msg": "one task"}), ({"min_nodes": 4, "num_tasks": 64}, "OK")])

J("cap-mincpus-per-node", "Cap --mincpus at the node core count", "cpu-tasks",
  """Reject --mincpus values that no node can satisfy. The option filters nodes by CPU count, so a
  value above the largest node leaves nothing eligible.""",
  """
  local want = job_desc.pn_min_cpus
  if want ~= slurm.NO_VAL16 and want > MAX_CORES then
    return reject("--mincpus=%d but the largest node has %d CPUs.", want, MAX_CORES)
  end
  """,
  cfg="MAX_CORES = 128 -- CPUs on the largest node",
  tests=[({"pn_min_cpus": 512}, "ERROR"), ({"pn_min_cpus": 64}, "OK"), ({}, "OK")])

J("cap-cpus-per-task-by-partition", "Cap CPUs per task by partition", "cpu-tasks",
  """Apply a per-partition ceiling on --cpus-per-task from a table, for clusters whose partitions
  have different core counts per node.""",
  """
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local cap = name and CORES[name]
  if cap and cpt > cap then
    return reject("Nodes in partition %s have %d cores; --cpus-per-task=%d cannot fit.", name, cap, cpt)
  end
  """,
  cfg="CORES = { batch = 64, gpu = 32, bigmem = 96 } -- cores per node, by partition",
  tests=[({"partition": "gpu", "cpus_per_task": 48}, "ERROR"), ({"partition": "bigmem", "cpus_per_task": 96}, "OK"),
         ({"cpus_per_task": 65}, "ERROR"), ({"partition": "debug", "cpus_per_task": 500}, "OK")])

# --------------------------------------------------------------------- GPU
J("require-gpu-in-gpu-partition", "Require a GPU request in GPU partitions", "gpu",
  """Reject jobs submitted to a GPU partition without asking for a GPU. CPU-only jobs there occupy
  cores and memory that GPU jobs need, leaving accelerators idle.""",
  """
  if gpu_count(job_desc) > 0 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      return reject("Partition %s is for GPU jobs. Add --gpus=<n> or use a CPU partition.", name)
    end
  end
  """,
  cfg="GPU_PARTITIONS = { gpu = true } -- partitions that must only run GPU jobs",
  tests=[({"partition": "gpu"}, "ERROR"), ({"partition": "gpu", "tres_per_node": "gres/gpu:1"}, "OK"),
         ({"partition": "gpu", "tres_per_job": "gres/gpu:a100:2"}, "OK"), ({"partition": "batch"}, "OK")])

J("block-gpu-outside-gpu-partition", "Reject GPU requests outside GPU partitions", "gpu",
  """Reject a GPU request aimed at a partition with no GPUs, and name the right partition. Otherwise
  the job pends with an unhelpful reason such as ReqNodeNotAvail.""",
  """
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local names = partitions_of(job_desc)
  if #names == 0 then names = { default_partition(part_list) } end
  for _, name in ipairs(names) do
    if GPU_PARTITIONS[name] then return slurm.SUCCESS end
  end
  return reject("GPUs are only available in: %s. Add -p to your submission.", GPU_PARTITION_NAMES)
  """,
  cfg="""
  GPU_PARTITIONS = { gpu = true } -- partitions that have GPUs
  GPU_PARTITION_NAMES = "gpu" -- shown to the user
  """,
  tests=[({"tres_per_node": "gres/gpu:1"}, "ERROR"), ({"tres_per_node": "gres/gpu:1", "partition": "gpu"}, "OK"),
         ({"tres_per_task": "gres/gpu:1", "partition": "batch,gpu"}, "OK"), ({}, "OK")])

J("route-gpu-jobs-to-gpu-partition", "Send GPU jobs to the GPU partition automatically", "gpu",
  """When a job asks for GPUs and names no partition, set the GPU partition for it. Users get working
  GPU jobs without having to know the partition layout.""",
  """
  if gpu_count(job_desc) > 0 and job_desc.partition == nil then
    job_desc.partition = GPU_PARTITION
    info("job_submit: routed GPU job from uid %d to %s", uid, GPU_PARTITION)
  end
  """,
  cfg='GPU_PARTITION = "gpu" -- partition for jobs that request GPUs',
  tests=[({"tres_per_job": "gres/gpu:2"}, "OK", {"partition": "gpu"}), ({"tres_per_job": "gres/gpu:2", "partition": "debug"}, "OK", {"partition": "debug"}),
         ({}, "OK", {"partition": "@unset"})])

J("cap-gpus-per-node", "Cap GPUs requested per node", "gpu",
  """Reject --gpus-per-node or --gres=gpu values above the number of GPUs in one node. No node could
  satisfy the request, and the job would pend indefinitely.""",
  """
  local per_node = 0
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    if item:match("^gres/gpu") then per_node = per_node + (tonumber(item:match(":(%d+)$")) or 1) end
  end
  if per_node > GPUS_PER_NODE then
    return reject("%d GPUs per node requested; nodes have %d.", per_node, GPUS_PER_NODE)
  end
  """,
  cfg="GPUS_PER_NODE = 8 -- GPUs in the largest GPU node",
  mod="same",
  tests=[({"tres_per_node": "gres/gpu:16"}, "ERROR"), ({"tres_per_node": "gres/gpu:a100:8"}, "OK"),
         ({"tres_per_node": "gres/gpu:a100:4,gres/gpu:t4:6"}, "ERROR"), ({}, "OK")])

J("cap-gpus-per-job", "Cap total GPUs per Slurm job", "gpu",
  """Limit the GPUs one job can hold, counting per-node requests across nodes and per-task requests
  across tasks, so no single submission takes the whole GPU pool.""",
  """
  local total = math.max(gpus_in(job_desc.tres_per_job),
                         gpus_in(job_desc.tres_per_node) * node_count(job_desc),
                         gpus_in(job_desc.tres_per_task) * task_count(job_desc))
  if total > MAX_GPUS then
    return reject("This job asks for %d GPUs; the per-job limit is %d.", total, MAX_GPUS)
  end
  """,
  cfg="MAX_GPUS = 16 -- per job",
  tests=[({"tres_per_job": "gres/gpu:32"}, "ERROR"), ({"tres_per_node": "gres/gpu:4", "min_nodes": 8}, "ERROR"),
         ({"tres_per_task": "gres/gpu:1", "num_tasks": 64}, "ERROR"), ({"tres_per_node": "gres/gpu:4", "min_nodes": 4}, "OK"), ({}, "OK")])

J("default-cpus-per-gpu", "Set default CPUs per GPU", "gpu",
  """Give GPU jobs a sensible number of CPUs per GPU when they set no CPU count, so data loaders
  have cores to run on without the user knowing the node's core-to-GPU ratio.""",
  """
  if gpu_count(job_desc) == 0 or job_desc.cpus_per_tres ~= nil then return slurm.SUCCESS end
  if job_desc.cpus_per_task ~= slurm.NO_VAL16 or job_desc.min_cpus ~= slurm.NO_VAL then return slurm.SUCCESS end
  job_desc.cpus_per_tres = "gres/gpu:" .. CPUS_PER_GPU
  """,
  cfg="CPUS_PER_GPU = 8 -- node cores divided by node GPUs",
  tests=[({"tres_per_job": "gres/gpu:2"}, "OK", {"cpus_per_tres": "gres/gpu:8"}),
         ({"tres_per_job": "gres/gpu:2", "cpus_per_task": 4}, "OK", {"cpus_per_tres": "@unset"}),
         ({"tres_per_job": "gres/gpu:2", "cpus_per_tres": "gres/gpu:2"}, "OK", {"cpus_per_tres": "gres/gpu:2"}), ({}, "OK", {"cpus_per_tres": "@unset"})],
  caveats=["DefCpuPerGPU on the partition does the same job. Use this when the ratio depends on things slurm.conf cannot express."])

J("cap-cpus-per-gpu", "Cap CPUs per GPU on GPU jobs", "gpu",
  """Reject GPU jobs that take more CPUs per GPU than the node's ratio. One job holding one GPU and
  every core strands the other GPUs in the node.""",
  """
  local gpus = gpu_count(job_desc)
  if gpus == 0 then return slurm.SUCCESS end
  local per_gpu = tonumber((job_desc.cpus_per_tres or ""):match("gres/gpu:(%d+)"))
  if per_gpu == nil then per_gpu = cpu_count(job_desc) / gpus end
  if per_gpu > MAX_CPUS_PER_GPU then
    return reject("%d CPUs per GPU requested; the limit is %d so that other GPUs in the node stay usable.",
                  math.ceil(per_gpu), MAX_CPUS_PER_GPU)
  end
  """,
  cfg="MAX_CPUS_PER_GPU = 16 -- node cores divided by node GPUs",
  tests=[({"tres_per_node": "gres/gpu:1", "cpus_per_task": 64}, "ERROR"), ({"tres_per_node": "gres/gpu:4", "cpus_per_task": 64}, "OK"),
         ({"tres_per_job": "gres/gpu:1", "cpus_per_tres": "gres/gpu:32"}, "ERROR"), ({"cpus_per_task": 128}, "OK")],
  caveats=["The CPU estimate uses tasks x cpus-per-task against GPUs per request unit, so multi-node layouts are approximate."])

J("default-mem-per-gpu", "Set default memory per GPU", "gpu",
  """Give GPU jobs a default --mem-per-gpu when they ask for no memory at all, sized to the node's
  memory-to-GPU ratio.""",
  """
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    job_desc.mem_per_tres = "gres/gpu:" .. MB_PER_GPU
  end
  """,
  cfg="MB_PER_GPU = 60000 -- node memory divided by node GPUs, in MB",
  tests=[({"tres_per_job": "gres/gpu:1"}, "OK", {"mem_per_tres": "gres/gpu:60000"}),
         ({"tres_per_job": "gres/gpu:1", "min_mem_per_node": 1000}, "OK", {"mem_per_tres": "@unset"}), ({}, "OK", {"mem_per_tres": "@unset"})])

J("cap-mem-per-gpu", "Cap memory per GPU", "gpu",
  """Reject --mem-per-gpu above the node's memory share per GPU, so one job cannot take a single GPU
  together with all of the node's memory.""",
  """
  local per_gpu = tonumber((job_desc.mem_per_tres or ""):match("gres/gpu:(%d+)"))
  if per_gpu and per_gpu > MAX_MB_PER_GPU then
    return reject("--mem-per-gpu=%dM is above the %dM limit per GPU.", per_gpu, MAX_MB_PER_GPU)
  end
  """,
  cfg="MAX_MB_PER_GPU = 120000 -- MB",
  tests=[({"mem_per_tres": "gres/gpu:500000"}, "ERROR"), ({"mem_per_tres": "gres/gpu:60000"}, "OK"), ({}, "OK")])

J("require-gpu-type", "Require a GPU model in GPU requests", "gpu",
  """On clusters with several GPU models, reject requests that do not name one. An untyped request
  lands on whatever is free, which makes run times and results hard to compare.""",
  """
  if gpu_count(job_desc) > 0 and gpu_type(job_desc) == nil then
    return reject("Name a GPU model, for example --gpus=%s:1. Available: %s.", EXAMPLE, AVAILABLE)
  end
  """,
  cfg="""
  EXAMPLE = "a100" -- model used in the help text
  AVAILABLE = "a100, l40s, t4" -- list shown to the user
  """,
  tests=[({"tres_per_job": "gres/gpu:2"}, "ERROR"), ({"tres_per_job": "gres/gpu:a100:2"}, "OK"),
         ({"tres_per_node": "gres/gpu:l40s:1"}, "OK"), ({}, "OK")])

J("allow-gpu-types-list", "Reject unknown GPU model names", "gpu",
  """Check the GPU model in a request against the list the cluster actually has, and reject typos
  such as a10 for a100 with a list of valid names.""",
  """
  local t = gpu_type(job_desc)
  if t ~= nil and not VALID[t] then
    return reject("Unknown GPU model '%s'. Valid models: %s.", t, VALID_NAMES)
  end
  """,
  cfg="""
  VALID = { a100 = true, l40s = true, t4 = true } -- GPU types defined in gres.conf
  VALID_NAMES = "a100, l40s, t4" -- shown to the user
  """,
  tests=[({"tres_per_job": "gres/gpu:a10:1"}, "ERROR"), ({"tres_per_job": "gres/gpu:a100:1"}, "OK"),
         ({"tres_per_job": "gres/gpu:4"}, "OK"), ({}, "OK")])

J("restrict-gpu-type-by-account", "Restrict GPU models to certain accounts", "gpu",
  """Allow premium GPU models only for listed accounts. Everyone else is told which models they can
  use, without needing a separate partition per GPU type.""",
  """
  local t = gpu_type(job_desc)
  local allowed = t and RESTRICTED[t]
  if allowed == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not allowed[account] then
    return reject("GPU model %s is not available to account %s.", t, account)
  end
  """,
  cfg="""
  RESTRICTED = {                      -- GPU model -> accounts allowed to use it
    a100 = { ["ai-lab"] = true, physics = true },
  }
  """,
  tests=[({"tres_per_job": "gres/gpu:a100:1"}, "ERROR"), ({"tres_per_job": "gres/gpu:a100:1", "account": "ai-lab"}, "OK"),
         ({"tres_per_job": "gres/gpu:t4:1"}, "OK"), ({"tres_per_job": "gres/gpu:1"}, "OK")],
  caveats=["An untyped request can still land on a restricted model. Combine with a rule that requires a GPU type."])

J("default-gpu-type", "Add a default GPU model to untyped requests", "gpu",
  """Rewrite an untyped per-node GPU request to name the cluster's general-purpose model, keeping the
  scarce high-end GPUs for jobs that ask for them by name.""",
  """
  local tres = job_desc.tres_per_node
  if tres == nil then return slurm.SUCCESS end
  local rewritten, count = tres:gsub("gres/gpu:(%d+)", "gres/gpu:" .. DEFAULT_TYPE .. ":%1")
  if count == 0 and (tres == "gres/gpu" or tres:match("gres/gpu,") or tres:match("gres/gpu$")) then
    rewritten, count = tres:gsub("gres/gpu([,]?)", "gres/gpu:" .. DEFAULT_TYPE .. ":1%1", 1)
  end
  if count > 0 then job_desc.tres_per_node = rewritten end
  """,
  cfg='DEFAULT_TYPE = "t4" -- model given to requests that name none',
  tests=[({"tres_per_node": "gres/gpu:2"}, "OK", {"tres_per_node": "gres/gpu:t4:2"}),
         ({"tres_per_node": "gres/gpu:a100:2"}, "OK", {"tres_per_node": "gres/gpu:a100:2"}),
         ({"tres_per_node": "gres/gpu"}, "OK", {"tres_per_node": "gres/gpu:t4:1"}), ({}, "OK")],
  caveats=["Only per-node requests (--gres, --gpus-per-node) are rewritten; --gpus and --gpus-per-task are left alone."])

J("enforce-gres-binding", "Turn on --gres-flags=enforce-binding for GPU jobs", "gpu",
  """Set the enforce-binding flag on GPU jobs so the CPUs they get sit on the same sockets as their
  GPUs. Avoids cross-socket host-to-device traffic that shows up as slow data loading.""",
  """
  if gpu_count(job_desc) > 0 and not has_bit(job_desc.bitflags, slurm.GRES_DISABLE_BIND) then
    job_desc.bitflags = set_bit(job_desc.bitflags, slurm.GRES_ENFORCE_BIND)
  end
  """,
  tests=[({"tres_per_node": "gres/gpu:2"}, "OK", {"bitflags": 16}), ({"tres_per_node": "gres/gpu:2", "bitflags": 524288}, "OK", {"bitflags": 524288}),
         ({}, "OK", {"bitflags": "@unset"})],
  caveats=["Jobs can wait longer, because a free GPU with no free cores on its socket no longer qualifies."])

J("cap-gpu-job-time", "Cap time limits for GPU jobs", "gpu",
  """Apply a shorter maximum walltime to jobs that request GPUs than to CPU-only jobs in the same
  partition, so scarce accelerators turn over.""",
  """
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s. Checkpoint and resubmit for longer runs.", fmt_time(MAX_GPU_MINUTES))
  end
  """,
  cfg="MAX_GPU_MINUTES = 1440 -- minutes",
  mod="""
  local tres = job_desc.tres_per_node or job_rec.tres_per_node or job_rec.tres_per_job
  local t = job_desc.time_limit
  if tres ~= nil and tres:find("gpu", 1, true) and t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s.", fmt_time(MAX_GPU_MINUTES))
  end
  """,
  tests=[({"tres_per_job": "gres/gpu:1", "time_limit": 2000}, "ERROR"), ({"tres_per_job": "gres/gpu:1", "time_limit": 1440}, "OK"),
         ({"time_limit": 9000}, "OK"), ({"time_limit": 2000}, "ERROR", None, {"rec": {"job_id": 3, "tres_per_node": "gres/gpu:1"}})])

J("require-time-limit-gpu", "Require a time limit on GPU jobs", "gpu",
  """Insist on --time for any job that requests GPUs, even where CPU jobs may fall back to the
  partition default. GPU backfill depends on honest walltimes more than anything else.""",
  """
  if gpu_count(job_desc) > 0 and job_desc.time_limit == slurm.NO_VAL then
    return reject("GPU jobs must set --time.")
  end
  """,
  tests=[({"tres_per_job": "gres/gpu:1"}, "ERROR"), ({"tres_per_job": "gres/gpu:1", "time_limit": 30}, "OK"), ({}, "OK")])

J("block-exclusive-on-gpu-partition", "Reject --exclusive on shared GPU partitions", "gpu",
  """Refuse --exclusive in GPU partitions. A one-GPU job with --exclusive takes every GPU in the node
  while using one.""",
  """
  if job_desc.shared ~= slurm.JOB_SHARED_NONE then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      return reject("--exclusive is not allowed in partition %s. Request the GPUs you need instead.", name)
    end
  end
  """,
  cfg="GPU_PARTITIONS = { gpu = true } -- shared GPU partitions",
  tests=[({"partition": "gpu", "shared": 0}, "ERROR"), ({"partition": "gpu"}, "OK"), ({"partition": "batch", "shared": 0}, "OK")])

J("block-gpu-frequency-requests", "Block --gpu-freq requests", "gpu",
  """Refuse --gpu-freq. GPU clocks and power caps are set by the site; per-job values need extra
  privileges on the node and usually fail at launch.""",
  """
  if job_desc.tres_freq ~= nil and job_desc.tres_freq:find("gpu", 1, true) then
    return reject("--gpu-freq cannot be set per job on this cluster.")
  end
  """,
  tests=[({"tres_freq": "gpu:high"}, "ERROR"), ({}, "OK")])

J("route-gpu-type-to-partition", "Route GPU jobs to a partition by GPU model", "gpu",
  """Pick the partition from the GPU model the job names, when the user gave no partition. One
  partition per GPU generation stays manageable without users memorizing the mapping.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = gpu_type(job_desc)
  local target = t and BY_TYPE[t]
  if target then job_desc.partition = target end
  """,
  cfg='BY_TYPE = { a100 = "gpu", t4 = "debug" } -- GPU model -> partition',
  tests=[({"tres_per_job": "gres/gpu:a100:1"}, "OK", {"partition": "gpu"}), ({"tres_per_job": "gres/gpu:t4:1"}, "OK", {"partition": "debug"}),
         ({"tres_per_job": "gres/gpu:1"}, "OK", {"partition": "@unset"}), ({"tres_per_job": "gres/gpu:a100:1", "partition": "long"}, "OK", {"partition": "long"})])

J("reject-mixed-gpu-options", "Reject jobs mixing several GPU options", "gpu",
  """Reject requests that combine --gpus, --gpus-per-node and --gpus-per-task. The combinations are
  legal but nearly always mean the user copied flags from two examples.""",
  """
  local used = 0
  for _, tres in ipairs({ job_desc.tres_per_job or "", job_desc.tres_per_node or "",
                          job_desc.tres_per_task or "", job_desc.tres_per_socket or "" }) do
    if tres:find("gres/gpu", 1, true) then used = used + 1 end
  end
  if used > 1 then
    return reject("Use one of --gpus, --gpus-per-node, --gpus-per-task or --gpus-per-socket, not several.")
  end
  """,
  tests=[({"tres_per_job": "gres/gpu:4", "tres_per_node": "gres/gpu:2"}, "ERROR"), ({"tres_per_job": "gres/gpu:4"}, "OK"),
         ({"tres_per_node": "gres/gpu:1,gres/tmp:10"}, "OK"), ({}, "OK")])

J("assign-qos-to-gpu-jobs", "Assign a GPU QOS to jobs that request GPUs", "gpu",
  """Put jobs that request GPUs under a dedicated QOS when the user chose none, so GPU limits and
  usage reporting live in one place.""",
  """
  if gpu_count(job_desc) > 0 and job_desc.qos == nil then
    job_desc.qos = GPU_QOS
  end
  """,
  cfg='GPU_QOS = "gpu" -- QOS that carries the GPU limits',
  tests=[({"tres_per_job": "gres/gpu:1"}, "OK", {"qos": "gpu"}), ({"tres_per_job": "gres/gpu:1", "qos": "high"}, "OK", {"qos": "high"}),
         ({}, "OK", {"qos": "@unset"})],
  caveats=["Every user's association must be allowed to use the QOS, or their GPU jobs will be rejected by accounting."])

J("require-cpu-per-gpu", "Require at least one CPU per GPU", "gpu",
  """Reject GPU jobs that ask for fewer CPUs than GPUs. Each GPU process needs a host core to drive
  it; sharing one core between several GPUs stalls all of them.""",
  """
  local gpus = gpu_count(job_desc)
  if gpus > 1 and job_desc.cpus_per_tres == nil and cpu_count(job_desc) < gpus then
    return reject("%d GPUs requested with %d CPU(s). Ask for at least one CPU per GPU.", gpus, cpu_count(job_desc))
  end
  """,
  tests=[({"tres_per_node": "gres/gpu:4"}, "ERROR"), ({"tres_per_node": "gres/gpu:4", "cpus_per_task": 4}, "OK"),
         ({"tres_per_node": "gres/gpu:4", "cpus_per_tres": "gres/gpu:2"}, "OK"), ({"tres_per_node": "gres/gpu:1"}, "OK")])

J("cap-gpus-by-account", "Cap GPUs per job by charge account", "gpu",
  """Apply a different per-job GPU ceiling to each account from a table in the script, with a default
  for accounts that are not listed.""",
  """
  local gpus = gpu_count(job_desc)
  if gpus == 0 then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  local cap = CAPS[account] or DEFAULT_CAP
  if gpus > cap then
    return reject("Account %s may use up to %d GPU(s) per job; you asked for %d.", account, cap, gpus)
  end
  """,
  cfg="""
  CAPS = { ["ai-lab"] = 8, trial = 1 } -- GPUs per job, by account
  DEFAULT_CAP = 2 -- for accounts not listed
  """,
  tests=[({"tres_per_job": "gres/gpu:4"}, "ERROR"), ({"tres_per_job": "gres/gpu:4", "account": "ai-lab"}, "OK"),
         ({"tres_per_job": "gres/gpu:2", "account": "trial"}, "ERROR"), ({}, "OK")])

J("block-gpu-and-shard-together", "Reject jobs asking for both gpu and shard GRES", "gpu",
  """Reject requests that combine whole GPUs with shard (or MPS) slices. Slurm does not allow both on
  the same node and the resulting error does not say why.""",
  """
  local tres = (job_desc.tres_per_node or "") .. "," .. (job_desc.tres_per_job or "")
  local sliced = tres:find("gres/shard", 1, true) or tres:find("gres/mps", 1, true)
  if sliced and tres:find("gres/gpu", 1, true) then
    return reject("Ask for whole GPUs (gpu) or GPU slices (shard), not both in one job.")
  end
  """,
  tests=[({"tres_per_node": "gres/gpu:1,gres/shard:4"}, "ERROR"), ({"tres_per_node": "gres/shard:4"}, "OK"),
         ({"tres_per_node": "gres/gpu:1"}, "OK"), ({}, "OK")])

J("cap-shard-request", "Cap GPU shard requests per job", "gpu",
  """Limit the number of GPU shards one job may request. Shards are meant for small inference and
  notebook work; anything larger should take a whole GPU.""",
  """
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    local n = item:match("^gres/shard[:%w_]-:(%d+)$") or item:match("^gres/shard:(%d+)$")
    if n and tonumber(n) > MAX_SHARDS then
      return reject("%s shards requested; the limit is %d. Ask for a whole GPU instead.", n, MAX_SHARDS)
    end
  end
  """,
  cfg="MAX_SHARDS = 8 -- per node, per job",
  tests=[({"tres_per_node": "gres/shard:64"}, "ERROR"), ({"tres_per_node": "gres/shard:4"}, "OK"), ({"tres_per_node": "gres/gpu:1"}, "OK"), ({}, "OK")])

J("set-gpu-bind-closest", "Bind tasks to their nearest GPU by default", "gpu",
  """Set --gpu-bind=closest for multi-task GPU jobs that did not choose a binding, so each task uses
  the GPU attached to its own socket.""",
  """
  if gpu_count(job_desc) > 0 and job_desc.tres_bind == nil and task_count(job_desc) > 1 then
    job_desc.tres_bind = "gres/gpu:closest"
  end
  """,
  tests=[({"tres_per_node": "gres/gpu:4", "num_tasks": 4}, "OK", {"tres_bind": "gres/gpu:closest"}),
         ({"tres_per_node": "gres/gpu:4", "num_tasks": 4, "tres_bind": "gres/gpu:single:1"}, "OK", {"tres_bind": "gres/gpu:single:1"}),
         ({"tres_per_node": "gres/gpu:1"}, "OK", {"tres_bind": "@unset"})])

J("allow-short-cpu-jobs-on-gpu-nodes", "Let only short CPU jobs onto GPU partitions", "gpu",
  """Allow CPU-only jobs in a GPU partition when they are short enough to be harmless, and reject
  longer ones. Keeps GPU nodes busy during quiet periods without blocking GPU work for long.""",
  """
  if gpu_count(job_desc) > 0 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      local t = job_desc.time_limit
      if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_CPU_ONLY_MINUTES then
        return reject("CPU-only jobs in %s must set --time of %d minutes or less.", name, MAX_CPU_ONLY_MINUTES)
      end
    end
  end
  """,
  cfg="""
  GPU_PARTITIONS = { gpu = true } -- partitions this applies to
  MAX_CPU_ONLY_MINUTES = 60 -- longest CPU-only job allowed there
  """,
  tests=[({"partition": "gpu", "time_limit": 120}, "ERROR"), ({"partition": "gpu", "time_limit": 30}, "OK"),
         ({"partition": "gpu"}, "ERROR"), ({"partition": "gpu", "time_limit": 999, "tres_per_job": "gres/gpu:1"}, "OK")])

J("reject-gpu-count-zero", "Reject GPU requests with a count of zero", "gpu",
  """Reject --gpus=0 and --gres=gpu:0. Some wrappers emit them when a variable is empty, and the job
  then runs without a GPU and fails an hour in.""",
  """
  for _, tres in ipairs({ job_desc.tres_per_job or "", job_desc.tres_per_node or "", job_desc.tres_per_task or "" }) do
    for item in string.gmatch(tres, "[^,]+") do
      if item:match("^gres/gpu") and item:match(":0+$") then
        return reject("GPU count of 0 in '%s'. Remove the option or ask for at least one GPU.", item)
      end
    end
  end
  """,
  tests=[({"tres_per_job": "gres/gpu:0"}, "ERROR"), ({"tres_per_node": "gres/gpu:a100:0"}, "ERROR"),
         ({"tres_per_node": "gres/gpu:a100:10"}, "OK"), ({}, "OK")])
