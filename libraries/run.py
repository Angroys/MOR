#!/usr/bin/env python3
"""Builds, tests and measures the Blood libraries, and writes their pages.

    python3 libraries/run.py all                 everything below, for every library
    python3 libraries/run.py build base58 toml   compile the shared libraries into target/libraries
    python3 libraries/run.py test                Blood's own tests, then the comparison with the original
    python3 libraries/run.py bench               time the original and the port in turns
    python3 libraries/run.py report              write the README of each library and the topic pages

`test` and `bench` need the originals: pip install -r libraries/requirements.txt
"""
import argparse
import concurrent.futures
import functools
import json
import math
import os
import pathlib
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mor_ffi  # noqa: E402

RESULTS = HERE / "results"


def names(selected):
    known = sorted((p.parent.name for p in HERE.glob("*/suite.py")), key=str.lower)
    unknown = set(selected) - set(known)
    if unknown:
        sys.exit(f"unknown: {', '.join(sorted(unknown))}")
    return selected or known


def run(command, cwd, timeout=600):
    p = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    return p.returncode, p.stdout


def save(name, part, data):
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    old[part] = data
    path.write_text(json.dumps(old, indent=1, sort_keys=True) + "\n")


# build

def build(name):
    blood = shutil.which("blood") or sys.exit("blood is not on PATH")
    mor_ffi.OUT.mkdir(parents=True, exist_ok=True)
    p = mor_ffi.prefix(name)
    code, out = run([blood, "build", p, "--release", "--emit", "cdylib", "--rt-prefix", p, "-o",
                     str(mor_ffi.library_path(name))], HERE / name)
    return code == 0, "built" if code == 0 else out


# test

def suite(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location("suite_" + mor_ffi.prefix(name), HERE / name / "suite.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b, tol):
    """Equal, or within the relative or absolute tolerance `tol` for floats. Tuples and lists may stand for each other."""
    if isinstance(a, float) or isinstance(b, float):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))) or isinstance(a, bool) or isinstance(b, bool):
            return False
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return a == b or (tol > 0 and math.isclose(a, b, rel_tol=tol, abs_tol=tol))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(v, b[k], tol) for k, v in a.items())
    return type(a) is type(b) and a == b


def outcome(f):
    try:
        return "value", f()
    except (mor_ffi.BloodTrap, mor_ffi.Unsupported, FileNotFoundError):
        raise
    except Exception as e:  # any refusal by the original counts as an error, whatever its type
        return "error", e


def shift_seeds(shift):
    """Gives every `random.Random(n)` and NumPy generator of a suite another seed, for a second check with new inputs."""
    import random
    original = random.Random

    class Shifted(original):
        def __init__(self, seed=0):
            super().__init__(f"{seed}+{shift}")
    random.Random = Shifted
    try:
        import numpy
    except ImportError:
        return
    default_rng = numpy.random.default_rng
    numpy.random.default_rng = lambda seed=0: default_rng([seed, shift])


def compare(name, shift=0):
    """Runs every case through both. Returns (passed, refused, failures)."""
    module = suite(name)
    if shift:
        shift_seeds(shift)  # after the imports, because SciPy also uses these generators
    tol = getattr(module, "TOLERANCE", 0)
    passed, refused, failures = 0, 0, []
    for label, original, port in module.cases():
        want = outcome(original)
        try:
            got = outcome(port)
        except mor_ffi.Unsupported:
            refused += 1
            continue
        except mor_ffi.BloodTrap as e:
            failures.append(f"{label}: trap {e}")
            continue
        if want[0] == got[0] and (want[0] == "error" or same(want[1], got[1], tol)):
            passed += 1
        else:
            failures.append(f"{label}: original {str(want)[:300]} | port {str(got)[:300]}")
    return passed, refused, failures


def test(name, shift=0):
    blood = shutil.which("blood") or sys.exit("blood is not on PATH")
    code, out = run([blood, "test"], HERE / name)
    m = re.search(r"passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)", out)
    if code or not m or m[1] == "0":
        return False, out[-3000:]
    code, text = run([sys.executable, str(HERE / "run.py"), "_compare", name, "--shift", str(shift)], HERE.parent)
    try:
        r = json.loads(text.splitlines()[-1])
    except (ValueError, IndexError):
        return False, text[-3000:]
    ok = not r["failures"] and r["passed"] > 0
    save(name, "second" if shift else "test", {"blood_tests": int(m[1]), "cases": r["passed"], "refused": r["refused"],
                        "failed": len(r["failures"])})
    text = f"{m[1]} Blood tests, {r['passed']} cases equal, {r['refused']} not covered, {len(r['failures'])} different"
    return ok, "\n  ".join([text] + r["failures"][:8])


