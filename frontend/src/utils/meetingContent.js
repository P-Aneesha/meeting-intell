// Meeting utilities (timestamps, stage definitions, date helpers)

export const processingStages = ["Queued", "Audio extraction", "Transcribing", "Conversation analysis", "Done"];

export function buildTranscript() {
  return [];
}

export function buildSummary() {
  return "";
}

export function buildActionTasks() {
  return [];
}

export function formatTimestamp(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function addDays(dateStr, days) {
  const d = new Date(dateStr);
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}
