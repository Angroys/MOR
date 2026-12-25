#!/bin/sh
# Resource use per app, summed over all of its processes.
# RSS counts shared memory once per process, so multi-process apps read high.
# CPU_MIN is CPU time used by the processes running now, since each one started.
# Usage: scripts/baseline.sh [rows]
ps -axww -o rss=,time=,command= | awk '
{
  rss = $1; n = split($2, t, ":"); cpu = 0
  for (i = 1; i <= n; i++) cpu = cpu * 60 + t[i]
  $1 = ""; $2 = ""; cmd = $0; name = ""
  if (match(cmd, /\/[^\/]+\.app\//)) name = substr(cmd, RSTART + 1, RLENGTH - 6)
  else if (cmd ~ /watch-mac-agents\.mjs/) name = "agent-world watcher"
  if (name == "") next
  mem[name] += rss; sec[name] += cpu; procs[name]++
}
END { for (k in mem) printf "%d\t%.1f\t%d\t%s\n", mem[k] / 1024, sec[k] / 60, procs[k], k }
' | sort -rn | head -n "${1:-25}" | awk 'BEGIN { print "RSS_MB\tCPU_MIN\tPROCS\tAPP" } { print }'
