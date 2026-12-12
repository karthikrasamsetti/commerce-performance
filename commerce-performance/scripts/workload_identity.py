# Managed by PerfAgent - regenerated on every export.
import hashlib, json, os, re, subprocess
from pathlib import Path

test, environment = os.environ["TEST"], os.environ["PERF_ENV"]
if not all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", value)
           for value in (test, environment)):
    raise SystemExit(0)
summary = Path("results") / f"{test}-summary.json"
if not summary.is_file():
    raise SystemExit(0)
root = Path("tests") / test
inputs = [p for p in root.rglob("*") if p.is_file()
          and p.name not in {"test.json", "plan.json"}]
inputs += [Path("environments") / f"{environment}.env", Path("scripts/run-tests.sh"), Path("scripts/collect_k6.py")]
inputs += [p for p in Path("lib").rglob("*") if p.is_file()]
inputs += [p for p in (Path("config") / f"{environment}.json",) if p.is_file()]
digest = hashlib.sha256()
for path in sorted(inputs):
    digest.update(str(path).encode() + bytes(1))
    digest.update(hashlib.sha256(path.read_bytes()).digest())
version_file = Path("results/k6-version.txt")  # written by jobs whose image has k6 but no Python
digest.update(version_file.read_bytes() if version_file.is_file() else subprocess.check_output(["k6", "version"]))
summary.with_name(f"{test}-workload.json").write_text(json.dumps({
    "version": digest.hexdigest(), "test": test, "environment": environment,
    "commit": os.environ.get("CI_COMMIT_SHA")
    or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "tier": os.environ.get("PERF_TIER", "load"),
}))
