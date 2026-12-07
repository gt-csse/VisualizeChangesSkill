// A memo's title is its first markdown heading,
// or its first non-blank line if it has no heading.
export function memoTitle(body) {
  const lines = body.split('\n');
  const heading = lines.find((line) => /^#{1,6}\s+/.test(line));
  if (heading) return heading.replace(/^#{1,6}\s+/, '').trim();
  const firstLine = lines.find((line) => line.trim() !== '');
  return firstLine ? firstLine.trim() : '(untitled)';
}

export function formatTime(iso) {
  return new Date(iso).toLocaleString();
}
