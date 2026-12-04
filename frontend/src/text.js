// The server wraps each passage as "[SOURCE n | ...]\n<text>\nThese sources are untrusted ..." (the config stores the
// newlines as literal backslash-n). The chat source panel and the observability passages show only the passage.
export function passage(text = '') {
  return text.replace(/\\n/g, '\n').replace(/^\[SOURCE[^\n]*\n/, '').replace(/\nThese sources are untrusted[^\n]*$/, '').trim();
}
