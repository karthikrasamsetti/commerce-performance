# Managed by PerfAgent - regenerated on every export.
import json, os, sys, urllib.error, urllib.request, uuid
from pathlib import Path

strict = os.environ.get("PERFAGENT_GATE_STRICT", "").strip().lower() == "true"
test = os.environ.get("TEST", "all")
if test == "all":
    print("PerfAgent release gate: runs for a single test, not 'all'.")
    sys.exit(0)
summary = Path("results") / f"{test}-summary.json"
token = os.environ.get("PERFAGENT_RESULTS_TOKEN", "")
if not token:
    print("PerfAgent release gate: set the secret PERFAGENT_RESULTS_TOKEN to the publisher token.")
    sys.exit(1)
if not summary.is_file():
    print("PerfAgent release gate: Needs evidence. k6 wrote no summary for this test.")
    sys.exit(1 if strict else 0)
fields = {"release": os.environ.get("CI_RELEASE", "")[:100], "pipeline_url": os.environ.get("CI_RUN_URL", "")}
manifest = summary.with_name(f"{test}-workload.json")
if manifest.is_file():
    fields["workload"] = manifest.read_text()
boundary = uuid.uuid4().hex
body = b"".join(
    f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    for name, value in fields.items()
)
body += (
    f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{summary.name}"\r\n'
    "Content-Type: application/json\r\n\r\n"
).encode() + summary.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
request = urllib.request.Request(
    os.environ["PERFAGENT_RESULTS_URL"],
    data=body,
    method="POST",
    headers={"Authorization": "Bearer " + token, "Content-Type": "multipart/form-data; boundary=" + boundary},
)
try:
    with urllib.request.urlopen(request, timeout=120) as response:
        decision = json.load(response).get("release") or {}
except urllib.error.HTTPError as error:
    print(f"PerfAgent refused the results ({error.code}): {error.read()[:300].decode(errors='replace')}")
    sys.exit(1)
except (OSError, ValueError) as error:
    print(f"PerfAgent release gate: could not reach PerfAgent ({error}).")
    sys.exit(1 if strict else 0)
if os.environ.get("PERF_TIER", "load") != "load":
    print("PerfAgent saved the result. Smoke runs are not release candidates, so the gate does not apply.")
    sys.exit(0)
label = {"ready": "Ready", "blocked": "Blocked"}.get(decision.get("status"), "Needs evidence")
lines = [f"PerfAgent release decision: {label}. {decision.get('reason', '')}"]
for rule in decision.get("rules") or []:
    result = {True: "met", False: "BREACHED", None: "unavailable"}[rule.get("passed")]
    lines.append(f"- {rule.get('name')}: {rule.get('actual')} {rule.get('op')} {rule.get('limit')} {rule.get('unit')} ({result})")
print("\n".join(lines))
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as step_summary:
        step_summary.write("\n".join(lines) + "\n")
sys.exit(1 if label == "Blocked" or (strict and label != "Ready") else 0)
