import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getMemo, getHistory } from '../api.js';
import { memoTitle, formatTime } from '../title.js';

// Splits a unified diff into lines, each tagged with how it should be shown.
// The "--- / +++" file headers and "\ No newline at end of file" markers are dropped as noise.
function diffLines(diff) {
  const lines = diff.split('\n');
  const firstHunk = lines.findIndex((line) => line.startsWith('@@'));
  return lines
    .slice(Math.max(firstHunk, 0))
    .filter((line) => line !== '' && !line.startsWith('\\'))
    .map((line) => {
      let kind = 'ctx';
      if (line.startsWith('@@')) kind = 'hunk';
      else if (line.startsWith('+')) kind = 'add';
      else if (line.startsWith('-')) kind = 'del';
      return { line, kind };
    });
}

function countChanges(lines) {
  return {
    added: lines.filter((l) => l.kind === 'add').length,
    removed: lines.filter((l) => l.kind === 'del').length,
  };
}

export default function MemoHistory() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [memo, setMemo] = useState(null);
  const [entries, setEntries] = useState(null);
  const [openId, setOpenId] = useState(null);

  useEffect(() => {
    Promise.all([getMemo(id), getHistory(id)])
      .then(([m, history]) => {
        setMemo(m);
        setEntries(history.map((e) => ({ ...e, lines: diffLines(e.diff) })));
      })
      .catch(() => navigate('/'));
  }, [id, navigate]);

  if (!memo || !entries) return <p className="muted">Loading...</p>;

  return (
    <div>
      <div className="toolbar">
        <button onClick={() => navigate(`/memos/${id}`)}>Back</button>
      </div>
      <h2 className="history-title">History of “{memoTitle(memo.body)}”</h2>
      {entries.length === 0 && <p className="muted">No recorded changes yet.</p>}
      <ul className="history-list">
        {entries.map((entry) => {
          const open = entry.id === openId;
          const { added, removed } = countChanges(entry.lines);
          const isCreation = entry.diff.includes('\n@@ -0,0 ');
          return (
            <li key={entry.id} className={open ? 'open' : undefined}>
              <button
                className="history-entry"
                aria-expanded={open}
                onClick={() => setOpenId(open ? null : entry.id)}
              >
                <span>
                  {open ? '▾' : '▸'} {formatTime(entry.created_at)}
                  {isCreation && <span className="muted"> · created</span>}
                </span>
                <span className="history-counts">
                  <span className="add-count">+{added}</span>{' '}
                  <span className="del-count">−{removed}</span>
                </span>
              </button>
              {open && (
                <pre className="diff">
                  {entry.lines.map((l, j) => (
                    <span key={j} className={l.kind}>
                      {l.line}
                      {'\n'}
                    </span>
                  ))}
                </pre>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