# bench

def timed(f, loops):
    """Processor time of one call in ms. Unlike clock time, it hardly changes when the computer is busy."""
    start = time.process_time_ns()
    for _ in range(loops):
        f()
    return (time.process_time_ns() - start) / loops / 1e6


def loops_for(f, target_ms=8.0):
    f()
    once = max(min(timed(f, 1) for _ in range(3)), 1e-5)
    return max(1, int(target_ms / once))


def measure(name, rounds):
    import importlib.metadata
    module = suite(name)
    tol = getattr(module, "TOLERANCE", 0)
    rows = []
    for label, original, port in module.benches():
        if not same(original(), port(), tol):
            raise SystemExit(f"{name}: {label}: the results differ, so timing makes no sense")
        fs = (original, port)
        loops = [loops_for(f) for f in fs]
        times = ([], [])
        for r in range(rounds):  # in turns, and the first one changes each round
            for k in ((0, 1) if r % 2 else (1, 0)):
                times[k].append(timed(fs[k], loops[k]))
        a, b = map(statistics.median, times)
        ratios = sorted(x / y for x, y in zip(*times))
        rows.append({"task": label, "original_ms": a, "blood_ms": b, "speedup": a / b,
                     "low": ratios[len(ratios) // 10], "high": ratios[-1 - len(ratios) // 10]})
    return {"rows": rows, "version": importlib.metadata.version(module.LIBRARY.get("dist", name)),
            "python": platform.python_version(), "system": f"{platform.system()} {platform.machine()}"}


def bench(name, rounds=11):
    code, text = run([sys.executable, str(HERE / "run.py"), "_bench", name, "--rounds", str(rounds)], HERE.parent)
    try:
        r = json.loads(text.splitlines()[-1])
    except (ValueError, IndexError):
        return False, text[-3000:]
    save(name, "bench", r)
    return True, "; ".join(f"{x['task']}: {x['original_ms']:.4g} ms -> {x['blood_ms']:.4g} ms ({x['speedup']:.1f}x)"
                           for x in r["rows"])


# command line

def everywhere(action, selected, jobs):
    failed = []
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        work = {pool.submit(action, n): n for n in selected}
        for done in concurrent.futures.as_completed(work):
            try:
                ok, text = done.result()
            except Exception as e:
                ok, text = False, repr(e)
            print(f"{'ok  ' if ok else 'FAIL'} {work[done]}: {text}", flush=True)
            if not ok:
                failed.append(work[done])
    print(f"{getattr(action, '__name__', None) or action.func.__name__}: {len(selected) - len(failed)} of {len(selected)} ok"
          + (f", failed: {' '.join(sorted(failed))}" if failed else ""), flush=True)
    return failed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["all", "build", "test", "bench", "report", "list", "_compare", "_bench"])
    p.add_argument("names", nargs="*")
    p.add_argument("--jobs", type=int, help="how many libraries at once")
    p.add_argument("--rounds", type=int, default=11)
    p.add_argument("--shift", type=int, default=0, help="with test: other random inputs, saved as the second check")
    a = p.parse_intermixed_args()
    selected = names(a.names)
    cores = os.cpu_count() or 2
    if a.action == "list":
        print("\n".join(selected))
    elif a.action == "_compare":
        passed, refused, failures = compare(selected[0], a.shift)
        print(json.dumps({"passed": passed, "refused": refused, "failures": failures}))
    elif a.action == "_bench":
        print(json.dumps(measure(selected[0], a.rounds)))
    else:
        failed = []
        if a.action in ("all", "build"):
            failed += everywhere(build, selected, a.jobs or max(1, cores // 4))
        if a.action in ("all", "test"):
            failed += everywhere(functools.partial(test, shift=a.shift), selected, a.jobs or max(1, cores // 3))
        if a.action in ("all", "bench"):
            # Few at once, so that the measurements do not disturb each other much.
            failed += everywhere(functools.partial(bench, rounds=a.rounds), selected, a.jobs or max(1, cores // 5))
        if a.action in ("all", "report"):
            import report
            report.write(names([]))
        sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
