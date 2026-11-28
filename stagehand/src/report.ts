/**
 * HTML run report for the Stagehand demos.
 *
 * Every demo run writes one self-contained HTML file under reports/ at
 * the repo root, so the result of a run can be checked after the fact
 * without re-running it. The report records the outcome; it never fails
 * the run. The demos print their answer and do not assert, and the
 * report follows the same rule: it shows matched, mismatched, or error,
 * and leaves the judgement to the reader.
 *
 * The HTML shape is shared with the browser-use builder
 * (browser-use/report.py): same sections, same outcome words, same
 * inline CSS. Keep the two in step when either changes.
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export type ReportOutcome = "matched" | "mismatched" | "error";
export type ReportStepStatus = "ok" | "incomplete" | "error" | "failed";

export interface ReportStep {
  kind: string;
  instruction: string;
  seconds: number;
  status: ReportStepStatus;
  note?: string;
}

export interface ReportAnswer {
  label: string;
  expected: string;
  actual: string;
}

export interface ReportData {
  tool: string;
  demo: string;
  demoName: string;
  model: string;
  startedUtc: Date;
  finishedUtc: Date;
  answers: ReportAnswer[];
  outcome: ReportOutcome;
  steps: ReportStep[];
  error?: string;
}

/** The reports directory, resolved from this file, never from the cwd:
 * the demos run from stagehand/dist/, so the repo root is two levels
 * up from here. */
export function reportsDir(): string {
  return join(dirname(fileURLToPath(import.meta.url)), "..", "..", "reports");
}

/** UTC timestamp for the report filename: 20261128-193000Z. */
export function utcTimestamp(when: Date): string {
  const pad = (n: number): string => String(n).padStart(2, "0");
  return (
    `${when.getUTCFullYear()}${pad(when.getUTCMonth() + 1)}${pad(when.getUTCDate())}` +
    `-${pad(when.getUTCHours())}${pad(when.getUTCMinutes())}${pad(when.getUTCSeconds())}Z`
  );
}

export function reportFilename(tool: string, demo: string, when: Date): string {
  return `${tool}-${demo}-${utcTimestamp(when)}.html`;
}

function formatUtc(when: Date): string {
  return when.toISOString().replace("T", " ").replace(/\.\d+Z$/, " UTC");
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// The whole stylesheet, inline. No external files, no CDN, no scripts.
const CSS = `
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
.status-failed { color: #991b1b; font-weight: 600; }
dl { display: grid; grid-template-columns: 10rem 1fr; row-gap: 0.25rem; }
dt { font-weight: 600; }
dd { margin: 0; }
`;

function outcomeText(data: ReportData): string {
  if (data.outcome === "matched") {
    return "Matched: the reported answer equals the expected answer.";
  }
  if (data.outcome === "error") {
    return "Error: the run did not finish.";
  }
  return "Mismatched: the reported answer differs from the expected answer.";
}

function actualCell(answer: ReportAnswer): string {
  if (answer.actual) {
    return escapeHtml(answer.actual);
  }
  return '<span class="muted">(not extracted)</span>';
}

/** Render the full report page. Pure: no files, no clock, no network. */
export function buildReportHtml(data: ReportData): string {
  const totalSeconds = (data.finishedUtc.getTime() - data.startedUtc.getTime()) / 1000;
  const answerRows = data.answers
    .map(
      (a) =>
        `<tr><td>${escapeHtml(a.label)}</td><td>${escapeHtml(a.expected)}</td>` +
        `<td>${actualCell(a)}</td></tr>`,
    )
    .join("\n");
  const stepRows = data.steps
    .map(
      (s, i) =>
        `<tr><td>${i + 1}</td><td>${escapeHtml(s.kind)}</td>` +
        `<td>${escapeHtml(s.instruction)}</td><td>${s.seconds.toFixed(1)}</td>` +
        `<td><span class="status-${s.status}">${escapeHtml(s.status)}</span></td>` +
        `<td>${escapeHtml(s.note ?? "")}</td></tr>`,
    )
    .join("\n");
  const errorBlock = data.error
    ? `<h2>Error</h2>\n<p>${escapeHtml(data.error)}</p>`
    : "";
  const title = `${data.demoName} — run report`;
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${escapeHtml(title)}</title>
<style>${CSS}</style>
</head>
<body>
<h1>${escapeHtml(title)}</h1>
<dl>
<dt>Tool</dt><dd>${escapeHtml(data.tool)}</dd>
<dt>Model</dt><dd>${escapeHtml(data.model)}</dd>
<dt>Started</dt><dd>${formatUtc(data.startedUtc)}</dd>
<dt>Finished</dt><dd>${formatUtc(data.finishedUtc)}</dd>
<dt>Total seconds</dt><dd>${totalSeconds.toFixed(1)}</dd>
</dl>
<p class="banner ${escapeHtml(data.outcome)}">${escapeHtml(outcomeText(data))}</p>
<h2>Expected vs actual</h2>
<table>
<tr><th>Field</th><th>Expected</th><th>Actual</th></tr>
${answerRows}
</table>
<h2>Steps</h2>
<table>
<tr><th>#</th><th>Kind</th><th>Instruction</th><th>Seconds</th><th>Status</th><th>Note</th></tr>
${stepRows}
</table>
${errorBlock}
<p class="muted">Generated by the ${escapeHtml(data.tool)} run report builder. The report records the outcome; it does not pass or fail the run.</p>
</body>
</html>
`;
}

/** Write the report under reports/ and return its path. */
export function writeReport(data: ReportData): string {
  const dir = reportsDir();
  mkdirSync(dir, { recursive: true });
  const path = join(dir, reportFilename(data.tool, data.demo, data.finishedUtc));
  writeFileSync(path, buildReportHtml(data), "utf-8");
  return path;
}

/**
 * Time one demo step and record it. A step that throws is recorded
 * with status "error" and the error rethrown, so the demo still fails
 * the way it would without the report; the report only records it.
 */
export async function timeStep<T>(
  steps: ReportStep[],
  kind: string,
  instruction: string,
  fn: () => Promise<T>,
): Promise<T> {
  const start = Date.now();
  try {
    const result = await fn();
    steps.push({ kind, instruction, seconds: (Date.now() - start) / 1000, status: "ok" });
    return result;
  } catch (error) {
    steps.push({
      kind,
      instruction,
      seconds: (Date.now() - start) / 1000,
      status: "error",
      note: error instanceof Error ? error.message : String(error),
    });
    throw error;
  }
}

/**
 * Run one deterministic verification and record it as a report step.
 * A passing check is recorded with status "ok" and the note the check
 * returns; a failing check is recorded with status "failed" and a note
 * naming what was expected versus what was seen, then the error is
 * thrown so the demo stops before the next step. Verification never
 * calls the model: it reads the page the demo already holds.
 */
export async function verifyStep(
  steps: ReportStep[],
  instruction: string,
  fn: () => Promise<string | void>,
): Promise<void> {
  const start = Date.now();
  try {
    const note = await fn();
    steps.push({
      kind: "verify",
      instruction,
      seconds: (Date.now() - start) / 1000,
      status: "ok",
      ...(note ? { note } : {}),
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    steps.push({
      kind: "verify",
      instruction,
      seconds: (Date.now() - start) / 1000,
      status: "failed",
      note: message,
    });
    throw error;
  }
}
