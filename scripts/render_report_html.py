"""Render the HTML report of a CI run from its report.json, with the core inside the CI image.

`specforge ci` writes only report.json and junit.xml, because its run is never saved. The core
can still turn that document into the same self-contained HTML page a saved run leaves behind.

Usage, from the repository's root:
  docker run --rm --entrypoint python -v "$PWD:/repo" "$IMAGE" /repo/scripts/render_report_html.py
"""

from __future__ import annotations

from pathlib import Path

from specforge_core.services.report import render_html
from specforge_core.services.report.models import ReportDocument

OUTPUT_DIR = Path("/repo/specforge-out")
ENCODING = "utf-8"


def main() -> None:
    document = ReportDocument.model_validate_json(
        (OUTPUT_DIR / "report.json").read_text(encoding=ENCODING)
    )
    (OUTPUT_DIR / "report.html").write_text(render_html(document), encoding=ENCODING)


if __name__ == "__main__":
    main()
