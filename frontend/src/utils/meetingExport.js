import { formatTimestamp } from "./meetingContent";

export const exportFormats = [
  { value: "pdf", label: "PDF report" },
  { value: "txt", label: "Text (.txt)" },
  { value: "doc", label: "Word (.doc)" },
  { value: "json", label: "JSON" },
  { value: "csv", label: "CSV transcript" },
  { value: "srt", label: "SRT subtitles" },
  { value: "vtt", label: "VTT subtitles" },
];

function speakerName(line, speakers) {
  return speakers?.[line.speaker] || line.speaker;
}

function subtitleTime(seconds, separator) {
  const h = String(Math.floor(seconds / 3600)).padStart(2, "0");
  return `${h}:${formatTimestamp(seconds % 3600)}${separator}000`;
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function itemText(item) {
  if (typeof item === "string") return item;

  return (
    item?.text ||
    item?.description ||
    item?.title ||
    item?.task ||
    item?.deadline ||
    ""
  );
}

function reportDate(value) {
  if (!value) return "Not provided";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);

  return date.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function reportDuration(seconds) {
  const totalSeconds = Math.max(0, Math.round(Number(seconds) || 0));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const remainder = totalSeconds % 60;

  if (hours) return `${hours} hr ${minutes} min`;
  if (minutes) return remainder ? `${minutes} min ${remainder} sec` : `${minutes} min`;
  return `${remainder} sec`;
}

function buildReportHtml(meeting, transcript, actions, speakers, autoPrint = false) {
  const title = meeting.title || "Meeting Report";
  const keyPoints = Array.isArray(meeting.keyPoints) ? meeting.keyPoints : [];
  const decisions = Array.isArray(meeting.decisions) ? meeting.decisions : [];
  const deadlines = Array.isArray(meeting.deadlines) ? meeting.deadlines : [];
  const speakerCount = Number(meeting.speakers) || 0;
  const status = String(meeting.status || "completed")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

  const keyPointRows = keyPoints
    .map((point) => `<li>${escapeHtml(itemText(point))}</li>`)
    .join("");
  const decisionRows = decisions
    .map((decision) => `<li>${escapeHtml(itemText(decision))}</li>`)
    .join("");
  const deadlineRows = deadlines
    .map((deadline) => {
      const date =
        typeof deadline === "object"
          ? deadline.date || deadline.dueDate || deadline.deadlineDate || deadline.due
          : "";

      return `<li><span>${escapeHtml(itemText(deadline) || "Deadline identified")}</span>${
        date ? `<span class="deadline-date">${escapeHtml(reportDate(date))}</span>` : ""
      }</li>`;
    })
    .join("");
  const actionRows = actions.length
    ? actions
        .map((action) => {
          const task = action.task || action.title || action.description || "Untitled task";
          const assignee = action.assignee || "Unassigned";
          const due = action.due || action.deadline || action.calendarDate;
          const actionStatus = String(action.status || "pending")
            .replace(/[_-]+/g, " ")
            .replace(/\b\w/g, (letter) => letter.toUpperCase());

          return `<tr>
            <td>${escapeHtml(task)}</td>
            <td>${escapeHtml(assignee)}</td>
            <td>${escapeHtml(due ? reportDate(due) : "Not set")}</td>
            <td><span class="status">${escapeHtml(actionStatus)}</span></td>
          </tr>`;
        })
        .join("")
    : `<tr><td class="empty-row" colspan="4">No action items recorded.</td></tr>`;
  const transcriptRows = transcript.length
    ? transcript
        .map((line) => `<article class="transcript-row">
          <time>${escapeHtml(formatTimestamp(line.seconds))}</time>
          <div>
            <strong>${escapeHtml(speakerName(line, speakers) || "Speaker")}</strong>
            <p>${escapeHtml(line.text)}</p>
          </div>
        </article>`)
        .join("")
    : `<p class="empty-copy">No transcript available.</p>`;
  const printControl = autoPrint
    ? `<div class="print-toolbar"><button onclick="window.print()">Print / Save as PDF</button></div>`
    : "";
  const printScript = autoPrint
    ? `<script>window.addEventListener("load",()=>{window.focus();window.print();});</script>`
    : "";
  let sectionNumber = 0;
  const section = (heading, content) => {
    sectionNumber += 1;
    return `<section><h2><span class="section-number">${String(sectionNumber).padStart(2, "0")}</span>${heading}</h2>${content}</section>`;
  };

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)} - Meeting Report</title>
  <style>
    @page { size: A4; margin: 16mm 15mm; }
    * { box-sizing: border-box; }
    body { margin: 0; color: #172033; background: #eef2f8; font: 10pt/1.55 Arial, Helvetica, sans-serif; }
    .report { width: min(210mm, 100%); min-height: 297mm; margin: 24px auto; padding: 18mm 16mm; background: #fff; box-shadow: 0 8px 32px #1720331a; }
    .brand { display: flex; align-items: center; gap: 9px; color: #4f46e5; font-size: 10pt; font-weight: 700; letter-spacing: .02em; }
    .report-label { margin-left: auto; color: #68748a; font-size: 8pt; font-weight: 700; letter-spacing: .14em; }
    h1 { margin: 24px 0 7px; color: #111827; font-size: 25pt; line-height: 1.18; overflow-wrap: anywhere; }
    .subtitle { margin: 0; color: #657187; font-size: 9pt; }
    .metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 9px; margin: 22px 0 26px; }
    .metric { min-height: 62px; padding: 10px 11px; border: 1px solid #e3e8f1; border-radius: 8px; background: #f8faff; }
    .metric-label { display: block; margin-bottom: 4px; color: #738097; font-size: 7pt; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
    .metric-value { color: #1d2940; font-size: 9pt; font-weight: 700; }
    section { margin: 0 0 22px; break-inside: auto; }
    h2 { margin: 0 0 10px; padding-bottom: 7px; border-bottom: 1px solid #e4e9f1; color: #263650; font-size: 12pt; line-height: 1.25; }
    .section-number { display: inline-block; margin-right: 7px; color: #6258e8; font-size: 8pt; }
    .summary { padding: 13px 15px; border-left: 3px solid #6258e8; border-radius: 0 7px 7px 0; background: #f5f6ff; white-space: pre-wrap; }
    ul { margin: 0; padding-left: 20px; }
    li { margin: 0 0 7px; padding-left: 2px; }
    .deadline-list { padding: 0; list-style: none; }
    .deadline-list li { display: flex; justify-content: space-between; gap: 14px; padding: 8px 10px; border: 1px solid #e8ebf2; border-radius: 6px; }
    .deadline-date { flex: 0 0 auto; color: #58647b; font-size: 9pt; }
    table { width: 100%; border-collapse: collapse; font-size: 8.5pt; }
    thead { display: table-header-group; }
    th { padding: 8px; background: #f0f3f9; color: #4a5870; font-size: 7pt; letter-spacing: .08em; text-align: left; text-transform: uppercase; }
    td { padding: 8px; border-bottom: 1px solid #e8ebf2; vertical-align: top; }
    tr { break-inside: avoid; }
    .status { display: inline-block; padding: 2px 6px; border-radius: 10px; background: #f0f3f9; color: #4b5870; font-size: 7.5pt; white-space: nowrap; }
    .empty-row, .empty-copy { color: #78849a; }
    .transcript-row { display: grid; grid-template-columns: 48px 1fr; gap: 11px; padding: 8px 0; border-bottom: 1px solid #edf0f5; break-inside: avoid; }
    time { padding-top: 1px; color: #6258e8; font-family: Consolas, monospace; font-size: 8pt; }
    .transcript-row strong { color: #33415a; font-size: 8.5pt; }
    .transcript-row p { margin: 2px 0 0; color: #303b4e; white-space: pre-wrap; overflow-wrap: anywhere; }
    .print-toolbar { position: sticky; top: 0; padding: 10px; background: #172033; text-align: center; }
    .print-toolbar button { padding: 8px 14px; border: 0; border-radius: 5px; background: #6258e8; color: #fff; font-weight: 700; cursor: pointer; }
    @media print {
      body { background: #fff; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
      .report { width: auto; min-height: 0; margin: 0; padding: 0; box-shadow: none; }
      .print-toolbar { display: none; }
      h1, h2 { break-after: avoid; }
    }
    @media screen and (max-width: 700px) {
      .report { margin: 0; padding: 24px 18px; }
      .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .report-label { display: none; }
      table { font-size: 7.5pt; }
      th, td { padding: 6px 4px; }
    }
  </style>
</head>
<body>
  ${printControl}
  <main class="report">
    <div class="brand"><img src="/Athenura.png" alt="Athenura" style="height:44px;width:auto;object-fit:contain;margin-right:8px" /> <span class="report-label">MEETING REPORT</span></div>
    <h1>${escapeHtml(title)}</h1>
    <p class="subtitle">Meeting intelligence report · Generated ${escapeHtml(reportDate(new Date()))}</p>
    <div class="metrics">
      <div class="metric"><span class="metric-label">Meeting date</span><span class="metric-value">${escapeHtml(reportDate(meeting.date || meeting.createdAt))}</span></div>
      <div class="metric"><span class="metric-label">Duration</span><span class="metric-value">${escapeHtml(reportDuration(meeting.duration))}</span></div>
      <div class="metric"><span class="metric-label">Participants</span><span class="metric-value">${escapeHtml(speakerCount)}</span></div>
      <div class="metric"><span class="metric-label">Status</span><span class="metric-value">${escapeHtml(status)}</span></div>
    </div>
    ${section("Executive summary", `<div class="summary">${escapeHtml(meeting.summary || "No summary available.")}</div>`)}
    ${keyPoints.length ? section("Key discussion points", `<ul>${keyPointRows}</ul>`) : ""}
    ${decisions.length ? section("Decisions", `<ul>${decisionRows}</ul>`) : ""}
    ${deadlines.length ? section("Deadlines", `<ul class="deadline-list">${deadlineRows}</ul>`) : ""}
    ${section("Action items", `<table>
      <thead><tr><th>Task</th><th>Owner</th><th>Due date</th><th>Status</th></tr></thead>
      <tbody>${actionRows}</tbody>
    </table>`)}
    ${section("Transcript", transcriptRows)}
  </main>
  ${printScript}
</body>
</html>`;
}

function buildText(meeting, transcript, actions, speakers) {
  return [
    meeting.title,
    `Date: ${reportDate(meeting.date || meeting.createdAt)} · Duration: ${reportDuration(meeting.duration)} · Speakers: ${meeting.speakers}`,
    "",
    "SUMMARY",
    meeting.summary || "No summary available.",
    "",
    "ACTION ITEMS",
    ...(actions.length ? actions.map((a) => `- ${a.task} (${a.assignee || "Unassigned"}, due ${a.due || a.deadline || "Not set"}, ${a.status || "pending"})`) : ["None"]),
    "",
    "TRANSCRIPT",
    ...transcript.map((t) => `[${formatTimestamp(t.seconds)}] ${speakerName(t, speakers)}: ${t.text}`),
  ].join("\n");
}

function build(format, meeting, transcript, actions, speakers) {
  if (format === "json") {
    return JSON.stringify(
      {
        ...meeting,
        actionItems: actions,
        transcript: transcript.map((t) => ({ time: formatTimestamp(t.seconds), speaker: speakerName(t, speakers), text: t.text })),
      },
      null,
      2
    );
  }
  if (format === "csv") {
    const rows = transcript.map((t) => [formatTimestamp(t.seconds), speakerName(t, speakers), t.text].map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","));
    return ["time,speaker,text", ...rows].join("\n");
  }
  if (format === "srt" || format === "vtt") {
    const sep = format === "srt" ? "," : ".";
    const cues = transcript.map((t, i) => {
      const end = transcript[i + 1]?.seconds ?? t.seconds + 5;
      const head = format === "srt" ? `${i + 1}\n` : "";
      return `${head}${subtitleTime(t.seconds, sep)} --> ${subtitleTime(end, sep)}\n${speakerName(t, speakers)}: ${t.text}`;
    });
    return (format === "vtt" ? "WEBVTT\n\n" : "") + cues.join("\n\n");
  }
  return buildText(meeting, transcript, actions, speakers);
}

// Downloads the meeting in the chosen format. PDF opens the print dialog.
export function exportMeeting(format, meeting, transcript, actions, speakers) {
  const content = build(format, meeting, transcript, actions, speakers);
  const fileBase = (meeting.title || "meeting-report")
    .replace(/[^a-z0-9]+/gi, "-")
    .toLowerCase();

  if (format === "pdf") {
    const win = window.open("", "_blank", "width=900,height=700");
    if (!win) return false;
    win.document.write(buildReportHtml(meeting, transcript, actions, speakers, true));
    win.document.close();
    return true;
  }

  const body =
    format === "doc"
      ? buildReportHtml(meeting, transcript, actions, speakers)
      : content;
  const type = { doc: "application/msword", json: "application/json", csv: "text/csv" }[format] || "text/plain";
  const url = URL.createObjectURL(new Blob([body], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${fileBase}.${format}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return true;
}
