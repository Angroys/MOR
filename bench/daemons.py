#!/usr/bin/env python3
"""Runs commands side by side for a while, then reports what each one cost.

CPU time includes helper processes the command started and waited for, which `ps` leaves out.
Usage: bench/daemons.py SECONDS ROUNDS label='command' [label='command' ...]
"""
import os, re, shlex, signal, subprocess, sys, time

def footprint_mb(pid):
    out = subprocess.run(["footprint", "-p", str(pid)], capture_output=True, text=True).stdout
    m = re.search(r"Footprint:\s*([\d.]+)\s*(KB|MB|GB)", out)
    return float(m[1]) * {"KB": 1 / 1024, "MB": 1, "GB": 1024}[m[2]] if m else float("nan")

secs, rounds = float(sys.argv[1]), int(sys.argv[2])
jobs = [a.split("=", 1) for a in sys.argv[3:]]
rows = {label: [] for label, _ in jobs}
for _ in range(rounds):
    running = [(l, subprocess.Popen(shlex.split(c), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)) for l, c in jobs]
    time.sleep(secs)
    for label, p in running:
        mem = footprint_mb(p.pid)
        early = p.poll() is not None
        if early:
            sys.exit(f"{label} exited early with status {p.returncode}")
        p.send_signal(signal.SIGTERM)
        _, _, ru = os.wait4(p.pid, 0)
        p.returncode = 0
        rows[label].append((mem, ru.ru_maxrss / 1048576, (ru.ru_utime + ru.ru_stime) * 1000 / secs))
print("label\tfootprint_mb\tpeak_rss_mb\tcpu_ms_per_s\t(each: " + str(rounds) + " rounds)")
for label, r in rows.items():
    print(label, *["/".join(f"{x[i]:.2f}" for x in r) for i in range(3)], sep="\t")
