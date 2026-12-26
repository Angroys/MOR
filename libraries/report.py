"""Writes the README of each library, the topic pages and the generated part of libraries/README.md."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
TOPICS = {
    "text": ("Text", "words, numbers in words, sorting and scripts"),
    "encoding": ("Encoding, hashing and encryption", "identifiers, checksums, compression and ciphers"),
    "formats": ("File formats and parsing", "JSON5, TOML, patches, versions and more"),
    "geo": ("Maps and geometry", "distances, tiles and coordinates"),
    "dates": ("Dates and calendars", "calendars, schedules and sun times"),
    "graphics": ("Graphics and color", "images, codes, noise and color spaces"),
    "algorithms": ("Algorithms and games", "search, packing, trees, chess and poker"),
    "science": ("Science and signals", "time series, rotations, statistics and biology"),
    "nlp": ("Language processing", "translation scores, word pieces and sentiment"),
}
START, END = "<!-- ports:start, written by run.py report -->", "<!-- ports:end -->"


def ms(x):
    return f"{x:,.0f}" if x >= 100 else f"{x:.3g}"


def times(x):
    return f"{x:,.0f}" if x >= 10 else f"{x:.1f}"


def verdict(x):
    """A difference under 10% is within the noise of the measurement."""
    if x >= 1.1:
        return f"{times(x)} times faster"
    return "about the same" if x > 1 / 1.1 else f"{times(1 / x)} times slower"


def span(rows):
    low, high = min(r["speedup"] for r in rows), max(r["speedup"] for r in rows)
    if low >= 1.1 and times(low) != times(high):
        return f"{times(low)} to {times(high)} times faster"
    return verdict(high) if times(low) == times(high) else f"from {verdict(low)} to {verdict(high)}"


def library_page(name, info, result):
    b, t = result["bench"], result["test"]
    lines = [f"# {name} in Blood", "",
             f"{info['purpose']}. A port of the Python library [{name}]({info['url']}) {b['version']} to "
             "[Blood](https://github.com/anomalyco/blood), called from Python.", "",
             f"[Topic page](../topics/{info['topic']}.md) · [All libraries](../README.md) · [Port](port.py) · "
             f"[Tests and benchmarks](suite.py)", "",
             "## What it covers", "", info["covers"], "", "**Limits:** " + info["limits"], "",
             "## Use", "", "From the main folder of this repository:", "", "```sh",
             f"python3 libraries/run.py build {name}", "```", "", "```python", "import sys",
             'sys.path.insert(0, "libraries")', "import mor_ffi", f'port = mor_ffi.load("{name}")', "```", "",
             "## Tests", "",
             f"{t['blood_tests']} tests in Blood, and {t['cases']} cases with the same result as the original."
             + (f" The port refused {t['refused']} more cases, because it does not cover them." if t["refused"] else ""),
             "", "## Benchmarks", "", "Processor time in milliseconds. Lower is better.", "",
             "| Task | Python | Blood | Result |", "| --- | ---: | ---: | --- |"]
    lines += [f"| {r['task']} | {ms(r['original_ms'])} | {ms(r['blood_ms'])} | {verdict(r['speedup'])} |" for r in b["rows"]]
    lines += ["", f"{b['system']}, Python {b['python']}. [How it was measured](../README.md#how-the-ports-were-measured)"]
    if info.get("compiled"):
        lines += ["", f"The original {name} already uses compiled code, and that is what the port was compared with."]
    lines += ["", "## License", "",
              f"The original is under {info['license']}, and its license text is in [LICENSE.original](LICENSE.original). "
              "The port keeps that license. This project is not affiliated with the original project.", ""]
    return "\n".join(lines)


def topic_page(topic, entries):
    title, about = TOPICS[topic]
    lines = [f"# {title}: {len(entries)} Python libraries in Blood", "",
             f"Ports for {about}. Each one covers part of the original, and its page lists the limits.", "",
             "[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)", "",
             "| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |",
             "| --- | --- | --- | ---: | ---: | --- |"]
    for name, info, result in entries:
        r = result["bench"]["rows"]
        mark = " (compiled)" if info.get("compiled") else ""
        lines.append(f"| [{name}](../{name}/README.md){mark} | {info['purpose']} | {r[0]['task']} | "
                     f"{ms(r[0]['original_ms'])} | {ms(r[0]['blood_ms'])} | {span(r)} |")
    lines += ["", "\"Compiled\" means that the original already uses compiled code.", ""]
    return "\n".join(lines)


def write(names):
    import run
    topics = {k: [] for k in TOPICS}
    requirements = []
    for name in names:
        info = run.suite(name).LIBRARY
        path = run.RESULTS / f"{name}.json"
        result = json.loads(path.read_text()) if path.exists() else {}
        if not {"bench", "test"} <= result.keys() or result["test"]["failed"]:
            print(f"skipped {name}: no passing test and bench results")
            continue
        (HERE / name / "README.md").write_text(library_page(name, info, result))
        topics[info["topic"]].append((name, info, result))
        requirements.append(f"{name}=={result['bench']['version']}\n")
    (HERE / "requirements.txt").write_text("# The originals that run.py compares with\n" + "".join(requirements))
    (HERE / "topics").mkdir(exist_ok=True)
    entries = [e for v in topics.values() for e in v]
    rows = [r for _, _, result in entries for r in result["bench"]["rows"]]
    first = [result["bench"]["rows"][0]["speedup"] for _, _, result in entries]
    lines = [START, "", "| Topic | Ports | Faster in the main task | Same or slower |", "| --- | ---: | ---: | --- |"]
    for topic, found in topics.items():
        if not found:
            continue
        (HERE / "topics" / f"{topic}.md").write_text(topic_page(topic, found))
        slow = [n for n, _, r in found if r["bench"]["rows"][0]["speedup"] < 1.1]
        lines.append(f"| [{TOPICS[topic][0]}](topics/{topic}.md) | {len(found)} | {len(found) - len(slow)} | "
                     f"{', '.join(slow) or 'none'} |")
    tests = sum(r["test"]["blood_tests"] for _, _, r in entries)
    cases = sum(r["test"]["cases"] for _, _, r in entries)
    faster = sum(x >= 1.1 for x in first)
    slower = sum(r["speedup"] <= 1 / 1.1 for r in rows)
    lines += ["", f"{len(entries)} ports, {tests:,} tests in Blood and {cases:,} cases equal to the original. In the main "
              f"task {faster} ports were faster than the original. Of all {len(rows)} measured tasks, {slower} were slower.",
              "", END]
    page = HERE / "README.md"
    text = page.read_text()
    if START in text:
        text = text[:text.index(START)] + "\n".join(lines) + text[text.index(END) + len(END):]
        page.write_text(text)
    else:
        print("\n".join(lines))
    print(f"report: {len(entries)} libraries")
