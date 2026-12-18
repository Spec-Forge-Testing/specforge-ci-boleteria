"""Turn the report `specforge ci` writes into a Markdown summary for the job page and the PR.

Usage: python3 scripts/specforge_summary.py specforge-out/report.json
Reads GITHUB_REPOSITORY and HEAD_SHA, when set, to link each defect to the line that holds its
rule, and GITHUB_SERVER_URL and GITHUB_RUN_ID to link the run's artifacts.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from typing import Any

MS_PER_SECOND = 1000
BAR_WIDTH = 24
GRID_COLUMNS = 3
OK, FAILED, SUSPECTED = "✅", "❌", "⚪"


def bar(count: int, top: int) -> str:
    """A block bar as wide as `count` is of `top`, at least one block, nothing for zero."""
    if count <= 0 or top <= 0:
        return ""
    return f"`{'█' * max(1, round(count / top * BAR_WIDTH))}`"


def code_link(origin: dict[str, Any] | None) -> str:
    """The file and line a rule comes from, as a link when the repository is known."""
    if not origin or not origin.get("file"):
        return ""
    line = origin.get("start_line")
    label = f"{origin['file']}:{line}" if line else origin["file"]
    repository, sha = os.getenv("GITHUB_REPOSITORY"), os.getenv("HEAD_SHA")
    if not (repository and sha):
        return f"`{label}`"
    anchor = f"#L{line}" if line else ""
    return f"[`{label}`](https://github.com/{repository}/blob/{sha}/{origin['file']}{anchor})"


def observed_text(defect: dict[str, Any]) -> str:
    seen = (defect.get("observation") or {}).get("observed")
    if isinstance(seen, dict):
        pairs = (
            f"`{key} = {value:,}`" if isinstance(value, int) else f"`{key} = {value}`"
            for key, value in seen.items()
        )
        return ", ".join(pairs)
    return "" if seen is None else f"`{seen}`"


def funnel(metrics: dict[str, Any], defects: int) -> list[str]:
    requests = metrics.get("total_requests", 0)
    stages = (
        ("Requests sent", requests),
        ("Raw findings", metrics.get("findings_raw", 0)),
        ("Confirmed cases", metrics.get("findings_confirmed", 0)),
        ("Distinct defects", defects),
    )
    rows = [f"| {name} | **{count:,}** | {bar(count, requests)} |" for name, count in stages]
    return ["| Stage | Count | |", "|:---|---:|:---|", *rows, ""]


def defect_block(cases: list[dict[str, Any]]) -> list[str]:
    first = cases[0]
    body = first["minimal_payload"].get("body", first["minimal_payload"])
    answer = f"**{first['status_code']}**"
    if observed_text(first):
        answer += f", with {observed_text(first)}"
    rows = [
        ("Sent", f"`{json.dumps(body, ensure_ascii=False)}`"),
        ("Answered", answer),
        ("Written at", code_link((first.get("grounds") or {}).get("origin"))),
        ("Sent as", first.get("identity_label", "")),
        ("Cases that show it", str(len(cases)) if len(cases) > 1 else ""),
    ]
    lines = [
        f"### {first['method']} {first['path']} · {first['severity']} severity",
        "",
        f"**Rule broken:** {first.get('rule_description') or first['summary']}"
        + (f" (`{first['rule_id']}`)" if first.get("rule_id") else ""),
        "",
        "| | |",
        "|:---|:---|",
        *(f"| {label} | {value} |" for label, value in rows if value),
    ]
    quote = (first.get("grounds") or {}).get("quote")
    return lines + ([""] + [f"> `{quote}`"] if quote else []) + [""]


def endpoint_map(report: dict[str, Any]) -> list[str]:
    """Every endpoint as one cell: failed, only suspected by the model, or fine."""
    cells = []
    for endpoint in report.get("endpoints", []):
        if endpoint.get("findings_confirmed", 0):
            mark = FAILED
        elif endpoint.get("findings_llm_suspicions", 0):
            mark = SUSPECTED
        else:
            mark = OK
        cells.append(f"{mark} `{endpoint['method']} {endpoint['path']}`")
    cells.sort(key=lambda cell: cell.split("`")[1].split(" ", 1)[1])
    rows = [
        "| "
        + " | ".join(
            cells[i : i + GRID_COLUMNS] + [""] * (GRID_COLUMNS - len(cells[i : i + GRID_COLUMNS]))
        )
        + " |"
        for i in range(0, len(cells), GRID_COLUMNS)
    ]
    return [
        "<details>",
        f"<summary><b>See the {len(cells)} endpoints</b> "
        f"({OK} ok · {FAILED} defect · {SUSPECTED} model suspicions only)</summary>",
        "",
        "| | | |",
        "|---|---|---|",
        *rows,
        "",
        "</details>",
        "",
    ]


def report_link() -> str:
    """Where to get the full HTML report, when the job runs on GitHub."""
    server, repository, run_id = (
        os.getenv("GITHUB_SERVER_URL"),
        os.getenv("GITHUB_REPOSITORY"),
        os.getenv("GITHUB_RUN_ID"),
    )
    if not (server and repository and run_id):
        return ""
    return (
        f"[Full HTML report]({server}/{repository}/actions/runs/{run_id}#artifacts): "
        "download the `specforge` artifact."
    )


def summary(report: dict[str, Any]) -> str:
    defects = report.get("defects", [])
    metrics, run = report.get("metrics", {}), report.get("run", {})
    grouped: dict[tuple[str, str, str | None], list[dict[str, Any]]] = defaultdict(list)
    for defect in defects:
        grouped[(defect["method"], defect["path"], defect.get("rule_id"))].append(defect)
    cost = (run.get("inference_cost") or {}).get("actual", {}).get("cost_usd", 0.0)
    suspicions = metrics.get("findings_llm_suspicions", 0)
    title = (
        f"## {FAILED} Spec Forge: {len(grouped)} confirmed defect(s)"
        if grouped
        else f"## {OK} Spec Forge: no defects"
    )
    lines = [
        title,
        "",
        *funnel(metrics, len(grouped)),
        f"{len(report.get('endpoints', []))} endpoints · "
        f"{run.get('duration_ms', 0) / MS_PER_SECOND:.0f} s · model cost US${cost:.2f}. "
        f"The model made {suspicions} suspicions the engine did not confirm; they do not count.",
        "",
    ]
    for cases in grouped.values():
        lines += defect_block(cases)
    return "\n".join([*lines, *endpoint_map(report), report_link()])


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as handle:
        print(summary(json.load(handle)))
