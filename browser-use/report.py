"""HTML run report for the browser-use demos.

Every demo run writes one self-contained HTML file under reports/ at
the repo root, so the result of a run can be checked after the fact
without re-running it. The report records the outcome; it never fails
the run. The demos print their answer and do not assert, and the
report follows the same rule: it shows matched, mismatched, or error,
and leaves the judgement to the reader.

The HTML shape is shared with the Stagehand builder
(stagehand/src/report.ts): same sections, same outcome words, same
inline CSS. Keep the two in step when either changes.
"""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"

OUTCOMES = ("matched", "mismatched", "error")
STEP_STATUSES = ("ok", "incomplete", "error")

# The whole stylesheet, inline. No external files, no CDN, no scripts.
CSS = """
body { font-family: system-ui, -apple-system, sans-serif; max-width: 900px;
  margin: 2rem auto; padding: 0 1rem; color: #1f2937; background: #fff;
  line-height: 1.5; }
h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.15rem; margin-top: 2rem; }
.banner { padding: 0.75rem 1rem; border-radius: 6px; font-weight: 600; }
.banner.matched { background: #dcfce7; color: #166534; }
.banner.mismatched { background: #fef3c7; color: #92400e; }
.banner.error { background: #fee2e2; color: #991b1b; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { border: 1px solid #d1d5db; padding: 0.5rem 0.75rem;
  text-align: left; vertical-align: top; }
th { background: #f3f4f6; }
.muted { color: #6b7280; }
.status-ok { color: #166534; font-weight: 600; }
.status-incomplete { color: #92400e; font-weight: 600; }
.status-error { color: #991b1b; font-weight: 600; }
dl { display: grid; grid-template-columns: 10rem 1fr; row-gap: 0.25rem; }
dt { font-weight: 600; }
dd { margin: 0; }
"""


@dataclass
class ReportStep:
    kind: str
    instruction: str
    seconds: float
    status: str = "ok"  # ok | incomplete | error
    note: str = ""


@dataclass
class ReportAnswer:
    label: str
    expected: str
    actual: str


@dataclass
class ReportData:
    tool: str  # "browser-use"
    demo: str  # "demo-find-price" | "demo-add-to-cart"
    demo_name: str  # human name, e.g. "Demo 1: find a product and report its price"
    model: str
    started_utc: datetime
    finished_utc: datetime
    answers: list[ReportAnswer] = field(default_factory=list)
    outcome: str = "mismatched"  # matched | mismatched | error
    steps: list[ReportStep] = field(default_factory=list)
    error: str = ""


def utc_timestamp(when: datetime) -> str:
    """UTC timestamp for the report filename: 20261128-193000Z."""
    return when.astimezone(timezone.utc).strftime("%Y%m%d-%H%M%SZ")


def report_filename(tool: str, demo: str, when: datetime) -> str:
    return f"{tool}-{demo}-{utc_timestamp(when)}.html"


def _fmt_utc(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _outcome_text(data: ReportData) -> str:
    if data.outcome == "matched":
        return "Matched: the reported answer equals the expected answer."
    if data.outcome == "error":
        return "Error: the run did not finish."
    return "Mismatched: the reported answer differs from the expected answer."


def _actual_cell(answer: ReportAnswer) -> str:
    if answer.actual:
        return html.escape(answer.actual)
    return '<span class="muted">(not extracted)</span>'


def build_report_html(data: ReportData) -> str:
    """Render the full report page. Pure: no files, no clock, no network."""
    total_seconds = (data.finished_utc - data.started_utc).total_seconds()
    answer_rows = "".join(
        "<tr><td>{label}</td><td>{expected}</td><td>{actual}</td></tr>".format(
            label=html.escape(a.label),
            expected=html.escape(a.expected),
            actual=_actual_cell(a),
        )
        for a in data.answers
    )
    step_rows = "".join(
        "<tr><td>{n}</td><td>{kind}</td><td>{instruction}</td>"
        "<td>{seconds:.1f}</td>"
        '<td><span class="status-{status}">{status}</span></td>'
        "<td>{note}</td></tr>".format(
            n=i + 1,
            kind=html.escape(s.kind),
            instruction=html.escape(s.instruction),
            seconds=s.seconds,
            status=html.escape(s.status),
            note=html.escape(s.note),
        )
        for i, s in enumerate(data.steps)
    )
    error_block = (
        "<h2>Error</h2>\n<p>{error}</p>".format(error=html.escape(data.error))
        if data.error
        else ""
    )
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<h1>{title}</h1>
<dl>
<dt>Tool</dt><dd>{tool}</dd>
<dt>Model</dt><dd>{model}</dd>
<dt>Started</dt><dd>{started}</dd>
<dt>Finished</dt><dd>{finished}</dd>
<dt>Total seconds</dt><dd>{total:.1f}</dd>
</dl>
<p class="banner {outcome}">{outcome_text}</p>
<h2>Expected vs actual</h2>
<table>
<tr><th>Field</th><th>Expected</th><th>Actual</th></tr>
{answer_rows}
</table>
<h2>Steps</h2>
<table>
<tr><th>#</th><th>Kind</th><th>Instruction</th><th>Seconds</th><th>Status</th><th>Note</th></tr>
{step_rows}
</table>
{error_block}
<p class="muted">Generated by the {tool} run report builder. The report records the outcome; it does not pass or fail the run.</p>
</body>
</html>
""".format(
        title=html.escape(f"{data.demo_name} — run report"),
        css=CSS,
        tool=html.escape(data.tool),
        model=html.escape(data.model),
        started=_fmt_utc(data.started_utc),
        finished=_fmt_utc(data.finished_utc),
        total=total_seconds,
        outcome=html.escape(data.outcome),
        outcome_text=html.escape(_outcome_text(data)),
        answer_rows=answer_rows,
        step_rows=step_rows,
        error_block=error_block,
    )


def write_report(data: ReportData, reports_dir: Path = REPORTS_DIR) -> Path:
    """Write the report under reports/ and return its path."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / report_filename(data.tool, data.demo, data.finished_utc)
    path.write_text(build_report_html(data), encoding="utf-8")
    return path
